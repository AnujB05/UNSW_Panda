# LS4b: leave-type-out D6p (train on two types' projected pools, evaluate on the third). Pre-registered 2026-11-28 (LS4).
import os, sys, time, glob
import numpy as np, pandas as pd, torch
import dn_ls2 as M
OUT = M.OUT; FOLDS = {"outC": ["E", "W"], "outE": ["C", "W"], "outW": ["C", "E"]}
def log(*a): print(*a, flush=True)
def main():
    t0 = time.time()
    if M.SYN:
        import types; G = types.SimpleNamespace()
        def _m(P, Y):
            e = np.abs(P - Y); R = {f"mae{h}": e[:, :h].mean(1) for h in (96, 192, 336, 720)}; R["spread"] = P[:, 336:].std(1) / (Y[:, 336:].std(1) + 1e-6); R["psd"] = np.zeros(len(P)); R["marg"] = e.mean(1); R["vpt"] = np.zeros(len(P)); return R
        G.metrics = _m
    else: import gap_check as G, dn_l1_common as KK
    P = M.load_pool(); Pp = {}
    for (t, sp), d in P.items():
        f = os.path.join(OUT, f"pool_{t}_{sp}_proj.npz")
        if M.SYN: Pp[(t, sp)] = dict(d, Pb=d["Pb"] * 0.9)
        else: Pp[(t, sp)] = dict(d, Pb=np.load(f)["Pb"])
    ev = {}
    for f in sorted(glob.glob(os.path.join("results_confirm13", "l1", "eval_*.npz"))):
        z = np.load(f, allow_pickle=True); d = dict(x=z["x"], y=z["y"], grp=z["grp"], Pb=z["Pb"], ty=str(z["ty"]))
        ev[os.path.basename(f)[5:-4]] = dict(d, Pb=np.concatenate([d["Pb"][:, :384], np.stack([KK.project2(d["Pb"][i, 384:], d["x"][i], None, 40) for i in range(len(d["x"]))])], 1)) if not M.SYN else d
    if M.SYN: ev = {"syn": dict(x=P[("C", "stop")]["x"][:60], y=P[("C", "stop")]["y"][:60], grp=np.repeat(np.arange(6), 10), Pb=P[("C", "stop")]["Pb"][:60], ty="C")}
    f3 = os.path.join(OUT, "ls3_rows.csv" if not (M.SYN or M.DRY) else "ls3_rows_syn.csv"); fr = os.path.join(OUT, "ls4b_rows.csv" if not (M.SYN or M.DRY) else "ls4b_rows_syn.csv")
    rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else (pd.read_csv(f3).to_dict("records") if os.path.exists(f3) else []); done = {r["arm"] for r in rows}
    for name, tt in FOLDS.items():
        arm = "D6p_" + name
        if arm in done: continue
        held = name[3:]; M.TYPES = tt
        tr = {t: M.prep(Pp[(t, "train")]) for t in tt}; st = {t: M.prep(Pp[(t, "stop")]) for t in tt}; L = M.Losses(tr)
        net = M.train_arm("D6", tr, st, L, name=arm); evh = {dn: d for dn, d in ev.items() if d["ty"] == held}
        M.evaluate("D6", net, L, rows, evh, G, tag=arm); pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [eval] {arm} {time.time() - t0:.0f}s")
    log(f"ls4b DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
