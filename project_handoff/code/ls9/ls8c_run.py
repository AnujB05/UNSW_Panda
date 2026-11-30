# LS8c runner (pre-reg claude/LS8c-preregistration-2026-11-28). Cloud, deterministic.
import os, sys, time, json, numpy as np, pandas as pd
import ls8b_lib as L, ls8c_ops as O
D = "/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"; OUT = "/home/claude/ls8c/out/"; SMALL = int(os.environ.get("LS8C_N", "0"))
EVAL = {"T1": "C", "ETTh1": "E", "ETTh2": "E", "ETTm1": "E", "ETTm2": "E", "weather": "W"}; A8 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]; LG = [0.03, 0.06, 0.1, 0.2, 0.3, 1.0, 3.0, 10.0]; NSTOP = 600
FAM = {"PROXR": ("R", 0.0), "PROXP": ("P", 0.0), "PROXRI": ("R", 1.0)}
def log(*a): print(*a, flush=True)
full = lambda Pb, tail: np.concatenate([Pb[:, :384], np.asarray(tail, np.float32)], 1)
def sets_for(t):
    S = []; z = np.load(D + f"ls/pool_{t}_stop.npz"); ix = np.unique(np.linspace(0, len(z["x"]) - 1, NSTOP).astype(int))
    S.append(dict(dn="stop_" + t, x=z["x"][ix].astype(np.float64), y=z["y"][ix].astype(np.float64), Pb=z["Pb"][ix].astype(np.float64), grp=np.arange(len(ix))))
    for dn, ty in EVAL.items():
        if ty != t: continue
        e = np.load(D + f"l1/eval_{dn}.npz", allow_pickle=True); S.append(dict(dn=dn, x=e["x"].astype(np.float64), y=e["y"].astype(np.float64), Pb=e["Pb"].astype(np.float64), grp=e["grp"]))
    if SMALL: S = [dict(s, **{k: s[k][:SMALL] for k in ("x", "y", "Pb", "grp")}) for s in S]
    return S
def main():
    rows = []; diag = []; t0 = time.time()
    for t in "CEW":
        S = sets_for(t); X = np.concatenate([s["x"] for s in S]); Pb = np.concatenate([s["Pb"] for s in S]); R = Pb[:, 384:]; cut = np.cumsum([0] + [len(s["x"]) for s in S])
        Cc = L.comps_from_ctx(X); P = L.arm_projection(R, Cc, Cc, "000a")
        def emit(arm, tail):
            for s, a, b in zip(S, cut[:-1], cut[1:]): L.add_rows(rows, s["dn"], t, arm, full(s["Pb"], tail[a:b]), s["y"], s["grp"])
        emit("BASE", R)
        for a in A8: emit(f"BLEND8_{a}", (1 - a) * R + a * P)
        # V-SANITY
        z0 = O.prox(Pb, X, l=0.0, steps=5); sane = float(np.abs(z0 - R).max()); log(f"[{t}] V-SANITY max|PROX(l=0)-R| = {sane:.2e}"); diag.append(dict(type=t, kind="sanity", val=sane))
        # V-CONV on first 200 stop windows
        k = min(200, len(S[0]["x"])); Xk, Pk = S[0]["x"][:k], S[0]["Pb"][:k]; Yk = S[0]["y"][:k]; gk = np.arange(k); cr = []
        for nm, kw in (("s1000", dict(steps=int(os.environ.get("LS8C_STEPS", "1000")), lr=0.05)), ("s3000", dict(steps=3 * int(os.environ.get("LS8C_STEPS", "1000")), lr=0.05)), ("lr02", dict(steps=int(os.environ.get("LS8C_STEPS", "1000")), lr=0.02))):
            o, d = O.prox(Pk, Xk, l=1.0, diag=True, **kw); L.add_rows(cr, "conv", t, nm, full(Pk, o), Yk, gk); diag.append(dict(type=t, kind="conv_" + nm, **d)); log(f"[{t}] conv {nm} {d} {time.time() - t0:.0f}s")
        pd.DataFrame(cr).to_csv(OUT + f"ls8c_conv_{t}.csv", index=False)
        for fam, (init, mu) in FAM.items():
            for l in LG:
                o, d = O.prox(Pb, X, init_tail=(P if init == "P" else None), l=l, mu=mu, diag=True); emit(f"{fam}_{l}", o); diag.append(dict(type=t, kind=f"{fam}_{l}", **d))
                log(f"[{t}] {fam} l={l} lm {d['lm']:.3f} lp {d['lp']:.3f} li {d['li']:.3f} {time.time() - t0:.0f}s")
            pd.DataFrame(rows).to_csv(OUT + "ls8c_rows.csv", index=False); pd.DataFrame(diag).to_csv(OUT + "ls8c_diag.csv", index=False)
    log("DONE")
if __name__ == "__main__": main()
