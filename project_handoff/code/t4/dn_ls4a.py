# LS4a: projection on series never used before (real + synthetic), base = Panda alone. Pre-registered 2026-11-28 (LS4). No training.
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "ls4"))
import numpy as np, pandas as pd
import suite as S, gap_check as G, dn_l1_common as KK
import dn_ls2 as M
OUT = os.environ["SUITE_OUT"]; os.makedirs(OUT, exist_ok=True); TT = 768
def log(*a): print(*a, flush=True)
def synth(fam, n=20, L=2400):
    out = []; t = np.arange(L)
    for i in range(n):
        r = np.random.default_rng(100 * (["RW", "TREND", "REGIME", "CHPER", "STATSEAS", "SPIKY"].index(fam) + 1) + i)
        if fam == "RW": x = np.cumsum(r.standard_normal(L))
        elif fam == "TREND": x = r.choice([-1, 1]) * r.uniform(0.002, 0.01) * t + 2 * np.sin(2 * np.pi * t / 24 + r.uniform(0, 6.28)) + 0.5 * r.standard_normal(L)
        elif fam == "REGIME":
            m = np.zeros(L); k = 0; cur = 0.0
            while k < L: d = int(r.exponential(300)) + 50; cur = r.choice([-3.0, 0.0, 3.0]); m[k:k + d] = cur; k += d
            e = r.standard_normal(L); x = np.zeros(L)
            for j in range(1, L): x[j] = 0.9 * x[j - 1] + e[j]
            x = x + m
        elif fam == "CHPER":
            cp = int(r.uniform(900, 1500)); ph = np.cumsum(np.where(t < cp, 2 * np.pi / 24, 2 * np.pi / 33)); x = 2 * np.sin(ph + r.uniform(0, 6.28)) + 0.3 * r.standard_normal(L)
        elif fam == "STATSEAS":
            e = r.standard_normal(L); n1 = np.zeros(L)
            for j in range(2, L): n1[j] = 0.6 * n1[j - 1] - 0.2 * n1[j - 2] + e[j]
            x = 2 * np.sin(2 * np.pi * t / 24 + r.uniform(0, 6.28)) + n1
        elif fam == "SPIKY":
            x = np.zeros(L); ev = np.where(r.random(L) < 0.01)[0]
            for k in ev: x[k:] += r.exponential(3.0) * np.exp(-np.arange(L - k) / 20.0)
            x = x + 0.1 * r.standard_normal(L)
        out.append(x.astype(np.float32))
    return out
def datasets():
    D = {}; z = np.load("ls4_real.npz")
    for n in ("exchange_rate", "solar_AL", "electricity", "traffic"): D[n] = dict(ev=[(f"{n}:{c}", z[n][:, c][None]) for c in range(z[n].shape[1])], nper=8, kind="real")
    for fam in ("RW", "TREND", "REGIME", "CHPER", "STATSEAS", "SPIKY"): D[fam] = dict(ev=[(f"{fam}:{i}", a[None]) for i, a in enumerate(synth(fam))], nper=4, kind="synth")
    return D
def main():
    t0 = time.time(); rows = []; f = os.path.join(OUT, "ls4a_rows.csv")
    for dn, d in datasets().items():
        E = S.eval_windows(d["ev"], d["nper"], np.random.default_rng(7), hor=TT); x = np.concatenate([e[1] for e in E]); y = np.concatenate([e[2] for e in E])[:, :TT]; grp = np.concatenate([[e[0]] * len(e[1]) for e in E])
        log(f"[{dn}] {len(x)} windows, {len(set(grp))} series"); P = G.chain_panda(x, "ls4_" + dn)
        arms = {"Panda": P}
        for nm, cf in (("P1_ctx", lambda c: c), ("P1_c256", lambda c: c[-256:])): arms[nm] = np.concatenate([P[:, :384], np.stack([KK.project2(P[i, 384:], cf(x[i]), None, 40) for i in range(len(x))])], 1)
        arms["H3_IAAFT"] = np.concatenate([P[:, :384], G.iaaft_roll(x, 384, 9)], 1)
        for an, A in arms.items():
            Mt = G.metrics(A, y); Mt.update(M.probes(A, y))
            for g in sorted(set(grp)): m = grp == g; rows.append(dict(dataset=dn, kind=d["kind"], arm=an, series=g, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in Mt.items()}))
        pd.DataFrame(rows).to_csv(f, index=False); log(f"  [{dn}] done {time.time() - t0:.0f}s")
    log(f"ls4a DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
