# LS7a analysis (pre-registration: LS7a-preregistration-2026-11-28). Usage: python ls7a_analyze.py ls7a_rows.csv
import sys, re, numpy as np, pandas as pd
R = pd.read_csv(sys.argv[1]); R["uid"] = R.dataset.astype(str) + "|" + R.series.astype(str); R["stop"] = R.dataset.astype(str).str.startswith("stop_")
CWE = ("C", "E", "W"); CAPS = {"C": [0.05, 0.10, 0.15], "E": [0.01], "W": [0.01]}; POOLCAP = {"C": 0.10, "E": 0.01, "W": 0.01}; GUARD = 1.10
def gm(v): v = np.clip(np.asarray(v, float), 1e-6, 1e6); return float(np.exp(np.log(v).mean()))
IDX = {}
for key, d in R.groupby(["type", "stop", "arm"]): IDX[key] = d.set_index("uid")
def ratios(ty, stop, arm):
    g = IDX.get((ty, stop, arm)); b = IDX.get((ty, stop, "BLEND_0.0"))
    if g is None or b is None: return None
    u = g.index.intersection(b.index); r = {m: gm(g.loc[u, m].values / (b.loc[u, m].values + 1e-9)) for m in ("mae720", "psd", "marg", "p_inc", "p_ac")}
    r["Q"] = float(np.sqrt(r["psd"] * r["marg"])); r["c"] = r["mae720"] - 1; return r
def info(arm):
    m = re.match(r"(BLEND|HRAMP|QM)_([\d.]+)$", arm)
    if m: return m.group(1), float(m.group(2)), 1
    m = re.match(r"RESIDW(\d+)_([\d.]+)$", arm)
    if m: return "RESIDW" + m.group(1), float(m.group(2)), 2
    m = re.match(r"BAND_([\d.]+)_([\d.]+)_([\d.]+)$", arm)
    if m: return "BAND", float(np.mean([float(x) for x in m.groups()])), 3
    return None
arms = [a for a in R.arm.unique() if info(a)]
ok = lambda r, cap: r is not None and r["c"] <= cap and r["p_inc"] <= GUARD and r["p_ac"] <= GUARD
def choose(ty, cap, pool):
    best = None
    for a in pool:
        r = ratios(ty, True, a)
        if not ok(r, cap): continue
        f, s, n = info(a)
        if best is None or r["Q"] < best[0] - 0.005 or (abs(r["Q"] - best[0]) <= 0.005 and (n, s) < (best[3], best[2])): best = (r["Q"], a, s, n)
    return None if best is None else best[1]
print("SANITY: BLEND_0.0 ratios == 1:", all(abs(ratios(t, st, "BLEND_0.0")["mae720"] - 1) < 1e-6 for t in CWE for st in (True, False) if ratios(t, st, "BLEND_0.0")))
sel, blsel, T = {}, {}, {}
bl = [a for a in arms if a.startswith("BLEND")]
print("\n=== selection on stop pool, test on eval sets (ratios to BASE) ===")
for t in CWE:
    for cap in CAPS[t]:
        a = choose(t, cap, arms); b = choose(t, cap, bl); sel[(t, cap)] = a; blsel[(t, cap)] = b
        for nm, arm in (("SEL", a), ("BL*", b)):
            if arm is None: print(f"{t} cap {cap} {nm}: no eligible arm"); continue
            rs, rt = ratios(t, True, arm), ratios(t, False, arm); T[(t, cap, nm)] = (arm, rs, rt)
            print(f"{t} cap {cap} {nm:3s} {arm:18s} stop c {rs['c']:+.3f} Q {rs['Q']:.3f} | test c {rt['c']:+.3f} Q {rt['Q']:.3f} psd {rt['psd']:.2f} marg {rt['marg']:.2f} P-INC {rt['p_inc']:.2f} P-AC {rt['p_ac']:.2f}")
for t in CWE:
    for a in ("BLEND_1.0", "BLEND_0.0"):
        rt = ratios(t, False, a); print(f"{t} control {a}: test c {rt['c']:+.3f} Q {rt['Q']:.3f}")
# pooled arm
best = None
for a in arms:
    rr = {t: ratios(t, True, a) for t in CWE}
    if all(ok(rr[t], POOLCAP[t]) for t in CWE):
        q = np.mean([rr[t]["Q"] for t in CWE]); f, s, n = info(a)
        if best is None or q < best[0] - 0.005 or (abs(q - best[0]) <= 0.005 and (n, s) < (best[3], best[2])): best = (q, a, s, n)
pooled = None if best is None else best[1]; print("\nPooled arm CWE*:", pooled)
# ---- readings
def tr(t, cap): return T.get((t, cap, "SEL"))
print("\n=== pre-registered readings ===")
tt = {(t, cap): (tr(t, cap) is not None and tr(t, cap)[2]["c"] <= cap + 0.01 and tr(t, cap)[2]["p_inc"] <= GUARD and tr(t, cap)[2]["p_ac"] <= GUARD) for t in CWE for cap in CAPS[t]}
print("B7-TRANSFER per (type, cap):", tt)
print("B7-C-GAIN (C cap 0.10 test Q <= 0.50):", tr("C", 0.10) is not None and tr("C", 0.10)[2]["Q"] <= 0.50, "| Q =", None if tr("C", 0.10) is None else round(tr("C", 0.10)[2]["Q"], 3))
print("B7-EW-GAIN: E test Q <= 0.65:", tr("E", 0.01) is not None and tr("E", 0.01)[2]["Q"] <= 0.65, "| W test Q <= 0.80:", tr("W", 0.01) is not None and tr("W", 0.01)[2]["Q"] <= 0.80)
bb = {}
for t in CWE:
    for cap in CAPS[t]:
        s, b = T.get((t, cap, "SEL")), T.get((t, cap, "BL*"))
        bb[(t, cap)] = bool(s and b and s[2]["c"] <= cap + 0.01 and b[2]["c"] <= cap + 0.01 and s[2]["Q"] <= b[2]["Q"] - 0.03)
print("B7-BEATS-BLEND per (type, cap):", bb)
fam = lambda a: None if a is None else info(a)
def differ(a, b):
    if a is None or b is None: return None
    (f1, s1, _), (f2, s2, _) = fam(a), fam(b); return f1 != f2 or abs(s1 - s2) >= 0.25
td = {t: differ(sel[("C", 0.10)], sel[(t, 0.01)]) for t in ("E", "W")}; print("B7-TYPE-DIFF (C cap0.10 vs E/W cap0.01):", td, "| selected:", {k: v for k, v in sel.items()})
if pooled:
    one = {t: abs(ratios(t, False, pooled)["Q"] - (tr(t, 0.10) if t == "C" else tr(t, 0.01))[2]["Q"]) <= 0.03 if (tr(t, 0.10) if t == "C" else tr(t, 0.01)) else None for t in CWE}
    print("B7-ONE-BRIDGE (pooled within 0.03 test Q of each type-specific arm):", one, "->", all(v for v in one.values() if v is not None))
sh = {(t, cap): (None if tr(t, cap) is None else round(abs(tr(t, cap)[1]["Q"] - tr(t, cap)[2]["Q"]), 3)) for t in CWE for cap in CAPS[t]}
print("B7-SHRINK |stop Q - test Q| (<= 0.05):", sh, "->", all(v is not None and v <= 0.05 for v in sh.values()))
