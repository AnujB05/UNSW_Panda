# Denoiser diagnostics Q1/Q2 (pre-registered 2026-11-26 before any number; see project doc Denoiser-diagnostics-Q1-Q3-preregistration).
# Q1: teacher-forced chunk quality of D1 (existing checkpoints).  Q2: D2 = D1 + full-context statistics (33 value quantiles + 65-bin log-Welch spectrum of the 512-step context).
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd, torch, torch.nn as nn
from scipy.signal import welch
from scipy.stats import wasserstein_distance
import dn_chaos as DC, lane_chaos as L, suite as S, gap_check as G
C, H = S.C, S.H; DEV = S.DEV; NH = DC.NH; DRY = DC.DRY
OUTD = os.path.join("results_confirm13", "dn2_dry" if DRY else "dn2"); os.makedirs(os.path.join(OUTD, "ck"), exist_ok=True)
QL = np.linspace(0.02, 0.98, 33); NS2 = 2 if DRY else 4; log = DC.log
def ctx_stats(x):
    q = np.quantile(x, QL, axis=1).T; ps = np.stack([np.log10(welch(r, nperseg=128, noverlap=64)[1] + 1e-6) for r in x]); return np.concatenate([q, ps], 1).astype(np.float32)
class DNet2(DC.DNet):
    def __init__(s, ns=98, hidden=384, nb=3):
        super().__init__(hidden=hidden, nb=nb); s.inp = nn.Linear(128 + 128 + DC.NH + ns, hidden); s.register_buffer("st_mu", torch.zeros(ns)); s.register_buffer("st_sd", torch.ones(ns)); s.cur_st = None
    def den(s, c, sigma, bc, hist, mask, st=None):
        st = s.cur_st if st is None else st; sg = sigma[:, None]; s2, g2 = s.s ** 2, sg ** 2; c_skip = s2 / (g2 + s2); c_out = sg * s.s / torch.sqrt(g2 + s2); c_in = 1.0 / torch.sqrt(g2 + s2)
        feats = torch.cat([c_in * c, mask[:, None] * bc / s.s, hist, (st - s.st_mu) / s.st_sd], 1); h = s.inp(feats); cond = DC._fourier_emb(torch.log(sigma) / 4.0)
        for b in s.blocks: h = b(h, cond)
        return c_skip * c + c_out * s.out(h), c_out
def train_d2(tr, st_tr, st_sp, seed):
    f = os.path.join(OUTD, "ck", f"D2_s{seed}.pt"); net = DNet2().to(DEV); ema = DNet2().to(DEV)
    if os.path.exists(f): ema.load_state_dict(torch.load(f, map_location=DEV)["ema"]); log(f"  [ck] loaded D2 s{seed}"); return ema.eval()
    torch.manual_seed(seed); rng = np.random.default_rng(seed); X, Y, Bf = tr["train"]["X"], tr["train"]["Y"], tr["train"]["Bf"]; last = X[:, -1:]
    hist, yrel, brel = DC.T((X - last)[:, -NH:]), DC.T(Y - last), DC.T(Bf - last); c0, bc = net.to_coef(yrel), net.to_coef(brel); st = DC.T(st_tr); mu, sd = st.mean(0), st.std(0).clamp_min(1e-3)
    s = c0.std(0).clamp_min(1e-3)
    for m in (net, ema): m.s.copy_(s); m.st_mu.copy_(mu); m.st_sd.copy_(sd)
    ema.load_state_dict(net.state_dict())
    Xs, Ys, Bs = tr["stop"]["X"], tr["stop"]["Y"], tr["stop"]["Bf"]; ls = Xs[:, -1:]; hs, c0s, bcs, sts = DC.T((Xs - ls)[:, -NH:]), net.to_coef(DC.T(Ys - ls)), net.to_coef(DC.T(Bs - ls)), DC.T(st_sp)
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=0.0); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=DC.STEPS, pct_start=0.05); bs = 256; n = len(X); t0 = time.time()
    for it in range(DC.STEPS):
        j = torch.from_numpy(rng.integers(0, n, bs)).to(DEV); sigma = torch.exp(-1.0 + 1.4 * torch.randn(bs, device=DEV)); cn = c0[j] + sigma[:, None] * torch.randn_like(c0[j])
        mask = (torch.rand(bs, device=DEV) > 0.25).float(); den, c_out = net.den(cn, sigma, bc[j], hist[j], mask, st[j]); loss = (((den - c0[j]) / c_out) ** 2).mean()
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
        with torch.no_grad():
            d = min(0.999, (1 + it) / (10 + it))
            for pe, pn in zip(ema.parameters(), net.parameters()): pe.mul_(d).add_(pn.detach(), alpha=1 - d)
        if it % 1000 == 0 or it == DC.STEPS - 1:
            with torch.no_grad():
                g = torch.Generator(device="cpu").manual_seed(0); sg = torch.exp(-1.0 + 1.4 * torch.randn(len(hs), generator=g)).to(DEV); cs = c0s + sg[:, None] * torch.randn(c0s.shape, generator=g).to(DEV)
                dd, co = ema.den(cs, sg, bcs, hs, torch.ones(len(hs), device=DEV), sts); log(f"    [D2 s{seed}] it {it} train {loss.item():.4f} | stop (cond) {(((dd - c0s) / co) ** 2).mean().item():.4f} | {time.time() - t0:.0f}s")
    torch.save(dict(ema=ema.state_dict()), f); return ema.eval()
