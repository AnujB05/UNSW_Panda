# M1: matched-source denoiser (EDM vs flow-matching bridge). Pre-registered 2026-11-27 BEFORE any number: project doc "Matched-source-denoiser-M1-preregistration".
import os, sys, time, copy
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd, torch, torch.nn as nn
import dn_chaos4 as D4M, dn_chaos as DC, dn_chaos2 as D2, lane_chaos as L, suite as S, gap_check as G
C, H = S.C, S.H; DEV = S.DEV; NH = DC.NH; DRY = DC.DRY; log = DC.log; T = DC.T
OUTD = os.path.join("results_confirm13", "dn5_dry" if DRY else "dn5"); os.makedirs(os.path.join(OUTD, "ck"), exist_ok=True)
NW_TR = 200 if DRY else 6000; W0 = 2000; NW_VA = 100 if DRY else 1000; V0 = 400
BINS = [(0.02, 0.1), (0.1, 0.3), (0.3, 1.0), (1.0, 3.0), (3.0, 10.0)]; TBINS = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0)]
MAXSTEP = 300 if DRY else 12000; MINSTEP = 250 if DRY else 1000; EVEVERY = 100 if DRY else 250; PATIENCE = 3 if DRY else 8; NS5 = 2 if DRY else 4; SIG0, KS_ = 1.0, 6
SEEDS5 = [int(s) for s in os.environ.get("DN5_SEEDS", "0").split(",")]
class TFM(D4M.TTrans):
    def vel(s, x, t, brel, src, hist):
        B = len(x); ch = torch.cat([(x / s.s).reshape(B, 8, 16), (brel / s.s).reshape(B, 8, 16), (src / s.s).reshape(B, 8, 16)], -1)
        tok = torch.cat([s.hp(hist.reshape(B, 4, 16)), s.cp(ch)], 1) + s.pos + s.sig(DC._fourier_emb(t * 4.0))[:, None]
        return s.out(s.norm(s.tf(tok))[:, 4:]).reshape(B, H) * s.s
def build_data(bstep, RO, split, w0, nw):
    key = os.path.join(OUTD, f"data_{split}_{w0}_{nw}.npz")
    if os.path.exists(key): z = np.load(key); log(f"  [data] loaded {key}"); return {k: z[k] for k in z.files}
    x = RO[split]["x"][w0:w0 + nw]; y = RO[split]["y"][w0:w0 + nw]; seq = np.concatenate([x, y], 1); ctx = x.copy(); Hh, Br, Yr, Sr = [], [], [], []; t0 = time.time()
    for k in range(3):
        last = ctx[:, -1:]; Bf = bstep(ctx); yk = seq[:, C + H * k:C + H * (k + 1)]
        s2 = np.stack([G.iaaft_roll(ctx, H, 100 + 7 * k + 1000 * j) for j in range(2)], 1) - last[:, None]
        Hh.append(ctx[:, -NH:] - last); Br.append(Bf - last); Yr.append(yk - last); Sr.append(s2); ctx = np.concatenate([ctx[:, H:], Bf], 1); log(f"  [data] {split} chunk {k + 1}/3 done {time.time() - t0:.0f}s")
    d = dict(hist=np.concatenate(Hh), brel=np.concatenate(Br), yrel=np.concatenate(Yr), src=np.concatenate(Sr)); d = {k: v.astype(np.float32) for k, v in d.items()}; np.savez(key, **d); return d
