# L1 stage A: chaotic training/stop windows (512+768), features/targets; eval T1 + B chain. Pre-registered 2026-11-27 (Learned-target-statistics-L1-preregistration).
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np
import lane_chaos as L, suite as S, gap_check as G, dn_l1_common as K
OUT = os.path.join("results_confirm13", "l1"); os.makedirs(OUT, exist_ok=True)
def log(*a): print(*a, flush=True)
def main():
    t0 = time.time(); L.KRO = 6; RO = L.build_ro("C")
    for sp in ("train", "stop"):
        x, y = RO[sp]["x"], RO[sp]["y"]; log(f"  [win] C {sp}: x {x.shape} y {y.shape}"); assert y.shape[1] == 768
        np.savez(os.path.join(OUT, f"win_C_{sp}.npz"), F=K.feats(x), D=K.targets(x, y[:, 384:768]))
    EV = L.eval_sets()["T1"]; arm, r, _ = L.get_arm("S:C", 0, True, {}, False, True, "F"); step = L.arm_step(arm, r, True, 0, "F"); Pb = G.chain(step, EV["x"])
    np.savez(os.path.join(OUT, "eval_T1.npz"), x=EV["x"], y=EV["y"], grp=EV["grp"], Pb=Pb, ty="C"); log(f"l1a DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
