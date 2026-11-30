# CELL 17 [CHRONOS AS THE BASE FORECASTER -- is the ETT picture Panda-specific?] -- paste AFTER cell 15 (needs its functions `metrics`, `_cw`, constants HZS, and the saved results_confirm11/real_roll_<ds>.npz); `cor` (cell 6) optional.
# Purpose: the corrector must NOT be Panda-specific. Same 4 ETT sets, same windows, same protocol (closed loop, 6 chunks of 128, first 720 steps), same free in-context members (ridge_ar, snaive_d read from the saved Panda run: they do not depend on the base).
# Base = Chronos-T5-small via the notebook's existing dg.ChronosAdapter (univariate: each channel forecast independently; median of 8 samples, seed fixed -> stochastic, one run).
# Arms per base b in {panda (read from saved), chronos}: b raw | blend_b_r=(b+ridge)/2 | blend_b_s=(b+snaive_d)/2 | blend_b_rs=(b+ridge+snaive_d)/3 | h4_iaaft analogue (base first 512 steps + the SAME saved IAAFT tail) | b_qmap (tail beyond 256 mapped to context marginal) | cor_tw01 / cor_ode05 applied to the base's chunks (if `cor` exists).
# Pre-stated rules (cells = 4 datasets x horizons 96/192/336/720; MSE train-standardised, mean over windows):
#  A1  (descriptive) Chronos vs Panda raw MSE per cell; Chronos 'meaningful base' if <= best free baseline in >= 50% of cells (same R1 as before).
#  A2  blend gain is FORECASTER-AGNOSTIC if blend_b_rs / b < 0.95 in >= 70% of cells for BOTH b = panda and b = chronos. If it holds for only one, it is base-specific and must not be claimed as general.
#  A3  the per-cell pattern is a property of the data/in-context information if the Spearman correlation across the 16 cells of (blend_p_rs/panda) vs (blend_c_rs/chronos) is >= 0.5.
#  A4  the pointwise-vs-distribution trade-off is base-independent if, for chronos, (h4_iaaft analogue and qmap) have h720 MSE ratio > 1.05 in >= 3/4 datasets AND ACF-error and spectral-Hellinger at 720 below the raw base in >= 3/4 datasets (as observed for Panda).
#  A5  existing corrector arms (if present): do-no-harm vs Chronos by the same rule as R2 (<=1.05 in >= 70% of cells; gain <0.95 in >= 70%).
#  Caveats: 2 independent sources only (h/m versions share series); overlapping windows; Chronos sampling noise unmeasured (one seed); only Chronos-T5-small.
from scipy.stats import spearmanr
CHR_NAME = "amazon/chronos-t5-small"
CHR_COR = False      # True also runs the two corrector arms on Chronos (A5): 3x the Chronos calls. Expect ~6 batched Chronos calls per dataset without it; time the first dataset before enabling.
if "chronos_predict" not in globals():
    if "USE_STUB" in globals() and USE_STUB: chronos_predict = lambda c: (0.8 * c[:, -128:, :] + 0.2 * c.mean(1, keepdims=True)).astype(np.float32)
    else:
        from chronos import ChronosPipeline
        _dev = "cuda" if torch.cuda.is_available() else "cpu"
        _cp = ChronosPipeline.from_pretrained(CHR_NAME, device_map=_dev, torch_dtype=torch.float32); torch.manual_seed(0)
        _ca = dg.ChronosAdapter(_cp, c9.L, 512, num_samples=8); chronos_predict = _ca.predict_batch
