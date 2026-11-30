# ======================= CELL V3U (in-context ridge base + the existing POOLED denoiser: can an in-context dynamics source give the corrector something to keep?  no training; ~3-5 min per dev system; resumable) =======================
# Idea (from V3S/V3T): the history -> chunk map is system specific; a per-series ridge fitted on the 512-sample context captures it (R2 0.7-0.85 on the predictable systems), the pooled corrector does not.
# Here the BASE of the closed loop is the in-context ridge forecast (direct 128-step forecast from the last 32 samples; fitted ONCE on the real context, lambda chosen on the last quarter of the context windows, per channel),
# and the unchanged pooled corrector (v2 weights, noise_init) is applied at SMALL sigma0 to restore texture while keeping the base's low band.  Nothing is trained; Panda is not used.
# Arms (closed loop, 28 chunks, tail metrics on the last 2048 steps):  ridge (no correction)  |  r0.3, r1, r3 (ridge base + corrector at sigma0 0.3 / 1 / 3)  |  references iaaft, v2cl, acal_cl (stored files, if present).
# Metrics: kl_rg, dc_abs, dc_signed, irrev, copy, stdr (median over series of tail std(gen)/std(real); 1 = right amplitude), nrmse at 128/256/512 (RMSE of the first H steps / RMS of the real future = error of the context-mean predictor; Panda is about 0.51 / 0.72 / 0.86 on these systems), div (share of series whose rollout leaves 3x the context range).
# Pre-stated reading (dev10 clean systems, medians; iaaft dc about 5.67, kl 0.875):
#   GO       some r-arm has dc_abs <= iaaft - 1 nat on >= 7/10 systems AND kl_rg <= 1.15 x iaaft AND copy >= 0.5 AND stdr in [0.7, 1.4]  -> an in-context dynamics base plus the pooled denoiser reproduces local flow: build the in-context conditioning into the corrector.
#   PARTIAL  dc condition holds but kl or stdr fails                                                                   -> in-context base helps local flow but needs amplitude calibration / stability (add in-loop calibration and a restart/clip rule), then retest.
#   FAIL     dc <= iaaft - 1 on fewer than 5/10 systems for every r-arm                                                -> a LINEAR in-context base plus the pooled denoiser does not recover local flow; the route needs a nonlinear in-context model (NVAR with long-run selection) or the diagnostic framing.
#   Also read per system: the predictable systems (V3S: Atmospheric, CaTwo, CarrollRossler are among them) should do best; if only those improve, the effect is oscillator extrapolation, not chaos-general.
# Not tested here: amplitude calibration (a ridge forecast shrinks toward the mean), long-run stability selection, nonlinear in-context models, other seeds.
import zlib, glob, os, pickle, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); L_ = c9.L; H_ = c9.H; CT = 512; S0S = (0.3, 1.0, 3.0)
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
    n, _, D = ctx.shape; fits = [[fit_series(ctx[i, :, c].astype(np.float64)) for c in range(D)] for i in range(n)]
    lo, hi = ctx.min(1), ctx.max(1); rng_ = hi - lo; div = np.zeros(n, bool)
    def f(traj):
        out = np.zeros((traj.shape[0], L_, D), np.float32)
        for i in range(traj.shape[0]):
            for c in range(D):
                h = traj[i, -H_:, c].astype(np.float64); hl = h[-1]; p = hl + fits[i][c](np.concatenate([h - hl, [hl]])[None])[0]
                out[i, :, c] = np.clip(p, lo[i, c] - 3 * rng_[i, c], hi[i, c] + 3 * rng_[i, c])
        return out
    return f
