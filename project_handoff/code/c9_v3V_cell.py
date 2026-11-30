# ======================= CELL V3V (controls for V3U: noise-only / Wiener-only, amplitude-calibrated ridge, small sigma0; no training; ~6-9 min per dev system; resumable) =======================
# V3U: pooled denoiser on an in-context ridge base FAILED (0/10).  dc rose with sigma0 on 10/10 systems and with amplitude (stdr 0.07 -> 1.14); ridge alone had dc 3.82 at stdr 0.07.
# Three open alternatives, one control each (all closed loop, 28 chunks, tail metrics, same ridge base fitted on the real 512 context):
#   (B) is the DENOISER what raises dc, or the noise itself?     -> nz{s}: ridge + white noise sigma s (no denoising);  wi{s}: ridge + noise + pooled-Wiener shrink (no network);  rc{s}: ridge + noise + the network (as in U), s in 0.03, 0.1, 0.3.
#   (A) is ridge's dc advantage only a collapsed amplitude?      -> ridgeC: ridge with each chunk's deviation rescaled to the context std (cap x30);  rcC{s}: ridgeC + network, s in 0.1, 0.3.
#   (C) does a SMALL sigma0 (0.03, 0.1) keep local flow?         -> rc0.03, rc0.1 (V3Q: real chunk + noise 0.1 + denoise has dc 2.42; at 0.3, 4.05).
# References: iaaft, v2_cl, acal_cl (stored files), ridge (recomputed).  Metrics as in U (kl_rg, dc_abs, dc_signed, irrev, copy, stdr, nrmse128/256/512, div).
# Pre-stated readings (dev10; medians; 'ok' = per-system counts out of 10):
#   VB (denoiser role), at s in {0.1, 0.3}:  network HELPS   if dc(rc) <= dc(nz) - 0.5 on >= 7/10;   network HURTS if dc(rc) >= dc(wi) + 0.5 on >= 7/10;   else 'network ~ Wiener/noise: the damage is the noise itself, not the network'.
#   VA (amplitude confound):  CONFIRMED if ridgeC dc >= ridge dc + 1 on >= 7/10 AND median ridgeC dc > iaaft - 1;   REFUTED if ridgeC dc <= iaaft - 1 on >= 5/10 (then the base carries local-flow information beyond amplitude; still check kl/stdr);   else mixed.
#   VC (go/no-go for the route):  PROMISING if some rc/rcC arm has dc <= iaaft - 1 on >= 5/10 AND median stdr in [0.7, 1.4] AND median kl <= 2 x iaaft AND copy >= 0.5;   CLOSED if no arm of any kind has dc <= iaaft - 1 on >= 3/10 together with stdr in [0.7, 1.4] per system.
#   Also printed: Spearman(dc, stdr) across all (system, arm) pairs and within systems, to see how much of dc is amplitude.
# Not tested: other seeds, nonlinear base, long-run stability selection, test split, retraining with an in-context input.
import zlib, os, pickle, numpy as np, pandas as pd, torch, corrlib as cl, confirm9 as c9, confirm7 as c7
from scipy.stats import spearmanr
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); L_ = c9.L; H_ = c9.H; CT = 512
RC = (0.03, 0.1, 0.3); NZ = (0.1, 0.3); RCC = (0.1, 0.3)
def ridge_fit(X, Y, lam):
    mu, sd = X.mean(0), X.std(0) + 1e-8; Z = (X - mu) / sd; ym = Y.mean(0)
    W = np.linalg.solve(Z.T @ Z + lam * len(Z) * np.eye(Z.shape[1]), Z.T @ (Y - ym)); return lambda Xn: ((Xn - mu) / sd) @ W + ym
def fit_series(z):
    st = list(range(H_, CT - L_ + 1, 2)); hist = np.stack([z[s - H_:s] for s in st]); hl = hist[:, -1]; X = np.concatenate([hist - hl[:, None], hl[:, None]], 1); Y = np.stack([z[s:s + L_] for s in st]) - hl[:, None]
    cut = int(0.75 * len(st)); best = None
    for lam in (1e-3, 1e-2, 1e-1):
        f = ridge_fit(X[:cut], Y[:cut], lam); e = float(((f(X[cut:]) - Y[cut:]) ** 2).mean()); best = (e, lam) if best is None or e < best[0] else best
    return ridge_fit(X, Y, best[1])
def ridge_predictor(ctx):
    n, _, D = ctx.shape; fits = [[fit_series(ctx[i, :, c].astype(np.float64)) for c in range(D)] for i in range(n)]; lo, hi = ctx.min(1), ctx.max(1); rng_ = hi - lo
    def f(traj):
        out = np.zeros((traj.shape[0], L_, D), np.float32)
        for i in range(traj.shape[0]):
            for c in range(D):
                h = traj[i, -H_:, c].astype(np.float64); hl = h[-1]; p = hl + fits[i][c](np.concatenate([h - hl, [hl]])[None])[0]
                out[i, :, c] = np.clip(p, lo[i, c] - 3 * rng_[i, c], hi[i, c] + 3 * rng_[i, c])
        return out
    return f
