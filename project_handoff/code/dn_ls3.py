# LS3: (c) learned D on top of projection (D1p, D5p, D6p) and (b-lite) D6 continued (D6x). Pre-registered 2026-11-27 (LS3). Reuses dn_ls2 machinery.
import os, sys, time, glob
import numpy as np, pandas as pd, torch
import dn_ls2 as M
OUT, CK, TYPES = M.OUT, M.CK, M.TYPES
ARMS = os.environ.get("LS3_ARMS", "D1p,D5p,D6p,D6x").split(",")
BASE = {"D1p": "D1", "D5p": "D5", "D6p": "D6", "D6x": "D6"}
def log(*a): print(*a, flush=True)
def proj_tails(Pb, x, KK, label=""):
    t0 = time.time(); out = Pb.copy()
    for i in range(len(x)):
        out[i, 384:] = KK.project2(Pb[i, 384:], x[i], None, 40)
        if i == 199: log(f"  [proj] {label} 200 windows {time.time() - t0:.1f}s")
    return out
def main():
    t0 = time.time()
    if M.SYN:
        import types; G = types.SimpleNamespace(); KK = types.SimpleNamespace(project2=lambda init, ctx, d, n: init * 0.9)
        def _m(P, Y):
            e = np.abs(P - Y); R = {f"mae{h}": e[:, :h].mean(1) for h in (96, 192, 336, 720)}; R["spread"] = P[:, 336:].std(1) / (Y[:, 336:].std(1) + 1e-6); R["psd"] = np.zeros(len(P)); R["marg"] = e.mean(1); R["vpt"] = np.zeros(len(P)); return R
        G.metrics = _m
    else: import gap_check as G, dn_l1_common as KK
    P = M.load_pool(); Pp = {}
    for (t, sp), d in P.items():
        f = os.path.join(OUT, f"pool_{t}_{sp}_proj.npz")
        if os.path.exists(f) and not M.SYN: Pp[(t, sp)] = dict(d, Pb=np.load(f)["Pb"])
        else:
            pb = proj_tails(d["Pb"], d["x"], KK, f"{t} {sp}"); Pp[(t, sp)] = dict(d, Pb=pb)
            if not M.SYN: np.savez(f, Pb=pb)
    mk = lambda PP: ({t: M.prep(PP[(t, "train")]) for t in TYPES}, {t: M.prep(PP[(t, "stop")]) for t in TYPES})
    tr_o, st_o = mk(P); tr_p, st_p = mk(Pp)
    ev_o = {}
    for f in sorted(glob.glob(os.path.join("results_confirm13", "l1", "eval_*.npz"))):
        z = np.load(f, allow_pickle=True); ev_o[os.path.basename(f)[5:-4]] = dict(x=z["x"], y=z["y"], grp=z["grp"], Pb=z["Pb"], ty=str(z["ty"]))
    if M.SYN: ev_o = {"syn": dict(x=P[("C", "stop")]["x"][:60], y=P[("C", "stop")]["y"][:60], grp=np.repeat(np.arange(6), 10), Pb=P[("C", "stop")]["Pb"][:60], ty="C")}
    ev_p = {dn: dict(d, Pb=proj_tails(d["Pb"], d["x"], KK, "eval " + dn)) for dn, d in ev_o.items()}
    f2 = os.path.join(OUT, "ls2_rows.csv" if not (M.SYN or M.DRY) else "ls2_rows_syn.csv"); fr = os.path.join(OUT, "ls3_rows.csv" if not (M.SYN or M.DRY) else "ls3_rows_syn.csv")
    rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else (pd.read_csv(f2).to_dict("records") if os.path.exists(f2) else []); done = {r["arm"] for r in rows}
    L_o = M.Losses(tr_o); L_p = None
    for arm in ARMS:
        if arm in done: continue
        base = BASE[arm]
        if arm == "D6x":
            net = M.train_arm(base, tr_o, st_o, L_o, name=arm, init=os.path.join(CK, "D6_M_s0.pt"), lrp=2.5e-4, warm=200); M.evaluate(base, net, L_o, rows, ev_o, G, tag=arm)
        else:
            if L_p is None: L_p = M.Losses(tr_p)
            net = M.train_arm(base, tr_p, st_p, L_p, name=arm); M.evaluate(base, net, L_p, rows, ev_p, G, tag=arm)
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [eval] {arm} {time.time() - t0:.0f}s")
    log(f"ls3 DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