def fit(net, ema, tr, va, kind, tag, seed):
    f = os.path.join(OUTD, "ck", f"{tag}_s{seed}.pt")
    if os.path.exists(f): ema.load_state_dict(torch.load(f, map_location=DEV)["ema"]); log(f"  [ck] loaded {tag}"); return ema.eval()
    torch.manual_seed(seed); rng = np.random.default_rng(seed); n = len(tr["yrel"]); Yt, Bt, Ht, St = T(tr["yrel"]), T(tr["brel"]), T(tr["hist"]), T(tr["src"])
    s = Yt.std(0).clamp_min(1e-3); net.s.copy_(s); ema.s.copy_(s); ema.load_state_dict(net.state_dict()); Yv, Bv, Hv, Sv = T(va["yrel"]), T(va["brel"]), T(va["hist"]), T(va["src"][:, 0])
    def lossf(m, y, b, h, sr, g=None, bi=None):
        n_ = len(y)
        if kind == "edm":
            sg = torch.exp(-1.0 + 1.4 * torch.randn(n_, device=DEV)) if bi is None else torch.exp(torch.empty(n_).uniform_(float(np.log(BINS[bi][0])), float(np.log(BINS[bi][1])), generator=g)).to(DEV)
            e = torch.randn(y.shape, generator=g).to(DEV) if g is not None else torch.randn_like(y); d, co = m.den(y + sg[:, None] * e, sg, b, sr, h); return (((d - y) / co) ** 2).mean()
        t = torch.rand(n_, device=DEV) if bi is None else torch.empty(n_).uniform_(*TBINS[bi], generator=g).to(DEV); xt = (1 - t[:, None]) * sr + t[:, None] * y; v = m.vel(xt, t, b, sr, h); return (((v - (y - sr)) / m.s) ** 2).mean()
    def score(m):
        with torch.no_grad(): res = [float(lossf(m, Yv, Bv, Hv, Sv, torch.Generator().manual_seed(b), b)) for b in range(5)]
        return float(np.mean(res)), res
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=0.0); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=MAXSTEP, pct_start=0.05); bs = 256; t0 = time.time(); best = (1e9, 0, None, None); bad = 0
    for it in range(MAXSTEP):
        idx = torch.from_numpy(rng.integers(0, n, bs)).to(DEV); j = torch.from_numpy(rng.integers(0, 2, bs)).to(DEV); loss = lossf(net, Yt[idx], Bt[idx], Ht[idx], St[idx, j])
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
        with torch.no_grad():
            d = min(0.999, (1 + it) / (10 + it))
            for pe, pn in zip(ema.parameters(), net.parameters()): pe.mul_(d).add_(pn.detach(), alpha=1 - d)
        if (it + 1) % EVEVERY == 0:
            sc, per = score(ema); log(f"    [{tag} s{seed}] it {it + 1} train {loss.item():.4f} | held-out {sc:.4f} bins {[round(v, 3) for v in per]} | {time.time() - t0:.0f}s")
            if sc < best[0] * (1 - 0.005): best = (sc, it + 1, copy.deepcopy(ema.state_dict()), per); bad = 0
            else: bad += 1
            if it + 1 >= MINSTEP and bad >= PATIENCE: log(f"    [{tag} s{seed}] early stop; best step {best[1]} score {best[0]:.4f}"); break
    if best[2] is None: best = (sc, it + 1, copy.deepcopy(ema.state_dict()), per)
    ema.load_state_dict(best[2]); log(f"    [{tag} s{seed}] USED step {best[1]} score {best[0]:.4f} bins {[round(v, 3) for v in best[3]]}"); torch.save(dict(ema=ema.state_dict(), step=best[1]), f); return ema.eval()
@torch.no_grad()
def sample5(net, kind, hist, brel, src, gen):
    n = len(hist); hT, bT, sT = T(hist), T(brel), T(src)
    if kind == "edm":
        ts = [(SIG0 ** (1 / 7) + j / (KS_ - 1) * (0.02 ** (1 / 7) - SIG0 ** (1 / 7))) ** 7 for j in range(KS_)] + [0.0]; x = sT + ts[0] * torch.randn(n, H, generator=gen).to(DEV)
        for i in range(KS_):
            t, t1 = ts[i], ts[i + 1]; d, _ = net.den(x, torch.full((n,), t, device=DEV), bT, sT, hT); d = (x - d) / t; xn = x + (t1 - t) * d
            if t1 > 0: d2, _ = net.den(xn, torch.full((n,), t1, device=DEV), bT, sT, hT); d2 = (xn - d2) / t1; xn = x + (t1 - t) * 0.5 * (d + d2)
            x = xn
    else:
        ts = np.linspace(0, 1, KS_ + 1); x = sT.clone()
        for i in range(KS_):
            t, t1 = ts[i], ts[i + 1]; v1 = net.vel(x, torch.full((n,), t, device=DEV), bT, sT, hT); xn = x + (t1 - t) * v1; v2 = net.vel(xn, torch.full((n,), t1, device=DEV), bT, sT, hT); x = x + (t1 - t) * 0.5 * (v1 + v2)
    return x.cpu().numpy()
