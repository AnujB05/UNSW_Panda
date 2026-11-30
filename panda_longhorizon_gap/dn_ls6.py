# LS6: cheap structured operators vs the linear blend. Pre-registered 2026-11-28 (LS6). No training. Reuses dn_ls5 loaders (same BASE, PROJ, context, truth).
import os, sys, time, itertools
import numpy as np, pandas as pd
import dn_ls5 as L5
import ls6_ops as O
KK, OUT = L5.KK, L5.OUT; GRID = [0.25, 0.5, 0.75, 1.0]; WG = [0.0, 0.5, 1.0]
def log(*a): print(*a, flush=True)
def full(e, tail): return np.concatenate([e["Pb"][:, :384], tail], 1)
def main():
    t0 = time.time(); E = L5.load_entries(None); PR = {e["dn"]: L5.get_proj(e) for e in E}; log(f"  [ls6] {len(E)} sets, loaded {time.time() - t0:.0f}s")
    fr = os.path.join(OUT, "ls6_rows.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {r["arm"] for r in rows}
    for e in E:
        B = e["Pb"][:, 384:].astype(np.float64); P = PR[e["dn"]].astype(np.float64); X = e["x"]; add = lambda arm, tail: L5.add_rows(rows, e["dn"], e["ty"], arm, full(e, tail.astype(np.float32)), e["y"], e["grp"])
        if "BAND_0.0_0.0_0.0" not in done:
            for w in itertools.product(WG, WG, WG): add("BAND_%s_%s_%s" % tuple(map(str, w)), O.band_op(B, P, w))
            for a in GRID: add(f"HRAMP_{a}", O.hramp_op(B, P, a))
            for a in [0.0] + GRID: add(f"QM_{a}", O.qm_op(B, X, a))
        fq = os.path.join(OUT, f"ls6_resid_{e['dn']}.npz")
        if os.path.exists(fq): Z = np.load(fq)["z"]
        else: Z = O.resid_proj(B, X, KK.project2); np.savez(fq, z=Z)
        for a in [0.0] + GRID: add(f"RESID_{a}", (1 - a) * B + a * Z)
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [ls6] {e['dn']} done {time.time() - t0:.0f}s")
    log(f"ls6 DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
