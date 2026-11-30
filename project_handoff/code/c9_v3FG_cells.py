# ======================= CELL V3F (diagnose WHY v2's amplitude distribution is off; no training; ~1 min per finished dev system; caches rollouts) =======================
# Per chunk index k: log( std of generated chunk / std of the real chunk k ), median over series/channels.
#   offset already at k=0 and flat in k  -> constant shrinkage / pooled-prior mismatch (not closed-loop drift)
#   starts near 0 and falls/rises with k -> closed-loop scale drift (compounding)
#   IAAFT row = reference for a method with no learned drift (shows the natural chunk-to-chunk wobble).
import glob, os, pickle, numpy as np, pandas as pd, corr3, confirm9 as c9, corrlib as cl, confirm7 as c7
from scipy.stats import skew, kurtosis
DEV_OUT = globals().get("DEV_OUT", "results_v3dev")
def chunk_stats(x, L):
    B, T, D = x.shape; K = T // L; c = x[:, :K * L].reshape(B, K, L, D)
    return c.std(2), c.mean(2), skew(c, axis=2), kurtosis(c, axis=2)                     # each [B,K,D]
def diag_system(r):
    path = os.path.join(DEV_OUT, f"diagF_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L)
    rp = os.path.join(DEV_OUT, f"roll_v2_{r['name']}.npy")
    x = np.load(rp) if os.path.exists(rp) else cl.closed_loop(predictors["panda"], ctx, c9.K, c9.L, h_len=c9.H, correct=c9.cw_correct(cor, sel["s_v2"], True))
    if not os.path.exists(rp): np.save(rp, x)
    ia = c7.iaaft_ctx_rollout(ctx, c9.K * c9.L)
    out = dict(name=r["name"], stratum=r["stratum"])
    sr, mr, kr, kur = chunk_stats(fut, c9.L)
    for nm, a in (("v2", x), ("iaaft", ia)):
        sg, mg, kg, kug = chunk_stats(a, c9.L)
        out[f"{nm}:logstd"] = np.median(np.log((sg + 1e-9) / (sr + 1e-9)), axis=(0, 2))              # [K]
        out[f"{nm}:meanshift"] = np.median((mg - mr) / (fut.std(1, keepdims=True) + 1e-9), axis=(0, 2))
        out[f"{nm}:skew_diff"] = float(np.median(kg[:, 4:] - kr[:, 4:])); out[f"{nm}:kurt_diff"] = float(np.median(kug[:, 4:] - kur[:, 4:]))
    pickle.dump(out, open(path, "wb")); return out
RES = [diag_system(r) for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"v3_{d['stratum']}_{d['name']}_L{d['level']}.pkl"))]]
ks = [0, 1, 2, 3, 6, 12, 20, 27]; tab = {}
for nm in ("v2", "iaaft"):
    M = np.stack([r[f"{nm}:logstd"] for r in RES]); tab[nm] = [round(float(np.median(M[:, k])), 3) for k in ks]
    sl = [np.polyfit(np.arange(len(m)), m, 1)[0] for m in M]
    print(f"{nm:6s} median log(std_gen/std_real) at chunk k={ks}: {tab[nm]}   median slope per chunk {np.median(sl):+.4f}   systems with slope<-0.005: {int(np.sum(np.array(sl) < -0.005))}/{len(sl)}, >+0.005: {int(np.sum(np.array(sl) > 0.005))}/{len(sl)}")
for nm in ("v2", "iaaft"):
    print(f"{nm:6s} median |mean shift|/std over chunks {np.median([np.median(np.abs(r[f'{nm}:meanshift'])) for r in RES]):.3f}   skew diff {np.median([r[f'{nm}:skew_diff'] for r in RES]):+.3f}   excess-kurtosis diff {np.median([r[f'{nm}:kurt_diff'] for r in RES]):+.3f}")
print("per system, v2 log-std ratio at k=0 / k=27:", {r["name"][:10]: (round(float(r["v2:logstd"][0]), 2), round(float(r["v2:logstd"][-1]), 2)) for r in RES})

# ======================= CELL V3G (in-loop marginal calibration vs the post-hoc map; ~3-4 min per dev system; resumable) =======================
# In-loop: after chunk k >= BURN, map the corrected chunk with T = F_ctx^-1 o F_raw, where F_raw is the empirical CDF of all RAW corrected samples so far (this series, this channel) and F_ctx that of the real 512-step context.
# The model then sees calibrated history.  Pre-stated reading (dev only): keep it if  median kl_rg <= 1.2 x post-hoc qmap_ctx (V3E)  AND  kl_rg beats v2 on >= 8 of 10 systems  AND
# dc_abs / irrev / sig_mmd are not worse than v2 by more than 5% (median).  If it is clearly worse than the post-hoc map, calibration interacts badly with the loop.
BURN = 2
def calibrated(base_hook, ctx, burn=BURN):
    raw = []                                                    # raw corrected chunks so far [B,L,D]
    ref = np.sort(ctx, axis=1)                                  # [B,512,D]
    def f(fl, hist, k):
        o = base_hook(fl, hist, k); raw.append(o)
        if k < burn: return o
        pool = np.sort(np.concatenate(raw, 1), axis=1); out = np.empty_like(o); n = pool.shape[1]
        for b in range(o.shape[0]):
            for d in range(o.shape[2]):
                p = (np.searchsorted(pool[b, :, d], o[b, :, d]) + 0.5) / (n + 1)
                out[b, :, d] = np.quantile(ref[b, :, d], np.clip(p, 0.0, 1.0))
        return out.astype(np.float32)
    return f
