# C1 (what carries P1 gain) + P2 (projection start point). Pre-registered 2026-11-27 BEFORE any number: project doc "P1-controls-C1-and-start-point-P2-preregistration". No training.
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd
import dn_chaos as DC, dn_chaos6 as D6, lane_chaos as L, suite as S, gap_check as G
log = DC.log; TT = 768; OUTD = os.path.join("results_confirm13", "g1p1"); os.makedirs(OUTD, exist_ok=True); NIT = 40; SG = [128, 256, 384, 512]; BINS = [(384, 512), (512, 640), (640, 768)]
def main():
    EV = L.eval_sets()["T1"]; x, y, grp = EV["x"], EV["y"], EV["grp"]; armB, rB, bstep = DC.load_B(); t0 = time.time(); Pb = G.chain(bstep, x); Pp = G.chain_panda(x, "T1"); log(f"  [chains] {time.time() - t0:.0f}s")
    rng = np.random.default_rng(11); rows = []; extra = []
    def proj_tail(init_full, s, random_phase, shift=False):
        out = []
        for i in range(len(x)): out.append(D6.project(init_full[i, s:], x[i], NIT, rng, random_phase))
        return np.stack(out)
    def add(name, P):
        M = G.metrics(P, y); DC.rows_from(rows, name, -1, [M], EV)
        for g in sorted(set(grp)):
            m = grp == g; r = dict(arm=name, series=g)
            for (a, b) in BINS: r[f"mae_{a}"] = float(np.abs(P[m, a:b] - y[m, a:b]).mean())
            for (a, b) in BINS:
                cc = [np.corrcoef(P[i, a:b], y[i, a:b])[0, 1] if P[i, a:b].std() > 1e-8 else 0.0 for i in np.where(m)[0]]; r[f"corr_{a}"] = float(np.nanmean(cc))
            extra.append(r)
        log(f"  [arm] {name} {time.time() - t0:.0f}s")
    add("B", Pb)
    # shuffled B tails: cyclic shift of windows within series
    sh = Pb.copy()
    for g in sorted(set(grp)): idx = np.where(grp == g)[0]; sh[idx] = Pb[np.roll(idx, 1)]
    for name, init, rp in (("C1_B", Pb, False), ("C1_Panda", Pp, False), ("C1_shuffle", sh, False), ("C1_rand", Pb, True)): add(name, np.concatenate([Pb[:, :384], proj_tail(init, 384, rp)], 1))
    for s in SG:
        add(f"P2_B_{s}", np.concatenate([Pb[:, :s], proj_tail(Pb, s, False)], 1)); add(f"P2_rand_{s}", np.concatenate([Pb[:, :s], proj_tail(Pb, s, True)], 1))
    pd.DataFrame(rows).to_csv(os.path.join(OUTD, "c1p2_rows.csv"), index=False); pd.DataFrame(extra).to_csv(os.path.join(OUTD, "c1p2_bins.csv"), index=False); log("c1p2 DONE")
if __name__ == "__main__": main()
