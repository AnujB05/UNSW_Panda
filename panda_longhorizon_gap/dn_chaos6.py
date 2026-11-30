# G1 (switch-point frontier / oracle gate) + P1 (B-phase statistics projection). Pre-registered 2026-11-27 BEFORE any number: project doc "Gate-oracle-and-projection-tests-G1-P1-preregistration". No training.
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd
import dn_chaos as DC, lane_chaos as L, suite as S, gap_check as G
C, H = S.C, S.H; log = DC.log; TT = 768
OUTD = os.path.join("results_confirm13", "g1p1"); os.makedirs(OUTD, exist_ok=True); GRID = [128, 256, 384, 512, 640]; NIT = 40
def project(init, ctx, n_iter, rng, random_phase):
    n = len(init); tq = np.sort(np.interp(np.linspace(0, len(ctx) - 1, n), np.arange(len(ctx)), np.sort(ctx))); F = np.abs(np.fft.rfft(ctx)); kk = np.arange(n // 2 + 1) * len(ctx) / n
    amp = np.interp(kk, np.arange(len(F)), F) * np.sqrt(n / len(ctx)); amp[0] = abs(tq.sum())
    ph = np.angle(np.fft.rfft(init)) if not random_phase else rng.uniform(0, 2 * np.pi, n // 2 + 1)
    if random_phase: ph[0] = 0
    y = np.fft.irfft(amp * np.exp(1j * ph), n=n)
    for _ in range(n_iter): y = tq[np.argsort(np.argsort(y))]; y = np.fft.irfft(amp * np.exp(1j * np.angle(np.fft.rfft(y))), n=n)
    return tq[np.argsort(np.argsort(y))].astype(np.float32)
def main():
    EV = L.eval_sets()["T1"]; x, y, grp = EV["x"], EV["y"], EV["grp"]; armB, rB, bstep = DC.load_B(); t0 = time.time(); Pb = G.chain(bstep, x); log(f"  [B chain] {time.time() - t0:.0f}s")
    rows = []; per = {}
    def add(name, P):
        M = G.metrics(P, y); DC.rows_from(rows, name, -1, [M], EV); per[name] = M; log(f"  [arm] {name} done {time.time() - t0:.0f}s")
    add("B", Pb)
    for s in GRID: add(f"HO_{s}", np.concatenate([Pb[:, :s], G.iaaft_roll(x, TT - s, 9)], 1))
    rng = np.random.default_rng(5); n = TT - 384
    add("P1_Bphase", np.concatenate([Pb[:, :384], np.stack([project(Pb[i, 384:], x[i], NIT, rng, False) for i in range(len(x))])], 1))
    add("P1_randphase", np.concatenate([Pb[:, :384], np.stack([project(Pb[i, 384:], x[i], NIT, rng, True) for i in range(len(x))])], 1))
    df = pd.DataFrame(rows); df.to_csv(os.path.join(OUTD, "g1p1_rows.csv"), index=False)
    B = df[df.arm == "B"].set_index("series"); sel = {}
    for g in sorted(set(grp)):
        sc = {s: df[(df.arm == f"HO_{s}") & (df.series == g)].iloc[0] for s in GRID}; best = min(GRID, key=lambda s: sc[s].mae720 / B.loc[g, "mae720"] + sc[s].marg / B.loc[g, "marg"]); sel[g] = best
    orc = []
    for g, s in sel.items(): r = df[(df.arm == f"HO_{s}") & (df.series == g)].iloc[0].to_dict(); r["arm"] = "ORACLE"; orc.append(r)
    pd.concat([df, pd.DataFrame(orc)]).to_csv(os.path.join(OUTD, "g1p1_rows.csv"), index=False); pd.Series(sel).to_csv(os.path.join(OUTD, "oracle_choice.csv")); log("g1p1 DONE")
if __name__ == "__main__": main()
