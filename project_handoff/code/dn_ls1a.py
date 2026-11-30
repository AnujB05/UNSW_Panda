# LS2 pool builder, chaotic type C: training (8000) and stop (2000) windows with B's own 768-step chain. Pre-registered 2026-11-27 (LS2, amendment A1).
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np
import lane_chaos as L, suite as S, gap_check as G
OUT = os.path.join("results_confirm13", "ls"); os.makedirs(OUT, exist_ok=True)
NTR = int(os.environ.get("LS_NTR", "8000")); BLK = 500
def log(*a): print(*a, flush=True)
def main(t="C"):
    t0 = time.time(); L.KRO = 6; RO = L.build_ro(t); arm, r, _ = L.get_arm("S:" + t, 0, True, {}, False, True, "F"); step = L.arm_step(arm, r, True, L.TID[t], "F")
    for sp in ("stop", "train"):
        f = os.path.join(OUT, f"pool_{t}_{sp}.npz")
        if os.path.exists(f): log(f"  [pool] {t} {sp} exists"); continue
        x, y = RO[sp]["x"], RO[sp]["y"]; assert y.shape[1] == 768
        if sp == "train" and len(x) > NTR: idx = np.sort(np.random.default_rng(77).choice(len(x), NTR, replace=False)); x, y = x[idx], y[idx]
        P = np.zeros((len(x), 768), np.float32)
        for a in range(0, len(x), BLK):
            P[a:a + BLK] = G.chain(step, x[a:a + BLK]); log(f"  [pool] {t} {sp} {min(a + BLK, len(x))}/{len(x)} {time.time() - t0:.0f}s")
        np.savez(f, x=x.astype(np.float32), y=y.astype(np.float32), Pb=P)
    log(f"ls1 {t} DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
