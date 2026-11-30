# FOLLOW-UP A (instant): copy ratio per arm from saved results.  Parrot copies context if copy is high.
import numpy as np, pandas as pd, readout9 as r9
res = r9.load_results(OUT)
rows_ = []
for r in res:
    if r["reg"]["stratum"] != "chaotic": continue
    rows_.append({a: float(np.nanmedian(p["copy"])) for a, p in r["per"].items() if "copy" in p})
print("median copy ratio per arm over held-out chaotic systems (about 0 = copies context, ~1 = does not):")
print(pd.DataFrame(rows_).median().round(2).to_string())

# FOLLOW-UP B (about 30 min): does low-passing v2's output (keep first 64 DCT coefs per 128-chunk) close the gap?
from scipy.fft import dct, idct
import confirm7 as c7
def lowpass(x, cut=64, L=128):
    B, T, D = x.shape; c = x[:, : (T // L) * L].reshape(B, -1, L, D)
    co = dct(c, axis=2, norm="ortho"); co[:, :, cut:] = 0
    return idct(co, axis=2, norm="ortho").reshape(B, -1, D).astype(np.float32)
picks = [r for r in reg if r["split"] == "test" and r["stratum"] == "chaotic" and r["level"] == 3 and r["D"] == 3][:8]
out_lp = []
for r in picks:
    te, ju = c9.load_arrays(r); ctx, fut = cl.make_test_set(te, c9.K, c9.L); os_ = c7.OneStep(ju)
    arms = c9.arms_for(predictors["panda"], cor, sel, bank, knn_cw, knn_md, ctx)
    cand = {"v2": arms["v2"], "v2_lp64": lowpass(arms["v2"]), "parrot": arms["parrot"], "iaaft_ctx": arms["iaaft_ctx"], "knn_cw": arms["knn_cw"]}
    for a, x in cand.items():
        m = c7.all_metrics(x[:, :fut.shape[1]], fut, ctx, os_, r["dt"], r["lam"])
        out_lp.append(dict(system=r["name"], arm=a, **{k: float(np.median(m[k])) for k in ("kl_rg", "psd_hel2", "w1", "dc_abs", "copy")}))
d = pd.DataFrame(out_lp); print(d.groupby("arm")[["kl_rg", "psd_hel2", "w1", "dc_abs", "copy"]].median().round(3).to_string())
d.to_csv(f"{OUT}/c9_followup_lowpass.csv", index=False)
