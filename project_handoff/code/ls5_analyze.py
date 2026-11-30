# LS5 analysis, implements the pre-registered definitions (LS5-preregistration-2026-11-28). Usage: python ls5_analyze.py ls5_rows.csv
import sys, numpy as np, pandas as pd
R = pd.read_csv(sys.argv[1]); R["uid"] = R.dataset + "|" + R.series.astype(str); sets = list(dict.fromkeys(R.type))
def gm(v): v = np.clip(np.asarray(v, float), 1e-6, 1e6); return float(np.exp(np.log(v).mean()))
def ratios(ty, arm):
    d = R[R.type == ty]; B = d[d.arm == "BLEND_0.0"].set_index("uid"); g = d[d.arm == arm].set_index("uid"); u = g.index.intersection(B.index)
    if len(u) == 0: return None
    r = {m: gm(g.loc[u, m].values / (B.loc[u, m].values + 1e-9)) for m in ("mae720", "psd", "marg")}; r["Q"] = float(np.sqrt(r["psd"] * r["marg"])); r["c"] = r["mae720"] - 1; return r
pd.set_option("display.width", 220, "display.float_format", "{:.3f}".format)
# sanity
print("SANITY BLEND_0 ratios == 1:", all(abs(ratios(t, "BLEND_0.0")["mae720"] - 1) < 1e-6 for t in sets))
T = {}
for ty in sets:
    for a in (0.0, 0.25, 0.5, 0.75, 1.0): T[(ty, f"BLEND_{a}")] = ratios(ty, f"BLEND_{a}")
    for tau in (0.0, 0.25, 0.5, 0.75, 1.0): T[(ty, f"TAU_{tau}")] = ratios(ty, f"TAU_{tau}")
    for lam in (0.0, 0.03, 0.1, 0.3, 1.0): T[(ty, f"LAM_{lam}")] = ratios(ty, f"LAM_{lam}")
tab = pd.DataFrame([dict(set=k[0], arm=k[1], **v) for k, v in T.items() if v is not None]); print(tab[["set", "arm", "mae720", "psd", "marg", "Q"]].to_string(index=False))
gain = {ty: T[(ty, "BLEND_1.0")]["Q"] < 0.90 for ty in sets}; g = lambda ty, arm: (1 - T[(ty, arm)]["Q"]) / (1 - T[(ty, "BLEND_1.0")]["Q"]) if gain[ty] else None
print("\nprojection-gain sets:", [t for t in sets if gain[t]], "| no-gain:", [t for t in sets if not gain[t]])
best = None
for a in (0.25, 0.5, 0.75):
    n = sum(1 for ty in sets if gain[ty] and T[(ty, f"BLEND_{a}")]["c"] <= 0.03 and g(ty, f"BLEND_{a}") >= 0.5); print(f"FRONTIER alpha={a}: sets meeting c<=0.03 & g>=0.5: {n}/{len(sets)}")
    best = max(best or 0, n)
print("LS5-FRONTIER:", best >= (8 if len(sets) >= 13 else int(0.6 * len(sets))))
v = [g(ty, "BLEND_0.5") - T[(ty, "BLEND_0.5")]["c"] / T[(ty, "BLEND_1.0")]["c"] for ty in sets if gain[ty] and T[(ty, "BLEND_1.0")]["c"] > 0.03]; print("LS5-CONVEX: median [g_0.5 - c_0.5/c_proj] =", np.median(v) if v else None, "->", (np.median(v) >= 0.20) if v else None, f"(n={len(v)})")
cwe = [t for t in ("C", "E", "W") if t in sets]
if cwe and ("TAU_0.5" in tab.arm.values): print("LS5-TAU (tau=0.5, c<=0.02 & g>=0.5) per type:", {ty: (T[(ty, "TAU_0.5")]["c"] <= 0.02 and gain[ty] and g(ty, "TAU_0.5") >= 0.5) for ty in cwe})
def blendQ(ty, c):
    pts = sorted((T[(ty, f"BLEND_{a}")]["c"], T[(ty, f"BLEND_{a}")]["Q"]) for a in (0.0, 0.25, 0.5, 0.75, 1.0))
    if c < pts[0][0] or c > pts[-1][0]: return None
    for (c0, q0), (c1, q1) in zip(pts[:-1], pts[1:]):
        if c0 <= c <= c1: return q0 + (q1 - q0) * (c - c0) / (c1 - c0 + 1e-12)
if cwe and ("LAM_0.0" in tab.arm.values):
    res = {}
    for lam in (0.0, 0.03, 0.1, 0.3, 1.0):
        row = {}
        for ty in cwe:
            bq = blendQ(ty, T[(ty, f"LAM_{lam}")]["c"]); q = T[(ty, f"LAM_{lam}")]["Q"]; row[ty] = (None if bq is None else q - bq)
        res[lam] = row
    print("LAM Q minus blend-curve Q at equal cost (negative = learned better; None = outside blend range):"); print(pd.DataFrame(res).T.to_string())
    print("LS5-LEARNED (some lambda dominates by >=0.03 on >=2 types):", [lam for lam, r in res.items() if sum(1 for x in r.values() if x is not None and x <= -0.03) >= 2], "| DOMINATED (every lambda worse by >0.03 on >=2 types):", all(sum(1 for x in r.values() if x is not None and x > 0.03) >= 2 for r in res.values()))
for ty in ("TREND", "RW", "exchange_rate"):
    if ty in sets: print(f"LS5-TREND {ty}: any alpha in (0,1] with Q<1 and c<=0.03:", any(T[(ty, f"BLEND_{a}")]["Q"] < 1 and T[(ty, f"BLEND_{a}")]["c"] <= 0.03 for a in (0.25, 0.5, 0.75, 1.0)))
