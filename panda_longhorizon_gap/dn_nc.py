# NC1: statistics projection (P1) on non-chaotic dev data. Pre-registered 2026-11-27 BEFORE any number: project doc "Non-chaotic-projection-test-NC1-preregistration". No training.
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane"))
import numpy as np, pandas as pd
import lane as L, suite as S, gap_check as G
H = S.H; TT = 768; OUTD = os.path.join("results_confirm13", "g1p1"); os.makedirs(OUTD, exist_ok=True); NIT = 40
def log(*a): print(*a, flush=True)
def project(init, ctx, n_iter, rng, random_phase):
    n = len(init); tq = np.sort(np.interp(np.linspace(0, len(ctx) - 1, n), np.arange(len(ctx)), np.sort(ctx))); F = np.abs(np.fft.rfft(ctx)); kk = np.arange(n // 2 + 1) * len(ctx) / n
    amp = np.interp(kk, np.arange(len(F)), F) * np.sqrt(n / len(ctx)); amp[0] = abs(tq.sum())
    ph = np.angle(np.fft.rfft(init)) if not random_phase else rng.uniform(0, 2 * np.pi, n // 2 + 1)
    if random_phase: ph[0] = 0
    y = np.fft.irfft(amp * np.exp(1j * ph), n=n)
    for _ in range(n_iter): y = tq[np.argsort(np.argsort(y))]; y = np.fft.irfft(amp * np.exp(1j * np.angle(np.fft.rfft(y))), n=n)
    return tq[np.argsort(np.argsort(y))].astype(np.float32)
def main():
    EV = L.eval_sets(); AR = {t: L.get_arm("S:" + t, 0, True, {}, False, True, "F") for t in ("E", "W")}; rows = []; extra = []; rng = np.random.default_rng(21); t0 = time.time()
    for dn, d in EV.items():
        t = d["type"]; arm, r, _ = AR[t]; step = L.arm_step(arm, r, True, L.TID[t], "F"); x, y, grp = d["x"], d["y"], d["grp"]; Pb = G.chain(step, x); log(f"  [{dn}] B chain {time.time() - t0:.0f}s")
        def tail(s, rp, win=None): return np.stack([project(Pb[i, s:], x[i] if win is None else x[i, -win:], NIT, rng, rp) for i in range(len(x))])
        arms = {"B": Pb}
        for s in (256, 384): arms[f"P1_B_{s}"] = np.concatenate([Pb[:, :s], tail(s, False)], 1); arms[f"R_{s}"] = np.concatenate([Pb[:, :s], tail(s, True)], 1)
        arms["P1_B_384_c256"] = np.concatenate([Pb[:, :384], tail(384, False, 256)], 1)
        for an, P in arms.items(): L.add_rows(rows, dn, an, -1, P, d)
        for g in sorted(set(grp)):
            m = np.where(grp == g)[0]; cc = [np.corrcoef(Pb[i, 384:], y[i, 384:])[0, 1] if Pb[i, 384:].std() > 1e-8 else 0.0 for i in m]; extra.append(dict(dataset=dn, series=g, rho=float(np.nanmean(cc))))
        log(f"  [{dn}] done {time.time() - t0:.0f}s"); pd.DataFrame(rows).to_csv(os.path.join(OUTD, "nc1_rows.csv"), index=False); pd.DataFrame(extra).to_csv(os.path.join(OUTD, "nc1_rho.csv"), index=False)
    log("nc1 DONE")
if __name__ == "__main__": main()