def nrmse1(x, f):
    sd = f.std(1, keepdims=True) + 1e-9; return np.sqrt((((x[:, :c9.L] - f[:, :c9.L]) / sd) ** 2).mean((1, 2)))
rowsG = []
for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"qmap_{d['stratum']}_{d['name']}.pkl"))]:
    path = os.path.join(DEV_OUT, f"inloop_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsG.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); P = predictors["panda"]
    base = c9.cw_correct(cor, sel["s_v2"], True)
    arms = {"cal_inloop": cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H, correct=calibrated(base, ctx)),
            "anneal_cal_inloop": cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H, correct=calibrated(lambda fl, hist, k: c9.cw_correct(cor, 0.5 + (sel["s_v2"] - 0.5) * min(1.0, k / 6), True)(fl, hist, k), ctx))}
    row = dict(system=r["name"]); Q = pickle.load(open(os.path.join(DEV_OUT, f"qmap_{r['stratum']}_{r['name']}.pkl"), "rb"))
    for nm, a in arms.items():
        m = c7.all_metrics(a, fut, ctx, os_, r["dt"], r["lam"])
        for kk in ("kl_rg", "dc_abs", "irrev", "sig_mmd"): row[f"{nm}:{kk}"] = float(np.median(m[kk]))
        row[f"{nm}:nrmse1"] = float(np.median(nrmse1(a, fut)))
    for nm in ("v2", "qmap_ctx", "iaaft"):
        for kk in ("kl_rg", "dc_abs", "irrev", "sig_mmd"): row[f"{nm}:{kk}"] = Q[f"{nm}:{kk}"]
    pickle.dump(row, open(path, "wb")); rowsG.append(row); print(row["system"], {k: round(v, 2) for k, v in row.items() if k.endswith("kl_rg")}, flush=True)
dG = pd.DataFrame(rowsG)
print("\nmedians over systems (lower better):")
print(pd.DataFrame({m: {a: dG[f"{a}:{m}"].median() for a in ("v2", "cal_inloop", "anneal_cal_inloop", "qmap_ctx", "iaaft")} for m in ("kl_rg", "dc_abs", "irrev", "sig_mmd")}).round(3).to_string())
print("first-chunk NRMSE (anneal_cal_inloop, cal_inloop):", round(dG["anneal_cal_inloop:nrmse1"].median(), 3), round(dG["cal_inloop:nrmse1"].median(), 3), "(panda was about 0.51 on the earlier dev set)")
print("kl_rg: cal_inloop beats v2 on", int((dG["cal_inloop:kl_rg"] < dG["v2:kl_rg"]).sum()), "of", len(dG), "| ratio of medians cal_inloop / qmap_ctx:", round(dG["cal_inloop:kl_rg"].median() / dG["qmap_ctx:kl_rg"].median(), 2))

# ======================= CELL V3H (does the corrector's output keep its dynamics when forced to IAAFT's constraints?  no training; ~3-4 min per dev system; resumable) =======================
# Take the anneal+in-loop-calibrated corrector rollout and, for each 512-step block after the first (steps 512..3583), run n IAAFT iterations STARTING FROM THE CORRECTOR'S BLOCK (not a random shuffle),
# targeting the context's exact Fourier amplitudes and sorted values.  The first block (the skill window) is untouched, so first-chunk skill is unchanged.  n=1,5,20 (more iterations = more constraint, fewer corrector phases kept).
#   kl_rg, dc_abs, sig_mmd -> IAAFT level AND irrev better than IAAFT  : the corrector's phases carry time asymmetry (option 1 works).
#   kl_rg etc -> IAAFT level but irrev stays at IAAFT's                 : constraints are met, but the corrector adds no dynamics beyond IAAFT -> needs a better dynamics model.
#   no better than anneal_cal_inloop                                    : the context's spectrum is not the missing piece.
def iaaft_project(gen, ref, n_iter):
    """gen [T,D] (T = len(ref)), ref [T,D] real context.  Start from gen, alternate (Fourier amplitudes := ref's, phases kept) and (values := ref's sorted values by rank); ends on the rank step."""
    amp = np.abs(np.fft.rfft(ref, axis=0)); srt = np.sort(ref, axis=0); y = gen.astype(np.float64).copy(); D = ref.shape[1]
    for _ in range(n_iter):
        Y = np.fft.rfft(y, axis=0); y = np.fft.irfft(amp * np.exp(1j * np.angle(Y)), n=len(ref), axis=0)
        rk = np.argsort(np.argsort(y, axis=0), axis=0); y = srt[rk, np.arange(D)[None, :]]
    return y.astype(np.float32)
