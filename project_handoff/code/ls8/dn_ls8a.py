# LS8a: constrained proximal restoration around R (DPOPT) + target diagnostics. Pre-registered 2026-11-28 (LS8a, A1, A2). No training.
import os, time, numpy as np, pandas as pd
import dn_ls7a as A7, dn_ls5 as L5
import ls8_ops as O
KK = L5.KK; OUT = L5.OUT; NMAX = A7.NMAX; LG = [0.0, 0.03, 0.1, 0.3, 1.0, 3.0]; CONVN = 400; NSTOP = 600
def log(*a): print(*a, flush=True)
def extras(A, y):
    a, b = A[:, 384:].astype(np.float64), y[:, 384:].astype(np.float64); n = a.shape[1]
    def acf(v):
        v = v - v.mean(1, keepdims=True); F = np.fft.rfft(v, 2 * n, axis=1); c = np.fft.irfft(np.abs(F) ** 2, axis=1)[:, 1:49]; return c / (np.fft.irfft(np.abs(F) ** 2, axis=1)[:, :1] + 1e-9)
    ex = dict(acf_err=np.abs(acf(a) - acf(b)).mean(1), inc_w1=np.abs(np.sort(np.diff(a, axis=1), 1) - np.sort(np.diff(b, axis=1), 1)).mean(1))
    va, vb = a.reshape(len(a), -1, 48).var(2), b.reshape(len(b), -1, 48).var(2); ex["rv_err"] = np.abs(np.log((va + 1e-6) / (vb + 1e-6))).mean(1); return ex
def add_rows(rows, dn, ty, arm, A, y, grp):
    Mt = L5.G.metrics(A, y); Mt.update(L5.M.probes(A, y)); Mt.update(extras(A, y))
    for g in sorted(set(grp)): m = grp == g; rows.append(dict(dataset=dn, type=ty, arm=arm, series=g, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in Mt.items()}))
def main():
    t0 = time.time(); E = A7.entries(); log(f"  [ls8a] {len(E)} entries loaded {time.time() - t0:.0f}s")
    fr = os.path.join(OUT, "ls8a_rows.csv" if not NMAX else "ls8a_rows_small.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {r["dataset"] for r in rows}
    for e in E:
        if e["dn"] in done: continue
        if e["kind"] == "stop" and len(e["x"]) > NSTOP:  # evenly spaced subset of the stop pool (A2: compute budget); all arms use the same subset
            ix = np.unique(np.linspace(0, len(e["x"]) - 1, NSTOP).astype(int)); e = dict(e, x=e["x"][ix], y=e["y"][ix], Pb=e["Pb"][ix], PR=e["PR"][ix], grp=np.arange(len(ix)))
        B = e["Pb"][:, 384:].astype(np.float64); P = e["PR"].astype(np.float64); X = e["x"].astype(np.float64); Yt = e["y"][:, 384:768].astype(np.float64); H = e["Pb"][:, :384]; ar = {}
        for a in A7.BL: ar[f"BLEND_{a}"] = (1 - a) * B + a * P
        tg = {"g": O.targets_ctx(X), "l256": O.targets_ctx(X, k=256), "l128": O.targets_ctx(X, k=128)}
        for nm, (tq, ls) in tg.items():
            for l in LG: ar[f"DPOPT_{nm}_{l}"] = O.dpopt(B, X, tq, ls, l)
            log(f"    {e['dn']} DPOPT_{nm} {time.time() - t0:.0f}s")
        if e["kind"] == "test":
            tq, ls = O.targets_oracle(Yt)
            for l in LG[1:]: ar[f"DPOPTO_{l}"] = O.dpopt(B, X, tq, ls, l)
            ar["POR"] = np.stack([KK.project2(B[i], Yt[i], None, 40) for i in range(len(B))])
        else:  # CONV phase (stop pools only): optimiser-setting sensitivity on the first CONVN windows
            n = min(CONVN, len(B)); tq, ls = tg["g"]; cv = {}
            for l in (0.3, 1.0):
                for st, lr in ((300, 0.05), (1000, 0.05), (3000, 0.05), (1000, 0.02), (1000, 0.1)): cv[f"CONV_{l}_s{st}_lr{lr}"] = O.dpopt(B[:n], X[:n], tq[:n], ls[:n], l, steps=st, lr=lr)
            for k, tail in cv.items(): add_rows(rows, e["dn"], e["ty"], k, np.concatenate([H[:n], tail.astype(np.float32)], 1), e["y"][:n], e["grp"][:n])
        for k, tail in ar.items(): add_rows(rows, e["dn"], e["ty"], k, np.concatenate([H, tail.astype(np.float32)], 1), e["y"], e["grp"])
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [ls8a] {e['dn']} done ({len(ar)} arms) {time.time() - t0:.0f}s")
    log(f"ls8a DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
