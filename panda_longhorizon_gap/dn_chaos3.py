# D3: mask-trained, inpainting-sampled denoiser (pre-registered 2026-11-26 before any number; see project doc Denoiser-bottleneck-diagnostics-and-D3-preregistration).
import os, sys, time, copy
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd, torch, torch.nn as nn
import dn_chaos as DC, dn_chaos2 as D2, lane_chaos as L, suite as S, gap_check as G
C, H = S.C, S.H; DEV = S.DEV; NH = DC.NH; DRY = DC.DRY; log = DC.log; T = DC.T
OUTD = os.path.join("results_confirm13", "dn3_dry" if DRY else "dn3"); os.makedirs(os.path.join(OUTD, "ck"), exist_ok=True)
KS = np.array([1, 16, 32, 64]); BINS = [(0.02, 0.1), (0.1, 0.3), (0.3, 1.0), (1.0, 3.0), (3.0, 10.0)]
MAXSTEP = 300 if DRY else 12000; MINSTEP = 250 if DRY else 1000; EVEVERY = 100 if DRY else 250; PATIENCE = 3 if DRY else 8; NS3 = 2 if DRY else 4
class DNet3(DC.DNet):
    def __init__(s, hidden=384, nb=3):
        super().__init__(hidden=hidden, nb=nb); s.inp = nn.Linear(128 + 128 + 128 + DC.NH, hidden)
    def den(s, c, sigma, prefix, m, hist):
        sg = sigma[:, None]; s2, g2 = s.s ** 2, sg ** 2; c_skip = s2 / (g2 + s2); c_out = sg * s.s / torch.sqrt(g2 + s2); c_in = 1.0 / torch.sqrt(g2 + s2)
        h = s.inp(torch.cat([c_in * c, prefix, m, hist], 1)); cond = DC._fourier_emb(torch.log(sigma) / 4.0)
        for b in s.blocks: h = b(h, cond)
        return c_skip * c + c_out * s.out(h), c_out
def chunks_from(RO):
    out = {}
    for sp in ("train", "stop"):
        seq = np.concatenate([RO[sp]["x"], RO[sp]["y"]], 1); Hs, Ys = [], []
        for k in range(3):
            e = C + H * k; last = seq[:, e - 1:e]; Hs.append((seq[:, e - NH:e] - last)); Ys.append(seq[:, e:e + H] - last)
        out[sp] = (np.concatenate(Hs).astype(np.float32), np.concatenate(Ys).astype(np.float32))
    return out
def make_prefix(y, use, rng, fixk=None, nsd=None):
    n = len(y); m = np.zeros((n, H), np.float32)
    if not use: return np.zeros((n, H), np.float32), m
    k = rng.choice(KS, n) if fixk is None else np.full(n, fixk); m = (np.arange(H)[None] < k[:, None]).astype(np.float32)
    sd = rng.uniform(0, 0.3, n) if nsd is None else np.full(n, nsd); return ((y + sd[:, None] * rng.standard_normal((n, H))) * m).astype(np.float32), m
