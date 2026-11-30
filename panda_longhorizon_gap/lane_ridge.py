# RIDGE-ONLY CONTROL (written 2026-11-26 before any number): y = last + g(x), the closed-form ridge forecaster used as the anchor in RO/NP, with NO network.
# Question: does the 248k-param net add anything beyond its own ridge anchor?  Same eval windows, same chaining, same train windows (build_ro, first-chunk target) as RO/NP.
# Arms: RG_S_E, RG_S_W (specialist ridge), RG_P (pooled ridge).  Deterministic (no seed); stored with seed 0.  No Panda calls.
import os, sys
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_ridge"))
import numpy as np, pandas as pd
import lane as L
S, G = L.S, L.G
def main():
    EV = L.eval_sets(); fres = os.path.join(L.OUTD, "lane_rows.csv"); rows = []
    RO = {t: L.build_ro(t) for t in L.TYPES}
    for name in ["S:E", "S:W", "P"]:
        tt = [name.split(":")[1]] if name.startswith("S:") else L.TYPES
        x = np.concatenate([RO[t]["train"]["x"] for t in tt]); y = np.concatenate([RO[t]["train"]["y"] for t in tt]); g = S.fit_G(x, y[:, :L.H])
        tag = "RG_" + name.replace(":", "_")
        step = lambda h, g=g: (h[:, -1:] + g(S.feats(h))).astype(np.float32)
        for dn, d in EV.items():
            P = G.chain(step, d["x"]); L.add_rows(rows, dn, tag, 0, P, d); pd.DataFrame(rows).to_csv(fres, index=False); L.log(f"  [ridge] {tag} on {dn}")
    L.log("ridge DONE")
if __name__ == "__main__": main()
