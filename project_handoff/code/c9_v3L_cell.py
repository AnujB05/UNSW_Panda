# ======================= CELL V3L (does dc_abs have resolution?  is it driven by seams / a few outlier steps?  no training; ~1 min per dev system; resumable) =======================
# dc_ratio (confirm7) = mean squared one-step error of a kNN model (fitted on real train) on the generated tail / the same on the real tail;  dc_abs = |log ratio|.
# A MEAN of squared errors is dominated by a few large steps: every seam (iaaft_ctx blocks of 512, corrector chunks of 128, projected blocks of 512) injects a jump.
# Variants (all on the same steps for every arm):
#   dc_mean   : the existing definition
#   dc_med    : ratio of MEDIAN squared one-step errors (robust to a few huge steps)
#   dc_noseam : mean, after dropping every one-step window that touches a multiple of 128 (all arms get the same mask, real ones too)
#   top1      : share of the generated tail's total squared error carried by its worst 1% of steps (high = outlier-driven)
# Reference groups, same rules as confirm7.validity: floor = real last 1792 vs real first 1792; iaaft_real / ar_real = CONTIGUOUS surrogate of the real last 1792 vs real first 1792 (no seams).
# Pre-stated reading (dev only):
#   iaaft_real and ar_real clearly above floor under dc_med / dc_noseam           -> the metric can separate surrogates from real; then read the rollout arms by that variant.
#   rollout arms drop towards floor under dc_noseam/dc_med (esp. iaaft_ctx, proj) -> the 5.7-6.9 band was seams/outliers, not dynamics (so 'nobody has dynamics' is NOT established).
#   iaaft_real itself ~5-6 under every variant                                       -> the judge is coarse/off-manifold-saturated; dc_abs cannot rank non-copying generators, use irrev/sig_mmd only.
import glob, os, pickle, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
DEV_OUT = globals().get("DEV_OUT", "results_v3dev")
def sq_errs(os_, x, off, w=128):
    m = os_.m; idx = np.arange(m, len(x) - 1, 2); X = np.stack([x[i - m:i].ravel() for i in idx]); _, j = os_.tree.query(X, k=os_.k)
    sq = ((os_.Y[j].mean(1) - x[idx]) ** 2).mean(1); near = ((idx + off) % w) <= (m - 1)
    return sq, near
def dc_variants(os_, g, off_g, r, off_r):
    sg, ng = sq_errs(os_, g, off_g); sr, nr = sq_errs(os_, r, off_r); lg = lambda a, b: float(abs(np.log(max(a / (b + 1e-18), 1e-9))))
    top = np.sort(sg)[-max(1, len(sg) // 100):].sum() / (sg.sum() + 1e-18)
    return dict(dc_mean=lg(sg.mean(), sr.mean()), dc_med=lg(np.median(sg), np.median(sr)), dc_noseam=lg(sg[~ng].mean(), sr[~nr].mean()), top1=float(top))
VAR = ("dc_mean", "dc_med", "dc_noseam", "top1")
rowsL = []
for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{d['name']}.npy"))]:
    path = os.path.join(DEV_OUT, f"dcres_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsL.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); P = predictors["panda"]; T = c9.K * c9.L; TL = c7.TAIL
    xa = np.load(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")); rp = os.path.join(DEV_OUT, f"roll_panda_{r['name']}.npy")
    if os.path.exists(rp): xp = np.load(rp)
    else: xp = cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H); np.save(rp, xp)
    v2p = os.path.join(DEV_OUT, f"roll_v2_{r['name']}.npy")
    arms = {"panda": xp, "acal": xa, "proj20": project_rollout(xa, ctx, 20), "iaaft_ctx": c7.iaaft_ctx_rollout(ctx, T), "parrot": c7.lh.parrot_batch(ctx, T, 48)}
    if os.path.exists(v2p): arms["v2"] = np.load(v2p)
    per = {a: [] for a in list(arms) + ["floor", "iaaft_real", "ar_real"]}
    for i in range(len(fut)):
        a_, b_ = fut[i, :1792], fut[i, -1792:]
        per["floor"].append(dc_variants(os_, b_, T - 1792, a_, 0))
        per["iaaft_real"].append(dc_variants(os_, c7.iaaft(b_, seed=i), T - 1792, a_, 0))
        per["ar_real"].append(dc_variants(os_, c7.ar_on(b_, seed=i), T - 1792, a_, 0))
        for nm, x in arms.items(): per[nm].append(dc_variants(os_, x[i, -TL:], T - TL, fut[i, -TL:], T - TL))
    row = dict(system=r["name"]); [row.update({f"{a}:{v}": float(np.median([d[v] for d in L_])) for v in VAR}) for a, L_ in per.items()]
    pickle.dump(row, open(path, "wb")); rowsL.append(row); print(row["system"], {a: round(row[f"{a}:dc_mean"], 2) for a in per}, flush=True)
dL = pd.DataFrame(rowsL); AL = [a for a in ("floor", "iaaft_real", "ar_real", "panda", "v2", "acal", "proj20", "iaaft_ctx", "parrot") if f"{a}:dc_mean" in dL]
print("\nmedians over systems (dc_*: lower better, 0 = as one-step consistent as the real tail; top1 = share of squared error in worst 1% of steps):")
print(pd.DataFrame({v: {a: dL[f"{a}:{v}"].median() for a in AL} for v in VAR}).round(3).to_string())
print("\nseparation of CONTIGUOUS surrogates from the floor (median over systems of dc_x - dc_floor), per variant:")
print(pd.DataFrame({v: {s: float((dL[f"{s}:{v}"] - dL[f"floor:{v}"]).median()) for s in ("iaaft_real", "ar_real")} for v in VAR[:3]}).round(3).to_string())
print("systems where iaaft_real is above floor by > 0.5 under dc_mean / dc_med / dc_noseam:", {v: int(((dL[f"iaaft_real:{v}"] - dL[f"floor:{v}"]) > 0.5).sum()) for v in VAR[:3]}, "of", len(dL))