def calibrated(pr, ctx):
    sdc = ctx.std(1)
    def f(traj):
        p = pr(traj); m = p.mean(1, keepdims=True); sd = p.std(1, keepdims=True) + 1e-6; fac = np.minimum(sdc[:, None, :] / sd, 30.0)
        return (m + (p - m) * fac).astype(np.float32)
    return f
def _flat(fl, hist):
    B, Lc, D = fl.shape; return np.ascontiguousarray(fl.transpose(0, 2, 1).reshape(B * D, Lc, 1)), np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1)), (B, D, Lc)
def noise_correct(s0):
    def f(fl, hist, k):
        a, h, (B, D, Lc) = _flat(fl, hist); rs = np.random.default_rng(7 + k); o = a + s0 * rs.standard_normal(a.shape).astype(np.float32); return o.reshape(B, D, Lc).transpose(0, 2, 1)
    return f
@torch.no_grad()
def wiener_correct(s0):
    net = cor.ema
    def f(fl, hist, k):
        a, h, (B, D, Lc) = _flat(fl, hist); n = a.shape[0]; hl = h[:, -1:, :]; x0 = torch.from_numpy(a - hl).float(); c0 = net.to_coef(x0)
        g = torch.Generator().manual_seed(7 + k); cn = c0 + s0 * torch.randn(c0.shape, generator=g); S = net.s_for(None, n); den = S ** 2 / (s0 ** 2 + S ** 2) * cn
        o = net.from_coef(den).numpy() + hl; return o.reshape(B, D, Lc).transpose(0, 2, 1)
    return f
def metrics(x, fut, ctx, os_, r):
    TL = c7.TAIL; m = c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"]); row = {}; lo = ctx.min(1)[:, None, :]; rng_ = (ctx.max(1) - ctx.min(1))[:, None, :]
    for k in ("kl_rg", "dc_abs", "irrev", "copy"): row[k] = float(np.median(m[k]))
    row["dc_signed"] = float(np.median([np.log(os_.err(x[i, -TL:]) / (os_.err(fut[i, -TL:]) + 1e-12) + 1e-12) for i in range(len(fut))]))
    row["stdr"] = float(np.median([np.mean(x[i, -TL:].std(0) / (fut[i, -TL:].std(0) + 1e-9)) for i in range(len(fut))]))
    for h in (128, 256, 512): row[f"nrmse{h}"] = float(np.median([np.sqrt(np.mean((x[i, :h] - fut[i, :h]) ** 2) / (np.mean(fut[i, :h] ** 2) + 1e-12)) for i in range(len(fut))]))
    row["div"] = float(np.mean([np.any((x[i] < lo[i] - 3 * rng_[i]) | (x[i] > lo[i] + 4 * rng_[i])) for i in range(len(fut))])); return row