def main():
    EV = L.eval_sets()["T1"]
    if DRY: sel = np.arange(0, len(EV["x"]), max(1, len(EV["x"]) // 48))[:48]; EV = dict(x=EV["x"][sel], y=EV["y"][sel], grp=EV["grp"][sel], period=None, type="C")
    x, y, grp = EV["x"], EV["y"], EV["grp"]; armB, rB, bstep = DC.load_B(); RO = L.build_ro("C"); tr = build_data(bstep, RO, "train", W0, NW_TR); va = build_data(bstep, RO, "stop", V0, NW_VA)
    log(f"  [M1 data] train triples {len(tr['yrel'])}, held-out {len(va['yrel'])}; |src|/|y| {np.abs(tr['src']).mean() / np.abs(tr['yrel']).mean():.3f}; |B-y|/|y| {np.abs(tr['brel'] - tr['yrel']).mean() / np.abs(tr['yrel']).mean():.3f}")
    ctxs = [np.concatenate([x, y[:, :H * k]], 1)[:, -C:] for k in range(6)]; f2 = os.path.join("results_confirm13", "dn2", f"tf_B_{len(x)}.npy"); fB = os.path.join("results_confirm13", "dn3", f"tf_B_{len(x)}.npy")
    TB = np.load(f2) if os.path.exists(f2) else (np.load(fB) if os.path.exists(fB) else None)
    if TB is None: TB = np.stack([bstep(c) for c in ctxs]); np.save(os.path.join(OUTD, f"tf_B_{len(x)}.npy"), TB)
    fr = os.path.join(OUTD, "tf5_rows.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {(r["arm"], r["seed"]) for r in rows}
    fR = os.path.join(OUTD, "dn5_rows.csv"); R5 = pd.read_csv(fR).to_dict("records") if os.path.exists(fR) else []; d5 = {(r["arm"], r["seed"]) for r in R5}
    def add(arm, seed, k, P):
        M = D2.chunk_metrics(P, y[:, H * k:H * (k + 1)]); first = np.abs(P[:, 0] - ctxs[k][:, -1])
        for g in sorted(set(grp)): mm = grp == g; rows.append(dict(arm=arm, seed=seed, chunk=k + 1, series=g, first=float(first[mm].mean()), **{a: float(v[mm].mean()) for a, v in M.items()}))
    def pipe(net, kind, ctx, Bf, gen, seed):
        last = ctx[:, -1:]; src = G.iaaft_roll(ctx, H, seed) - last; return last + sample5(net, kind, (ctx - last)[:, -NH:], Bf - last, src, gen)
    # SRC control (no net): pure IAAFT chunk
    if ("SRC", -1) not in done:
        t0 = time.time()
        for c in range(6): add("SRC", -1, c, G.iaaft_roll(ctxs[c], H, 4242 + c))
        done.add(("SRC", -1)); pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [tf] SRC: {time.time() - t0:.0f}s")
    if ("SRC", -1) not in d5:
        ctr = [0]
        def srcstep(h): ctr[0] += 1; return G.iaaft_roll(h, H, 7000 + 13 * ctr[0])
        t0 = time.time(); Ps = [G.chain(srcstep, x) for _ in range(NS5)]; DC.rows_from(R5, "SRC", -1, [G.metrics(P, y) for P in Ps], EV); d5.add(("SRC", -1)); pd.DataFrame(R5).to_csv(fR, index=False); log(f"  [roll] SRC: {NS5} rollouts {time.time() - t0:.0f}s")
    for sd in SEEDS5:
        for kind, tag in (("edm", "M_EDM"), ("fm", "M_FM")):
            mk = (D4M.TTrans if kind == "edm" else TFM); net = mk().to(DEV); ema = mk().to(DEV); m = fit(net, ema, tr, va, kind, tag, sd)
            if (tag, sd) not in done:
                gen = torch.Generator().manual_seed(500 + sd + len(tag)); t0 = time.time()
                for c in range(6): add(tag, sd, c, pipe(m, kind, ctxs[c], TB[c], gen, 3000 + 17 * c))
                done.add((tag, sd)); pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [tf] {tag} s{sd}: {time.time() - t0:.0f}s")
            if (tag, sd) in d5: continue
            t0 = time.time(); gen = torch.Generator().manual_seed(900 + sd + len(tag)); ctr = [0]
            def step(h, m=m, kind=kind, gen=gen, ctr=ctr): ctr[0] += 1; return pipe(m, kind, h, bstep(h), gen, 9000 + 13 * ctr[0])
            Ps = [G.chain(step, x) for _ in range(NS5)]; DC.rows_from(R5, tag, sd, [G.metrics(P, y) for P in Ps], EV); DC.rows_from(R5, tag + "_med", sd, [G.metrics(np.median(np.stack(Ps), 0), y)], EV)
            d5.add((tag, sd)); pd.DataFrame(R5).to_csv(fR, index=False); log(f"  [roll] {tag} s{sd}: {NS5} rollouts {time.time() - t0:.0f}s (wall-clock incl. B, IAAFT)")
    log("dn5 DONE")
if __name__ == "__main__": main()
