# LS6b (amendment A2/A3): (A2) finer blend grid as the fair comparison curve; (A3) trend-window sensitivity of RESID. No training.
import os, time
import numpy as np, pandas as pd
import dn_ls5 as L5
import ls6_ops as O
KK, OUT = L5.KK, L5.OUT; FINE = [0.05, 0.1, 0.15, 0.2, 0.3, 0.4]; WINS = [48, 192]; RA = [0.25, 0.5, 0.75, 1.0]
def log(*a): print(*a, flush=True)
def main():
    t0 = time.time(); E = L5.load_entries(None); PR = {e["dn"]: L5.get_proj(e) for e in E}; log(f"  [ls6b] {len(E)} sets loaded {time.time() - t0:.0f}s")
    fr = os.path.join(OUT, "ls6b_rows.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {(r["dataset"], r["arm"]) for r in rows}
    for e in E:
        B = e["Pb"][:, 384:].astype(np.float64); P = PR[e["dn"]].astype(np.float64); X = e["x"]
        add = lambda arm, tail: L5.add_rows(rows, e["dn"], e["ty"], arm, np.concatenate([e["Pb"][:, :384], tail.astype(np.float32)], 1), e["y"], e["grp"])
        if (e["dn"], "FINE_0.05") not in done:
            for a in FINE: add(f"FINE_{a}", (1 - a) * B + a * P)
        for w in WINS:
            if (e["dn"], f"RESIDW{w}_1.0") in done: continue
            fq = os.path.join(OUT, f"ls6b_resid{w}_{e['dn']}.npz"); Z = np.load(fq)["z"] if os.path.exists(fq) else O.resid_proj(B, X, KK.project2, w)
            if not os.path.exists(fq): np.savez(fq, z=Z)
            for a in RA: add(f"RESIDW{w}_{a}", (1 - a) * B + a * Z)
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [ls6b] {e['dn']} done {time.time() - t0:.0f}s")
    log(f"ls6b DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