NAMES_C = [os.path.basename(f)[10:-4] for f in sorted(glob.glob(os.path.join(OUT, "real_roll_E*.npz")))] + [os.path.basename(f)[10:-4] for f in sorted(glob.glob(os.path.join(OUT, "real_roll_w*.npz")))]
NAMES_C = [n for n in NAMES_C if not n.startswith("chronos_")]
RC = {}; t0 = time.time()
for nm in NAMES_C:
    d = dict(np.load(os.path.join(OUT, f"real_roll_{nm}.npz"))); ctx_n, fut_n, sr = d["ctx"], d["fut"], d["sr"]; A = {}
    for b, base_fn in (("panda", None), ("chronos", chronos_predict)):
        if b == "panda": raw = d["panda"]
        else:
            raw = cl.closed_loop(base_fn, ctx_n, KCH, c9.L, h_len=32)[:, :HMAX]
            if CHR_COR and RUN_COR_ARMS:
                A["chronos_cor_tw01"] = cl.closed_loop(base_fn, ctx_n, KCH, c9.L, h_len=32, correct=_cw(cor, "tweedie", 0.1))[:, :HMAX]
                A["chronos_cor_ode05"] = cl.closed_loop(base_fn, ctx_n, KCH, c9.L, h_len=32, correct=_cw(cor, "ode", 0.5))[:, :HMAX]
        A[b] = raw
        A[f"{b}_blend_r"] = 0.5 * (raw + d["ridge_ar"]); A[f"{b}_blend_s"] = 0.5 * (raw + d["snaive_d"]); A[f"{b}_blend_rs"] = (raw + d["ridge_ar"] + d["snaive_d"]) / 3
        A[f"{b}_h4iaaft"] = np.concatenate([raw[:, :4 * c9.L], d["tail0"]], 1); A[f"{b}_qmap"] = qmap_tail(raw, ctx_n)
    for a in ("ridge_ar", "snaive_d", "hold", "iaaft0"): A[a] = d[a] if a in d else d["iaaft0"]
    RC[nm] = {a: metrics(np.clip(np.nan_to_num(v, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3), fut_n, sr) for a, v in A.items()}
    np.savez_compressed(os.path.join(OUT, f"real_roll_chronos_{nm}.npz"), **{k: v for k, v in A.items() if k.startswith("chronos")}); print(f"{nm:8s} done {time.time() - t0:.0f}s", flush=True)
assert RC, "no saved Panda rollouts found: run cell 15 first"
def mc(n, a, h, key="mse_std"): return float(np.mean(RC[n][a][f"{key}{h}"]))
cellsC = [(n, h) for n in RC for h in HZS]
for n in RC:
    arms = [a for a in ("panda", "chronos", "ridge_ar", "snaive_d", "panda_blend_rs", "chronos_blend_r", "chronos_blend_s", "chronos_blend_rs", "chronos_h4iaaft", "chronos_qmap", "chronos_cor_tw01", "chronos_cor_ode05") if a in RC[n]]
    print(f"\n===== {n}: MSE (train-standardised), mean over windows =====\n" + pd.DataFrame({a: [mc(n, a, h) for h in HZS] for a in arms}, index=[f"h{h}" for h in HZS]).T.round(3).to_string())
    print(f"----- {n}: distribution at 720 (W1, ACFerr, DH) -----\n" + pd.DataFrame({a: [float(np.mean(RC[n][a][k])) for k in ("w1_720", "acf_720", "dh_720")] for a in arms}, index=["W1", "ACF", "DH"]).T.round(3).to_string())
free = ["hold", "snaive_d", "ridge_ar"]
a1 = [mc(n, "chronos", h) <= min(mc(n, x, h) for x in free) for n, h in cellsC]
print(f"\nA1: Chronos <= best free baseline (hold, snaive_d, ridge_ar) in {sum(a1)}/{len(a1)} cells | Chronos / Panda MSE median {np.median([mc(n, 'chronos', h) / mc(n, 'panda', h) for n, h in cellsC]):.3f}, Chronos better than Panda in {np.mean([mc(n, 'chronos', h) < mc(n, 'panda', h) for n, h in cellsC]):.0%} of cells")
r_p = np.array([mc(n, "panda_blend_rs", h) / mc(n, "panda", h) for n, h in cellsC]); r_c = np.array([mc(n, "chronos_blend_rs", h) / mc(n, "chronos", h) for n, h in cellsC])
fp, fc = float(np.mean(r_p < 0.95)), float(np.mean(r_c < 0.95))
print(f"A2: blend_rs / base < 0.95 in panda {fp:.0%} (median {np.median(r_p):.3f}) | chronos {fc:.0%} (median {np.median(r_c):.3f}) =>", "FORECASTER-AGNOSTIC" if (fp >= 0.7 and fc >= 0.7) else "NOT shown to be agnostic (holds for at most one base)")
rho = spearmanr(r_p, r_c); print(f"A3: Spearman across cells of the two blend ratios = {rho.correlation:.2f} (p={rho.pvalue:.3f}) =>", "similar per-cell pattern" if rho.correlation >= 0.5 else "pattern differs between bases")
for a in ("chronos_blend_r", "chronos_blend_s"): print(f"   {a} / chronos: median {np.median([mc(n, a, h) / mc(n, 'chronos', h) for n, h in cellsC]):.3f}, <0.95 in {np.mean([mc(n, a, h) / mc(n, 'chronos', h) < 0.95 for n, h in cellsC]):.0%} of cells")
for a in ("chronos_h4iaaft", "chronos_qmap"):
    mse_up = np.mean([mc(n, a, 720) / mc(n, "chronos", 720) > 1.05 for n in RC]); acf_dn = np.mean([np.mean(RC[n][a]["acf_720"]) < np.mean(RC[n]["chronos"]["acf_720"]) for n in RC]); dh_dn = np.mean([np.mean(RC[n][a]["dh_720"]) < np.mean(RC[n]["chronos"]["dh_720"]) for n in RC])
    print(f"A4 {a}: datasets with h720 MSE >1.05x base {mse_up:.0%} | ACF better {acf_dn:.0%} | DH better {dh_dn:.0%} =>", "trade-off reproduced" if (mse_up >= 0.75 and acf_dn >= 0.75 and dh_dn >= 0.75) else "trade-off NOT cleanly reproduced")
for a in ("chronos_cor_tw01", "chronos_cor_ode05"):
    if all(a in RC[n] for n in RC):
        rr = np.array([mc(n, a, h) / mc(n, "chronos", h) for n, h in cellsC]); print(f"A5 {a}: median ratio vs Chronos {np.median(rr):.3f} | <=1.05 in {np.mean(rr <= 1.05):.0%} | <0.95 in {np.mean(rr < 0.95):.0%} =>", "does no harm" if np.mean(rr <= 1.05) >= 0.7 else "FAILS do-no-harm", "| GAIN" if np.mean(rr < 0.95) >= 0.7 else "")
print("\nratios blend_rs/base by cell  panda:", {f"{n}_h{h}": round(x, 2) for (n, h), x in zip(cellsC, r_p)}, "\n                              chronos:", {f"{n}_h{h}": round(x, 2) for (n, h), x in zip(cellsC, r_c)})
pd.DataFrame([dict(dataset=n, arm=a, **{k: float(np.mean(v)) for k, v in RC[n][a].items()}) for n in RC for a in RC[n]]).to_csv(os.path.join(OUT, "real_harness_chronos_summary.csv"), index=False); print("saved real_harness_chronos_summary.csv")