def run_v(r):
    path = os.path.join(DEV_OUT, f"ridgebase2_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); T = c9.K * c9.L; os_ = c7.OneStep(judge); pr = ridge_predictor(ctx); prC = calibrated(pr, ctx)
    arms = {"iaaft": c7.iaaft_ctx_rollout(ctx, T)}
    for nm in ("v2", "acal"):
        p = os.path.join(DEV_OUT, f"roll_{nm}_{r['name']}.npy")
        if os.path.exists(p): arms[nm + "_cl"] = np.load(p)
    arms["ridge"] = cl.closed_loop(pr, ctx, c9.K, c9.L, h_len=c9.H); arms["ridgeC"] = cl.closed_loop(prC, ctx, c9.K, c9.L, h_len=c9.H)
    for s in NZ: arms[f"nz{s:g}"] = cl.closed_loop(pr, ctx, c9.K, c9.L, h_len=c9.H, correct=noise_correct(s)); arms[f"wi{s:g}"] = cl.closed_loop(pr, ctx, c9.K, c9.L, h_len=c9.H, correct=wiener_correct(s))
    for s in RC: arms[f"rc{s:g}"] = cl.closed_loop(pr, ctx, c9.K, c9.L, h_len=c9.H, correct=c9.cw_correct(cor, s, True))
    for s in RCC: arms[f"rcC{s:g}"] = cl.closed_loop(prC, ctx, c9.K, c9.L, h_len=c9.H, correct=c9.cw_correct(cor, s, True))
    row = dict(system=r["name"], D=int(ctx.shape[-1]))
    for nm, x in arms.items():
        for k, v in metrics(x, fut, ctx, os_, r).items(): row[f"{nm}:{k}"] = v
    pickle.dump(row, open(path, "wb")); print("V", row["system"], {a: round(row[f"{a}:dc_abs"], 2) for a in arms}, flush=True); return row
dV = pd.DataFrame([run_v(r) for r in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy"))]); n = len(dV); ia = dV["iaaft:dc_abs"]
AV = [a for a in ["iaaft", "v2_cl", "acal_cl", "ridge", "ridgeC"] + [f"nz{s:g}" for s in NZ] + [f"wi{s:g}" for s in NZ] + [f"rc{s:g}" for s in RC] + [f"rcC{s:g}" for s in RCC] if f"{a}:dc_abs" in dV]
print(f"\n===== V3V (n={n} dev systems; medians; closed loop; ridge base fitted on the real 512 context) =====")
print(pd.DataFrame({m: {a: dV[f"{a}:{m}"].median() for a in AV} for m in ("dc_abs", "dc_signed", "kl_rg", "irrev", "copy", "stdr", "nrmse128", "nrmse256", "nrmse512", "div")}).round(3).to_string())
print("\n#systems dc_abs <= iaaft - 1 | stdr in [0.7,1.4] | both on the same system | kl ratio to iaaft | copy:")
for a in AV:
    if a == "iaaft": continue
    ok = (dV[f"{a}:dc_abs"] <= ia - 1); st = dV[f"{a}:stdr"].between(0.7, 1.4)
    print(f"  {a:8s} dc {int(ok.sum()):2d}/{n} | stdr ok {int(st.sum()):2d}/{n} | both {int((ok & st).sum()):2d}/{n} | kl x{dV[f'{a}:kl_rg'].median() / dV['iaaft:kl_rg'].median():6.2f} | copy {dV[f'{a}:copy'].median():.2f}")
print("\nVB  denoiser role (per system, dc): count rc<=nz-0.5 | count rc>=wi+0.5")
for s in NZ:
    if f"rc{s:g}:dc_abs" in dV:
        help_ = int((dV[f"rc{s:g}:dc_abs"] <= dV[f"nz{s:g}:dc_abs"] - 0.5).sum()); hurt = int((dV[f"rc{s:g}:dc_abs"] >= dV[f"wi{s:g}:dc_abs"] + 0.5).sum())
        print(f"  s={s:g}: median dc nz {dV[f'nz{s:g}:dc_abs'].median():.2f} | wi {dV[f'wi{s:g}:dc_abs'].median():.2f} | rc {dV[f'rc{s:g}:dc_abs'].median():.2f} -> HELPS {help_}/{n} (needs >=7), HURTS {hurt}/{n} (needs >=7)")
conf = int((dV["ridgeC:dc_abs"] >= dV["ridge:dc_abs"] + 1).sum()); refu = int((dV["ridgeC:dc_abs"] <= ia - 1).sum())
print(f"\nVA  amplitude confound: ridgeC dc {dV['ridgeC:dc_abs'].median():.2f} vs ridge {dV['ridge:dc_abs'].median():.2f} vs iaaft {ia.median():.2f}; ridgeC >= ridge+1 on {conf}/{n}; ridgeC <= iaaft-1 on {refu}/{n} ->",
      "CONFIRMED" if conf >= 7 and dV["ridgeC:dc_abs"].median() > ia.median() - 1 else ("REFUTED" if refu >= 5 else "mixed"))
cand = [a for a in AV if a.startswith("rc")]; both = {a: int(((dV[f"{a}:dc_abs"] <= ia - 1) & dV[f"{a}:stdr"].between(0.7, 1.4)).sum()) for a in AV if a not in ("iaaft",)}
prom = [a for a in cand if (dV[f"{a}:dc_abs"] <= ia - 1).sum() >= 5 and 0.7 <= dV[f"{a}:stdr"].median() <= 1.4 and dV[f"{a}:kl_rg"].median() <= 2 * dV["iaaft:kl_rg"].median() and dV[f"{a}:copy"].median() >= 0.5]
print("VC  route:", "PROMISING " + str(prom) if prom else ("CLOSED (no arm with dc<=iaaft-1 AND stdr ok on >=3/10)" if max(both.values()) < 3 else "OPEN: arms with dc and stdr both ok on >=3 systems: " + str({a: v for a, v in both.items() if v >= 3})))
allr = [(dV.loc[i, f"{a}:dc_abs"], dV.loc[i, f"{a}:stdr"], i) for a in AV for i in dV.index]
print(f"\nSpearman(dc, stdr) over all (system, arm) pairs: {spearmanr([x[0] for x in allr], [x[1] for x in allr])[0]:+.2f}; within system (median over systems): {np.median([spearmanr([dV.loc[i, f'{a}:dc_abs'] for a in AV], [dV.loc[i, f'{a}:stdr'] for a in AV])[0] for i in dV.index]):+.2f}")
print("per-system dc  iaaft / ridge / ridgeC / nz0.3 / wi0.3 / rc0.1 / rc0.3 / rcC0.1:", {s[:10]: tuple(round(float(dV.loc[dV.system == s, f"{a}:dc_abs"].iloc[0]), 2) for a in ("iaaft", "ridge", "ridgeC", "nz0.3", "wi0.3", "rc0.1", "rc0.3", "rcC0.1")) for s in dV["system"]})