def train3(data, seed, use, tag):
    f = os.path.join(OUTD, "ck", f"{tag}_s{seed}.pt"); net = DNet3().to(DEV); ema = DNet3().to(DEV)
    if os.path.exists(f): ema.load_state_dict(torch.load(f, map_location=DEV)["ema"]); log(f"  [ck] loaded {tag} s{seed}"); return ema.eval()
    torch.manual_seed(seed); rng = np.random.default_rng(seed); Htr, Ytr = data["train"]; Hst, Yst = data["stop"]; n = len(Ytr)
    if DRY: Htr, Ytr, Hst, Yst = Htr[:3000], Ytr[:3000], Hst[:600], Yst[:600]; n = len(Ytr)
    c0 = net.to_coef(T(Ytr)); s = c0.std(0).clamp_min(1e-3); net.s.copy_(s); ema.s.copy_(s); ema.load_state_dict(net.state_dict()); hist_tr = T(Htr)
    c0s, hs = net.to_coef(T(Yst)), T(Hst); r2 = np.random.default_rng(999); pre_s, m_s = make_prefix(Yst, use, r2, fixk=32, nsd=0.15); pre_s, m_s = T(pre_s), T(m_s)
    def score(model):
        res = []
        with torch.no_grad():
            for b, (lo, hi) in enumerate(BINS):
                g = torch.Generator().manual_seed(b); sg = torch.exp(torch.empty(len(hs)).uniform_(float(np.log(lo)), float(np.log(hi)), generator=g)).to(DEV); cn = c0s + sg[:, None] * torch.randn(c0s.shape, generator=g).to(DEV)
                d, co = model.den(cn, sg, pre_s, m_s, hs); res.append(float((((d - c0s) / co) ** 2).mean()))
        return float(np.mean(res)), res
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=0.0); total = MAXSTEP; sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=total, pct_start=0.05); bs = 256; t0 = time.time(); best = (1e9, 0, None, None); bad = 0
    for it in range(total):
        idx = rng.integers(0, n, bs); pre, m = make_prefix(Ytr[idx], use, rng); pre, m = T(pre), T(m); sigma = torch.exp(-1.0 + 1.4 * torch.randn(bs, device=DEV)); ci = c0[torch.from_numpy(idx).to(DEV)]; cn = ci + sigma[:, None] * torch.randn_like(ci)
        den, co = net.den(cn, sigma, pre, m, hist_tr[torch.from_numpy(idx).to(DEV)]); loss = (((den - ci) / co) ** 2).mean(); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
        with torch.no_grad():
            d = min(0.999, (1 + it) / (10 + it))
            for pe, pn in zip(ema.parameters(), net.parameters()): pe.mul_(d).add_(pn.detach(), alpha=1 - d)
        if (it + 1) % EVEVERY == 0:
            sc, per = score(ema); log(f"    [{tag} s{seed}] it {it + 1} train {loss.item():.4f} | held-out score {sc:.4f} bins {[round(v, 3) for v in per]} | {time.time() - t0:.0f}s")
            if sc < best[0] * (1 - 0.005): best = (sc, it + 1, copy.deepcopy(ema.state_dict()), per); bad = 0
            else: bad += 1
            if it + 1 >= MINSTEP and bad >= PATIENCE: log(f"    [{tag} s{seed}] early stop; best step {best[1]} score {best[0]:.4f}"); break
    if best[2] is None: best = (sc, it + 1, copy.deepcopy(ema.state_dict()), per)
    ema.load_state_dict(best[2]); log(f"    [{tag} s{seed}] USED step {best[1]} score {best[0]:.4f} bins {[round(v, 3) for v in best[3]]}")
    torch.save(dict(ema=ema.state_dict(), step=best[1]), f); return ema.eval()
@torch.no_grad()
def sample3(net, ctx, Bf, role, k, gen):
    sig0, K = DC.ROLES[role]; n = len(ctx); last = ctx[:, -1:]; hist = T((ctx - last)[:, -NH:]); brel = Bf - last; m = np.zeros((n, H), np.float32); kn = np.zeros((n, H), np.float32)
    if k > 0: m[:, :k] = 1; kn[:, :k] = brel[:, :k]
    mT, knT = T(m), T(kn); ts = [(sig0 ** (1 / 7) + j / max(K - 1, 1) * (0.02 ** (1 / 7) - sig0 ** (1 / 7))) ** 7 for j in range(K)] + [0.0]; eps = torch.randn(n, H, generator=gen).to(DEV)
    x = (net.to_coef(T(brel)) if role == "A0" else 0.0) + ts[0] * eps
    def inp(x, t):
        if k == 0: return x
        xt = net.from_coef(x); e = torch.randn(n, H, generator=gen).to(DEV); xt = mT * (knT + t * e) + (1 - mT) * xt; return net.to_coef(xt)
    x = inp(x, ts[0])
    for i in range(K):
        t, t1 = ts[i], ts[i + 1]; sg = torch.full((n,), t, device=DEV); d, _ = net.den(x, sg, knT, mT, hist); d = (x - d) / t; xn = x + (t1 - t) * d
        if t1 > 0: d2, _ = net.den(xn, torch.full((n,), t1, device=DEV), knT, mT, hist); d2 = (xn - d2) / t1; xn = x + (t1 - t) * 0.5 * (d + d2)
        x = inp(xn, t1)
    P = last + net.from_coef(x).cpu().numpy()
    if k > 0: P[:, :k] = last + brel[:, :k]
    return P.astype(np.float32)