def chunk_metrics(P, Y):
    n = len(P); mg, ps, sp, ma = np.zeros(n), np.zeros(n), np.zeros(n), np.abs(P - Y).mean(1)
    for i in range(n):
        _, a = welch(P[i], nperseg=64, noverlap=32); _, b = welch(Y[i], nperseg=64, noverlap=32); ps[i] = np.abs(np.clip(np.log10((a[1:] + 1e-6) / (b[1:] + 1e-6)), -4, 4)).mean(); mg[i] = wasserstein_distance(P[i], Y[i]); sp[i] = min(P[i].std() / (Y[i].std() + 1e-6), 10)
    return dict(marg=mg, psd=ps, spread=sp, mae=ma)
def main():
    EV = L.eval_sets()["T1"]
    if DRY: sel = np.arange(0, len(EV["x"]), max(1, len(EV["x"]) // 48))[:48]; EV = dict(x=EV["x"][sel], y=EV["y"][sel], grp=EV["grp"][sel], period=None, type="C")
    x, y, grp = EV["x"], EV["y"], EV["grp"]; armB, rB, bstep = DC.load_B(); tr = DC.build_triples(armB)
    # ---- teacher-forced contexts and B forecasts (cached)
    ctxs = [np.concatenate([x, y[:, :H * k]], 1)[:, -C:] for k in range(6)]; fB = os.path.join(OUTD, f"tf_B_{len(x)}.npy")
    if os.path.exists(fB): TB = np.load(fB)
    else: t0 = time.time(); TB = np.stack([bstep(c) for c in ctxs]); np.save(fB, TB); log(f"  [tf] B forecasts on teacher-forced contexts: {time.time() - t0:.0f}s")
    fr = os.path.join(OUTD, "tf_rows.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {(r["arm"], r["seed"]) for r in rows}
    def add(arm, seed, k, P):
        M = chunk_metrics(P, y[:, H * k:H * (k + 1)])
        for g in sorted(set(grp)): m = grp == g; rows.append(dict(arm=arm, seed=seed, chunk=k + 1, series=g, **{a: float(v[m].mean()) for a, v in M.items()}))
    if ("B", -1) not in done:
        rng = np.random.default_rng(5)
        for k in range(6):
            add("B", -1, k, TB[k]); add("iaaft_ctx", -1, k, G.iaaft_roll(ctxs[k], H, 5))
            oth = np.array([rng.choice(np.where(grp == g)[0]) for g in grp]); add("floor_other", -1, k, y[oth, H * k:H * (k + 1)])
        done |= {("B", -1)}; pd.DataFrame(rows).to_csv(fr, index=False); log("  [tf] references done")
    def tf_arm(name, seed, sampler):
        if (name, seed) in done: return
        t0 = time.time()
        for k in range(6): add(name, seed, k, sampler(ctxs[k], TB[k]))
        done.add((name, seed)); pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [tf] {name} s{seed}: {time.time() - t0:.0f}s")
    ROLE = [("A", "A", 1), ("A0", "A0", 1), ("RF", "RF", 1), ("Aunc", "A", 0)]
    def mk1(net, role, mon, sd, tag):
        gen = torch.Generator().manual_seed(31 * sd + len(tag)); return lambda c, b: DC.sample(net, c, b if mon else np.repeat(c[:, -1:], H, 1), role, mon, gen)
    # ---- Q1: D1
    for sd in DC.DSEEDS:
        net = DC.train_d(tr, sd)
        for nm, role, mon in ROLE: tf_arm(f"D1_{nm}", sd, mk1(net, role, mon, sd, nm))
    # ---- Q2: D2
    st_tr, st_sp = ctx_stats(tr["train"]["X"]), ctx_stats(tr["stop"]["X"]); fres = os.path.join(OUTD, "dn2_rows.csv"); R2 = pd.read_csv(fres).to_dict("records") if os.path.exists(fres) else []; d2 = {(r["arm"], r["seed"]) for r in R2}
    for sd in DC.DSEEDS:
        net = train_d2(tr, st_tr, st_sp, sd)
        def mk2(role, mon, tag):
            gen = torch.Generator().manual_seed(77 * sd + len(tag))
            def f(c, b): net.cur_st = DC.T(ctx_stats(c)); return DC.sample(net, c, b if mon else np.repeat(c[:, -1:], H, 1), role, mon, gen)
            return f
        for nm, role, mon in ROLE: tf_arm(f"D2_{nm}", sd, mk2(role, mon, nm))
        for nm, role, mon in ROLE[:3]:
            if (f"D2_{nm}", sd) in d2: continue
            t0 = time.time(); ns = NS2; st = mk2(role, mon, nm); Ps = [G.chain(lambda h, st=st: st(h, bstep(h)), x) for _ in range(ns)]; Ms = [G.metrics(P, y) for P in Ps]; DC.rows_from(R2, f"D2_{nm}", sd, Ms, EV)
            Pm = np.median(np.stack(Ps), 0); DC.rows_from(R2, f"D2_{nm}_med", sd, [G.metrics(Pm, y)], EV); d2.add((f"D2_{nm}", sd)); pd.DataFrame(R2).to_csv(fres, index=False); log(f"  [roll] D2_{nm} s{sd}: {ns} rollouts {time.time() - t0:.0f}s")
    log("dn2 DONE")
if __name__ == "__main__": main()
