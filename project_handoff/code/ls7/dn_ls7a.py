# LS7a: best bridge per type (C, E, W) - selection on stop pools, test on eval sets. No training. Pre-registered 2026-11-28 (LS7a).
import os, time, itertools, hashlib
import numpy as np, pandas as pd
import dn_ls5 as L5
import ls6_ops as O
OUT, KK = L5.OUT, L5.KK; CWE = ("C", "E", "W"); WINS = [48, 96, 192]
BL = [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]; GR = [0.25, 0.5, 0.75, 1.0]; WG = [0.0, 0.5, 1.0]
NMAX = int(os.environ.get("LS7_N", "0"))
def log(*a): print(*a, flush=True)
def entries():
    E = []
    for t in CWE:
        z = np.load(os.path.join(OUT, f"pool_{t}_stop.npz")); zp = np.load(os.path.join(OUT, f"pool_{t}_stop_proj.npz"))["Pb"]; n = NMAX or len(z["x"])
        E.append(dict(dn=f"stop_{t}", ty=t, x=z["x"][:n], y=z["y"][:n], Pb=z["Pb"][:n], PR=zp[:n, 384:], grp=np.arange(n), kind="stop"))
    for e in L5.load_entries(None):
        if e["ty"] in CWE: E.append(dict(e, PR=L5.get_proj(e), kind="test"))
    return E
def overlap_check(E):
    h = lambda x: {hashlib.md5(np.round(r[:64], 4).tobytes()).hexdigest() for r in x}
    for t in CWE:
        s = h(next(e for e in E if e["dn"] == f"stop_{t}")["x"]); te = set().union(*[h(e["x"]) for e in E if e["kind"] == "test" and e["ty"] == t])
        log(f"  [check] {t}: stop windows {len(s)} unique-context hashes, exact overlap with eval contexts: {len(s & te)} (series-level disjointness is by construction in the LS2 pool definition, not verified here)")
def resid(e, B, w):
    f = os.path.join(OUT, f"ls7a_resid{w}_{e['dn']}.npz")
    if os.path.exists(f) and not NMAX: return np.load(f)["z"]
    Z = O.resid_proj(B, e["x"], KK.project2, w)
    if not NMAX: np.savez(f, z=Z)
    return Z
def main():
    t0 = time.time(); E = entries(); log(f"  [ls7a] {len(E)} entries loaded {time.time() - t0:.0f}s"); overlap_check(E)
    fr = os.path.join(OUT, "ls7a_rows.csv" if not NMAX else "ls7a_rows_small.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {r["dataset"] for r in rows}
    for e in E:
        if e["dn"] in done: continue
        B = e["Pb"][:, 384:].astype(np.float64); P = e["PR"].astype(np.float64); X = e["x"]; ar = {}
        for a in BL: ar[f"BLEND_{a}"] = (1 - a) * B + a * P
        for a in GR: ar[f"HRAMP_{a}"] = O.hramp_op(B, P, a); ar[f"QM_{a}"] = O.qm_op(B, X, a)
        for w3 in itertools.product(WG, WG, WG): ar["BAND_%s_%s_%s" % tuple(map(str, w3))] = O.band_op(B, P, w3)
        for w in WINS:
            Z = resid(e, B, w)
            for a in GR: ar[f"RESIDW{w}_{a}"] = (1 - a) * B + a * Z
        for k, tail in ar.items(): L5.add_rows(rows, e["dn"], e["ty"], k, np.concatenate([e["Pb"][:, :384], tail.astype(np.float32)], 1), e["y"], e["grp"])
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [ls7a] {e['dn']} done ({len(ar)} arms) {time.time() - t0:.0f}s")
    log(f"ls7a DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
