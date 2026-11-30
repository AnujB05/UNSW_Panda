# L1 stage B: ETT (E) and weather (W) training/stop windows (512+768), features/targets; eval sets + B chains. Pre-registered 2026-11-27.
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane"))
import numpy as np
import lane as L, suite as S, gap_check as G, dn_l1_common as K
OUT = os.path.join("results_confirm13", "l1"); os.makedirs(OUT, exist_ok=True)
def log(*a): print(*a, flush=True)
def main():
    t0 = time.time(); L.KRO = 6
    for t in ("E", "W"):
        RO = L.build_ro(t)
        for sp in ("train", "stop"):
            x, y = RO[sp]["x"], RO[sp]["y"]; log(f"  [win] {t} {sp}: x {x.shape} y {y.shape}"); assert y.shape[1] == 768
            np.savez(os.path.join(OUT, f"win_{t}_{sp}.npz"), F=K.feats(x), D=K.targets(x, y[:, 384:768]))
        del RO
    EV = L.eval_sets(); AR = {t: L.get_arm("S:" + t, 0, True, {}, False, True, "F") for t in ("E", "W")}
    for dn, d in EV.items():
        t = d["type"]; arm, r, _ = AR[t]; step = L.arm_step(arm, r, True, L.TID[t], "F"); Pb = G.chain(step, d["x"])
        np.savez(os.path.join(OUT, f"eval_{dn}.npz"), x=d["x"], y=d["y"], grp=d["grp"], Pb=Pb, ty=t); log(f"  [eval] {dn} {time.time() - t0:.0f}s")
    log(f"l1b DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
