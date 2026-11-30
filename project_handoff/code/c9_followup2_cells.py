# ======================= CELL F1 (instant): selection line + which metrics can even tell a nonlinear generator from IAAFT/AR =======================
import numpy as np, pandas as pd, readout9 as r9
print("sigma0 selection (validation score3; lower is better):")
print("  v1 grid", {k: round(v, 2) for k, v in sel["t1"].items()}, "-> picked", sel["s_v1"])
print("  v2 grid", {k: round(v, 2) for k, v in sel["t2"].items()}, "-> picked", sel["s_v2"], "(top of grid = 12.0: if picked, Panda is effectively erased)")
print("  knn key_len grid", {k: round(v, 2) for k, v in sel["tk"].items()}, "-> picked", sel["key"], "| panda val score3", round(sel["panda"], 2))
res = r9.load_results(OUT); ch = [r for r in res if r["reg"]["stratum"] == "chaotic" and r["reg"]["level"] == 3]
LIN = ("kl_rg", "sig_mmd", "irrev", "sf_half", "psd_hel2", "acf_dist", "w1")
def sep(k, x, f): return (x - f) / (abs(f) + 0.02) if k in LIN else abs(x - 1) / (abs(f - 1) + 0.1)
rows = []
for k in ("kl_rg", "sig_mmd", "irrev", "sf_half", "psd_hel2", "acf_dist", "w1", "dc_ratio"):
    ok = [r for r in ch if r.get("valid") and k in r["valid"] and min(sep(k, r["valid"][k][1], r["valid"][k][0]), sep(k, r["valid"][k][2], r["valid"][k][0])) >= 3]
    key = "dc_abs" if k == "dc_ratio" else k
    med = {a: float(np.median([np.median(r["per"][a][key]) for r in ok])) if ok else np.nan for a in ("v2", "iaaft_ctx", "ar", "knn_cw", "parrot") if ok and a in ok[0]["per"]}
    rows.append(dict(metric=k, n_valid=len(ok), of=len(ch), **{a: round(v, 3) for a, v in med.items()}))
print("\nMetrics that separate IAAFT-of-real AND AR-of-real from the real series by >=3x floor (the only ones where beating IAAFT means anything).")
print("Medians over those systems; lower is better (dc: |log ratio|).")
print(pd.DataFrame(rows).to_string(index=False))

# ======================= CELL F2 (about 20-30 min): stitching, low-band spectrum, SHORT-HORIZON skill, and a cheap annealed-sigma0 arm =======================
import diag9, confirm7 as c7
from scipy.fft import dct
N_DIAG = 8
def boundary_jump(x, fut, L=128):
    """mean |x[kL]-x[kL-1]| over chunk boundaries / mean |one-step difference| inside chunks, normalised by the same ratio for the REAL series (1 = no extra discontinuity)."""
    def ratio(s):
        B, T, D = s.shape; b = np.arange(L, T, L); jump = np.abs(s[:, b] - s[:, b - 1]).mean(); inner = np.abs(np.diff(s, axis=1)).mean(); return jump / (inner + 1e-12)
    return ratio(x) / (ratio(fut) + 1e-12)
def vpt(roll, fut, thr=0.4, lam=None, dt=None):
    """valid prediction time: first step where the channel-averaged normalised error exceeds thr (error scaled by the real series std); in steps and, if lam,dt given, in Lyapunov times."""
    sd = fut.std(1, keepdims=True) + 1e-9; e = np.sqrt((((roll - fut) / sd) ** 2).mean(-1)); T = e.shape[1]
    first = np.array([np.argmax(r > thr) if (r > thr).any() else T for r in e], float); return first, (first * dt * lam if (lam and dt) else None)
def anneal_hook(cor, s_lo, s_hi, ramp):
    def f(fl, hist, k):
        s = s_lo + (s_hi - s_lo) * min(1.0, k / ramp)
        return c9.cw_correct(cor, s, True)(fl, hist, k)
    return f
picks = [r for r in reg if r["split"] == "test" and r["stratum"] == "chaotic" and r["level"] == 3 and r["D"] == 3][:N_DIAG]
out = []
for r in picks:
    te, ju = c9.load_arrays(r); ctx, fut = cl.make_test_set(te, c9.K, c9.L)
    arms = c9.arms_for(predictors["panda"], cor, sel, bank, knn_cw, knn_md, ctx)
    arms["v2_anneal"] = cl.closed_loop(predictors["panda"], ctx, c9.K, c9.L, h_len=c9.H, correct=anneal_hook(cor, 0.5, sel["s_v2"], 6))   # exploratory: small sigma0 early (keep Panda), rising to the validation-picked sigma0
    for a in ("panda", "v1", "v2", "v2_anneal", "flat_v2", "parrot", "ar", "iaaft_ctx", "knn_cw"):
        x = arms[a][:, :fut.shape[1]]; f = fut[:, :x.shape[1]]
        first, lt = vpt(x, f, lam=r["lam"], dt=r["dt"])
        e1 = np.sqrt((((x[:, :c9.L] - f[:, :c9.L]) / (f.std(1, keepdims=True) + 1e-9)) ** 2).mean())            # first-chunk NRMSE
        bj = boundary_jump(x, f); band, _ = diag9.d2_band_energy(x, f)
        out.append(dict(system=r["name"], arm=a, vpt_steps=float(np.median(first)), vpt_lyap=float(np.median(lt)) if lt is not None else np.nan, nrmse_chunk1=float(e1), boundary_jump=float(bj),
                        band0=band[0], band1=band[1], band2=band[2], band3=band[3]))
d = pd.DataFrame(out); d.to_csv(f"{OUT}/c9_followup2.csv", index=False)
print("medians over systems.  vpt_lyap: Lyapunov times until error > 0.4 std (higher better); nrmse_chunk1: first 128 steps (lower better);")
print("boundary_jump: chunk-boundary discontinuity vs real (1 = none, >1 = stitching artefact); band0..3: DCT band energy arm/truth (1 = right).")
print(d.groupby("arm")[["vpt_lyap", "vpt_steps", "nrmse_chunk1", "boundary_jump", "band0", "band1", "band2", "band3"]].median().round(3).to_string())