def run_u(r):
    path = os.path.join(DEV_OUT, f"ridgebase_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); T = c9.K * c9.L; TL = c7.TAIL; os_ = c7.OneStep(judge); pr = ridge_predictor(ctx)
    arms = {"iaaft": c7.iaaft_ctx_rollout(ctx, T)}
    for nm in ("v2", "acal"):
        p = os.path.join(DEV_OUT, f"roll_{nm}_{r['name']}.npy")
        if os.path.exists(p): arms[nm + "_cl"] = np.load(p)
    arms["ridge"] = cl.closed_loop(pr, ctx, c9.K, c9.L, h_len=c9.H)
    for s0 in S0S: arms[f"r{s0:g}"] = cl.closed_loop(pr, ctx, c9.K, c9.L, h_len=c9.H, correct=c9.cw_correct(cor, s0, True))
    row = dict(system=r["name"], D=int(ctx.shape[-1])); rng_ = (ctx.max(1) - ctx.min(1))[:, None, :]; lo = ctx.min(1)[:, None, :]
    for nm, x in arms.items():
        m = c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"])
        for k in ("kl_rg", "dc_abs", "irrev", "copy"): row[f"{nm}:{k}"] = float(np.median(m[k]))
        row[f"{nm}:dc_signed"] = float(np.median([np.log(os_.err(x[i, -TL:]) / (os_.err(fut[i, -TL:]) + 1e-12) + 1e-12) for i in range(len(fut))]))
        row[f"{nm}:stdr"] = float(np.median([np.mean(x[i, -TL:].std(0) / (fut[i, -TL:].std(0) + 1e-9)) for i in range(len(fut))]))
        for h in (128, 256, 512): row[f"{nm}:nrmse{h}"] = float(np.median([np.sqrt(np.mean((x[i, :h] - fut[i, :h]) ** 2) / (np.mean(fut[i, :h] ** 2) + 1e-12)) for i in range(len(fut))]))
        row[f"{nm}:div"] = float(np.mean([np.any((x[i] < lo[i] - 3 * rng_[i]) | (x[i] > lo[i] + 4 * rng_[i])) for i in range(len(fut))]))
    pickle.dump(row, open(path, "wb")); print("U", row["system"], {a: round(row[f"{a}:dc_abs"], 2) for a in arms}, flush=True); return row
dU = pd.DataFrame([run_u(r) for r in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy"))])
AU = [a for a in ["iaaft", "v2_cl", "acal_cl", "ridge"] + [f"r{s:g}" for s in S0S] if f"{a}:dc_abs" in dU]; n = len(dU); ia = dU["iaaft:dc_abs"]
print(f"\n===== V3U (n={n} dev systems; medians; closed loop; ridge base fitted on the real 512 context) =====")
print(pd.DataFrame({m: {a: dU[f"{a}:{m}"].median() for a in AU} for m in ("dc_abs", "dc_signed", "kl_rg", "irrev", "copy", "stdr", "nrmse128", "nrmse256", "nrmse512", "div")}).round(3).to_string())
print("\n#systems dc_abs <= iaaft - 1 nat | kl ratio to iaaft (median) | stdr in [0.7,1.4] | copy >= 0.5:")
for a in AU:
    if a == "iaaft": continue
    print(f"  {a:8s} dc {int((dU[f'{a}:dc_abs'] <= ia - 1).sum()):2d}/{n} | kl x{dU[f'{a}:kl_rg'].median() / dU['iaaft:kl_rg'].median():5.2f} | stdr ok {int(dU[f'{a}:stdr'].between(0.7, 1.4).sum()):2d}/{n} | copy {dU[f'{a}:copy'].median():.2f}")
good = [a for a in AU if a.startswith("r") and a != "ridge" and (dU[f"{a}:dc_abs"] <= ia - 1).sum() >= 7 and dU[f"{a}:kl_rg"].median() <= 1.15 * dU["iaaft:kl_rg"].median() and dU[f"{a}:copy"].median() >= 0.5 and 0.7 <= dU[f"{a}:stdr"].median() <= 1.4]
dcok = [a for a in AU if a.startswith("r") and a != "ridge" and (dU[f"{a}:dc_abs"] <= ia - 1).sum() >= 7]
print("\nVERDICT:", "GO " + str(good) if good else ("PARTIAL (dc ok, kl/stdr not): " + str(dcok) if dcok else ("FAIL (dc <= iaaft-1 on < 5/10 for every r-arm)" if all((dU[f"{a}:dc_abs"] <= ia - 1).sum() < 5 for a in AU if a.startswith("r") and a != "ridge") else "between FAIL and PARTIAL: see counts")))
print("per-system dc  iaaft / ridge / r0.3 / r1 / r3:", {s[:10]: tuple(round(float(dU.loc[dU.system == s, f"{a}:dc_abs"].iloc[0]), 2) for a in ("iaaft", "ridge", "r0.3", "r1", "r3")) for s in dU["system"]})
