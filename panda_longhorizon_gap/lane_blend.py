# HORIZON-WISE BLEND CONTROL (written 2026-11-26 before any number): y = last + (1-w_h)*g(x) + w_h*(F-last), g = closed-form ridge (same as RG/RO anchor), F = Panda chunk forecast.
# Question: does Panda's forecast hold information the ridge lacks?  w_h in [0,1] per horizon step h=1..128, fitted by per-step least squares on the cached Panda-chain triples (rp_*.npz: 4000 windows x 3 chunks, own type),
#   smoothed with a 9-step moving average.  Variant BLa: fit on chunks 1-3 pooled (Panda-drift contexts).  Variant BLb: fit on chunk 1 only (clean contexts).
# Rolled out like every other arm: each chunk's blend is fed back as context and Panda is re-called on the blended history.  No net.  Specialists per type (S:E, S:W).  Same eval windows.
# Reading rule: Panda adds information if BL <= 0.97 x RG at h336 AND h720 (own type, series-bootstrap CI upper bound < 1).  Else Panda adds nothing detectable beyond ridge.
import os
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_blend"))
import numpy as np, pandas as pd
import lane as L
S, G, H = L.S, L.G, L.H
def fit_w(g, X, F, Y, sel):
    gg = g(S.feats(X)).astype(np.float64); last = X[:, -1:]; d = (F - last) - gg; r = (Y - last) - gg
    d, r = d[sel], r[sel]; w = (d * r).sum(0) / ((d * d).sum(0) + 1e-9); w = np.clip(w, 0, 1); k = 9
    wp = np.pad(w, (k // 2, k // 2), mode="edge"); return np.convolve(wp, np.ones(k) / k, mode="valid")
def main():
    EV = L.eval_sets(); fres = os.path.join(L.OUTD, "lane_rows.csv"); rows = []
    RO = {t: L.build_ro(t) for t in L.TYPES}; RP = {t: L.build_rp(t, RO) for t in L.TYPES}
    for t in L.TYPES:
        x = RO[t]["train"]["x"]; y = RO[t]["train"]["y"]; g = S.fit_G(x, y[:, :H]); D = RP[t]["train"]; n = len(D["x"]) // 3
        for tag, sel in (("BLa", np.ones(len(D["x"]), bool)), ("BLb", np.arange(len(D["x"])) < n)):
            w = fit_w(g, D["x"], D["F"], D["y"], sel); L.log(f"  [w] {tag}_S_{t}: mean {w.mean():.3f}, by 16-step block {[round(float(w[i:i+16].mean()), 2) for i in range(0, H, 16)]}")
            np.save(os.path.join(L.OUTD, f"w_{tag}_{t}.npy"), w)
            def step(h, g=g, w=w):
                last = h[:, -1:]; F = S.panda_batch(h); gg = g(S.feats(h)).astype(np.float32)
                return (last + (1 - w) * gg + w * (F - last)).astype(np.float32)
            for dn, d in EV.items():
                if d["type"] != t: continue
                P = G.chain(step, d["x"]); L.add_rows(rows, dn, f"{tag}_S_{t}", 0, P, d); pd.DataFrame(rows).to_csv(fres, index=False); L.log(f"  [blend] {tag}_S_{t} on {dn}")
    L.log("blend DONE")
if __name__ == "__main__": main()