def project_rollout(x, ctx, n_iter, T0=512):
    out = x.copy()
    for b in range(x.shape[0]):
        for s in range(T0, x.shape[1] - T0 + 1, T0): out[b, s:s + T0] = iaaft_project(x[b, s:s + T0], ctx[b], n_iter)
    return out
rowsH = []
for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"inloop_{d['stratum']}_{d['name']}.pkl"))]:
    path = os.path.join(DEV_OUT, f"proj_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsH.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); P = predictors["panda"]
    rp = os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")
    if os.path.exists(rp): x = np.load(rp)
    else:
        x = cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H, correct=calibrated(lambda fl, hist, k: c9.cw_correct(cor, 0.5 + (sel["s_v2"] - 0.5) * min(1.0, k / 6), True)(fl, hist, k), ctx)); np.save(rp, x)
    row = dict(system=r["name"]); G_ = pickle.load(open(os.path.join(DEV_OUT, f"inloop_{r['stratum']}_{r['name']}.pkl"), "rb"))
    arms = {"acal": x, **{f"proj{n}": project_rollout(x, ctx, n) for n in (1, 5, 20)}}
    for nm, a in arms.items():
        m = c7.all_metrics(a, fut, ctx, os_, r["dt"], r["lam"])
        for kk in ("kl_rg", "dc_abs", "irrev", "sig_mmd"): row[f"{nm}:{kk}"] = float(np.median(m[kk]))
        row[f"{nm}:copy"] = float(np.median(m["copy"]))
    for kk in ("kl_rg", "dc_abs", "irrev", "sig_mmd"): row[f"iaaft:{kk}"] = G_[f"iaaft:{kk}"]; row[f"v2:{kk}"] = G_[f"v2:{kk}"]
    pickle.dump(row, open(path, "wb")); rowsH.append(row); print(row["system"], {k: round(v, 2) for k, v in row.items() if k.endswith("kl_rg")}, flush=True)
dH = pd.DataFrame(rowsH)
print("\nmedians over systems (lower better):")
print(pd.DataFrame({m: {a: dH[f"{a}:{m}"].median() for a in ("v2", "acal", "proj1", "proj5", "proj20", "iaaft")} for m in ("kl_rg", "dc_abs", "irrev", "sig_mmd")}).round(3).to_string())
print("copy ratio (median):", {a: round(dH[f"{a}:copy"].median(), 2) for a in ("acal", "proj1", "proj5", "proj20")}, "(gate >= 0.5)")

# ======================= CELL V3I (accumulated pointwise error along the rollout, as in Panda's own protocol: error over the first H steps, H = 128 ... 3584; ~1-2 min per system; resumable) =======================
# NRMSE_H = sqrt(mean over the first H steps of ((gen - real)/std_real)^2).  1.0 = same as predicting the context mean (climatology; the series are context-normalised, so that is the zero line).
# sqrt(2) = about what ANY statistically faithful generator scores once it has decorrelated from the real path (two independent draws).  Compare arms to the 'clim' and 'persist' rows.
HS = (128, 256, 512, 1024, 2048, 3072, 3584)
def nrmse_h(x, f, H):
    sd = f.std(1, keepdims=True) + 1e-9; return float(np.median(np.sqrt((((x[:, :H] - f[:, :H]) / sd) ** 2).mean((1, 2)))))
rowsI = []
for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_v2_{d['name']}.npy"))]:
    path = os.path.join(DEV_OUT, f"acc_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsI.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); P = predictors["panda"]
    rp = os.path.join(DEV_OUT, f"roll_panda_{r['name']}.npy")
    if os.path.exists(rp): xp = np.load(rp)
    else: xp = cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H); np.save(rp, xp)
    arms = {"panda": xp, "v2": np.load(os.path.join(DEV_OUT, f"roll_v2_{r['name']}.npy")), "iaaft": c7.iaaft_ctx_rollout(ctx, c9.K * c9.L), "parrot": lh.parrot_batch(ctx, c9.K * c9.L, 48),
            "persist": np.repeat(ctx[:, -1:], c9.K * c9.L, 1), "clim": np.zeros_like(fut)}
    ap = os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")
    if os.path.exists(ap): arms["anneal_cal"] = np.load(ap)
    row = dict(system=r["name"]); [row.update({f"{a}:{H}": nrmse_h(x, fut, H) for H in HS}) for a, x in arms.items()]
    pickle.dump(row, open(path, "wb")); rowsI.append(row); print(row["system"], {a: round(row[f"{a}:3584"], 2) for a in arms}, flush=True)
dI = pd.DataFrame(rowsI); names_ = [a for a in ("panda", "v2", "anneal_cal", "iaaft", "parrot", "persist", "clim") if f"{a}:128" in dI]
print("\nmedian NRMSE over the first H steps (rows = arm, columns = H; 1.0 = predicting the mean):")
print(pd.DataFrame({H: {a: dI[f"{a}:{H}"].median() for a in names_} for H in HS}).round(3).to_string())