def main():
    EV = L.eval_sets()["T1"]
    if DRY: sel = np.arange(0, len(EV["x"]), max(1, len(EV["x"]) // 48))[:48]; EV = dict(x=EV["x"][sel], y=EV["y"][sel], grp=EV["grp"][sel], period=None, type="C")
    x, y, grp = EV["x"], EV["y"], EV["grp"]; armB, rB, bstep = DC.load_B(); RO = L.build_ro("C"); data = chunks_from(RO); log(f"  [D3 data] train chunks {len(data['train'][1])}, held-out chunks {len(data['stop'][1])}")
    ctxs = [np.concatenate([x, y[:, :H * k]], 1)[:, -C:] for k in range(6)]; f2 = os.path.join("results_confirm13", "dn2", f"tf_B_{len(x)}.npy"); fB = os.path.join(OUTD, f"tf_B_{len(x)}.npy")
    if os.path.exists(f2): TB = np.load(f2)
    elif os.path.exists(fB): TB = np.load(fB)
    else: TB = np.stack([bstep(c) for c in ctxs]); np.save(fB, TB)
    fr = os.path.join(OUTD, "tf3_rows.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {(r["arm"], r["seed"]) for r in rows}
    def add(arm, seed, k, P):
        M = D2.chunk_metrics(P, y[:, H * k:H * (k + 1)]); first = np.abs(P[:, 0] - ctxs[k][:, -1])
        for g in sorted(set(grp)): mm = grp == g; rows.append(dict(arm=arm, seed=seed, chunk=k + 1, series=g, first=float(first[mm].mean()), **{a: float(v[mm].mean()) for a, v in M.items()}))
    fR = os.path.join(OUTD, "dn3_rows.csv"); R3 = pd.read_csv(fR).to_dict("records") if os.path.exists(fR) else []; d3 = {(r["arm"], r["seed"]) for r in R3}
    for sd in DC.DSEEDS:
        for tag, use in (("D3b", False), ("D3", True)):
            net = train3(data, sd, use, tag); ks = [0] if not use else [1, 32, 64]
            arms = [(f"{tag}_A" + (f"_k{k}" if use else ""), "A", k) for k in ks] + [(f"{tag}_A0" + (f"_k{k}" if use else ""), "A0", k) for k in ks]
            for nm, role, k in arms:
                if (nm, sd) not in done:
                    gen = torch.Generator().manual_seed(500 + sd + len(nm)); t0 = time.time()
                    for c in range(6): add(nm, sd, c, sample3(net, ctxs[c], TB[c], role, k, gen))
                    done.add((nm, sd)); pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [tf] {nm} s{sd}: {time.time() - t0:.0f}s")
            for nm, role, k in [a for a in arms if (a[1] == "A" and a[2] in (0, 1, 32, 64)) or (a[1] == "A0" and a[2] == 32)]:
                if (nm, sd) in d3: continue
                t0 = time.time(); gen = torch.Generator().manual_seed(900 + sd + len(nm)); Ps = [G.chain(lambda h, gen=gen, role=role, k=k: sample3(net, h, bstep(h), role, k, gen), x) for _ in range(NS3)]
                DC.rows_from(R3, nm, sd, [G.metrics(P, y) for P in Ps], EV); DC.rows_from(R3, nm + "_med", sd, [G.metrics(np.median(np.stack(Ps), 0), y)], EV); d3.add((nm, sd)); pd.DataFrame(R3).to_csv(fR, index=False); log(f"  [roll] {nm} s{sd}: {NS3} rollouts {time.time() - t0:.0f}s")
    log("dn3 DONE")
if __name__ == "__main__": main()
