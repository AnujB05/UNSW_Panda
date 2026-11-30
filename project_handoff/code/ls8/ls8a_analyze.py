# LS8a analysis (pre-registration LS8a + A1 + A2). Usage: python ls8a_analyze.py ls8a_rows.csv
import sys, re, numpy as np, pandas as pd
R = pd.read_csv(sys.argv[1], low_memory=False); R["uid"] = R.dataset.astype(str) + "|" + R.series.astype(str); R["stop"] = R.dataset.astype(str).str.startswith("stop_")
CWE = ("C", "E", "W"); CAPS = {"C": [0.05, 0.10, 0.15], "E": [0.01], "W": [0.01]}; GUARD = 1.10
MS = ("mae720", "psd", "marg", "p_inc", "p_ac", "acf_err", "inc_w1", "rv_err")
def gm(v): v = np.clip(np.asarray(v, float), 1e-6, 1e6); return float(np.exp(np.log(v).mean()))
IDX = {k: d.set_index("uid") for k, d in R.groupby(["type", "stop", "arm"])}
def ratios(ty, stop, arm, base="BLEND_0.0"):
    g = IDX.get((ty, stop, arm)); b = IDX.get((ty, stop, base))
    if g is None or b is None: return None
    u = g.index.intersection(b.index)
    if len(u) == 0: return None
    r = {m: gm(g.loc[u, m].values / (b.loc[u, m].values + 1e-9)) for m in MS}; r["Q"] = float(np.sqrt(r["psd"] * r["marg"])); r["c"] = r["mae720"] - 1; return r
ok = lambda r, cap: r is not None and r["c"] <= cap and r["p_inc"] <= GUARD and r["p_ac"] <= GUARD
def fam(a): m = re.match(r"(DPOPT_g|DPOPT_l256|DPOPT_l128|BLEND)_([\d.]+)$", a); return (m.group(1), float(m.group(2))) if m else None
def choose(ty, cap, pool):
    best = None
    for a in pool:
        r = ratios(ty, True, a)
        if not ok(r, cap): continue
        f, s = fam(a)
        if best is None or r["Q"] < best[0] - 0.005 or (abs(r["Q"] - best[0]) <= 0.005 and s < best[2]): best = (r["Q"], a, s)
    return None if best is None else best[1]
arms = [a for a in R.arm.unique() if fam(a)]; fams = {f: [a for a in arms if fam(a)[0] == f and fam(a)[1] > 0] for f in ("DPOPT_g", "DPOPT_l256", "DPOPT_l128", "BLEND")}
print("SANITY DPOPT_g_0.0 == BLEND_0.0:", all(abs(ratios(t, st, "DPOPT_g_0.0")["mae720"] - 1) < 1e-6 for t in CWE for st in (True, False) if ratios(t, st, "DPOPT_g_0.0")))
print("\n=== NOT-FEASIBLE check: DPOPT_g_3.0 marg ratio vs PROJ (BLEND_1.0), eval ===")
feas = {}
for t in CWE:
    a, b = ratios(t, False, "DPOPT_g_3.0"), ratios(t, False, "BLEND_1.0"); feas[t] = a["marg"] <= 1.3 * b["marg"]; print(t, f"DPOPT l=3 marg {a['marg']:.3f} PROJ marg {b['marg']:.3f} c {a['c']:+.3f} -> feasible {feas[t]}")
sel, T = {}, {}
print("\n=== selection on stop, test on eval (ratios to BASE) ===")
for t in CWE:
    for cap in CAPS[t]:
        for f in ("DPOPT_g", "DPOPT_l256", "DPOPT_l128", "BLEND"):
            a = choose(t, cap, fams[f]); sel[(t, cap, f)] = a
            if a is None: print(f"{t} cap {cap} {f}: no eligible arm"); continue
            rs, rt = ratios(t, True, a), ratios(t, False, a); T[(t, cap, f)] = (a, rs, rt)
            print(f"{t} cap {cap} {f:10s} {a:16s} stop c {rs['c']:+.3f} Q {rs['Q']:.3f} | test c {rt['c']:+.3f} Q {rt['Q']:.3f} psd {rt['psd']:.2f} marg {rt['marg']:.2f} P-AC {rt['p_ac']:.2f} acf {rt['acf_err']:.2f} inc {rt['inc_w1']:.2f} rv {rt['rv_err']:.2f}")
bl_eval = {t: [(ratios(t, False, a)["c"], ratios(t, False, a)["Q"], a) for a in fams["BLEND"]] for t in CWE}
def below(t, r): return all(q >= r["Q"] + 0.03 for c, q, a in bl_eval[t] if c <= r["c"])
print("\n=== pre-registered readings ===")
caps_main = [("C", 0.10), ("E", 0.01), ("W", 0.01)]
bt = {k: (T.get((*k, "DPOPT_g")) is not None and below(k[0], T[(*k, "DPOPT_g")][2])) for k in caps_main}; print("DPOPT-BEATS (below blend frontier by >=0.03 Q) per type:", bt, "->", sum(bt.values()) >= 2)
def dq(k, f): s, b = T.get((*k, f)), T.get((*k, "BLEND")); return None if not (s and b) else round(s[2]["Q"] - b[2]["Q"], 3)
dd = {k[0]: dq(k, "DPOPT_g") for k in caps_main}; print("DPOPT Q - BLEND Q at selected points (test):", dd)
print("DPOPT-EQUAL (all |dQ|<=0.03):", all(v is not None and abs(v) <= 0.03 for v in dd.values()), "| DPOPT-WORSE (dQ>0.03 on >=2):", sum(1 for v in dd.values() if v is not None and v > 0.03) >= 2)
tmp = {}
for k in caps_main:
    s, b = T.get((*k, "DPOPT_g")), T.get((*k, "BLEND"))
    if s and b: tmp[k[0]] = (round(s[2]["p_ac"] / b[2]["p_ac"], 2), round(s[2]["acf_err"] / b[2]["acf_err"], 2))
print("TEMPORAL (DPOPT/BLEND ratio of P-AC, acf_err; OK if both <=1.10):", tmp, "->", all(a <= 1.10 and b <= 1.10 for a, b in tmp.values()))
wt = {}
for k in caps_main:
    g = T.get((*k, "DPOPT_g"))
    for f in ("DPOPT_l256", "DPOPT_l128"):
        v = T.get((*k, f))
        if g and v: wt[(k[0], f)] = round(g[2]["Q"] - v[2]["Q"], 3)
print("WINDOW-TARGET (ctx-global Q minus window Q, >=0.03 = window better):", wt)
# oracle (symmetric eval-side best at cap, both diagnostic)
tg = {}
for t in CWE:
    cands = lambda names: [(ratios(t, False, a)["c"], ratios(t, False, a)["Q"], a) for a in names if ratios(t, False, a)]
    ctxs = cands(fams["DPOPT_g"]); orc = cands([a for a in R.arm.unique() if a.startswith("DPOPTO_") or a == "POR"])
    for cap in CAPS[t]:
        bc = min([q for c, q, a in ctxs if c <= cap] or [np.nan]); bo = min([q for c, q, a in orc if c <= cap] or [np.nan]); tg[(t, cap)] = (round(bc, 3), round(bo, 3), round(bc - bo, 3))
print("TARGET-GAP (eval-side best Q at cap: ctx-target DPOPT, oracle-target; gap):", tg)
gm_ = [v[2] for k, v in tg.items() if k in caps_main and not np.isnan(v[2])]; print(" -> TARGET-GAP true (>=0.05 on >=2 types):", sum(1 for g in gm_ if g >= 0.05) >= 2, "| not bottleneck (<0.03 on >=2):", sum(1 for g in gm_ if g < 0.03) >= 2)
print("\n=== CONV (stop pools, first windows; A2: base 1000 steps lr 0.05) ===")
for t in CWE:
    for l in (0.3, 1.0):
        rr = {k: ratios(t, True, f"CONV_{l}_{k}") for k in ("s300_lr0.05", "s1000_lr0.05", "s3000_lr0.05", "s1000_lr0.02", "s1000_lr0.1")}
        if any(v is None for v in rr.values()): print(t, l, "missing"); continue
        d = lambda a, b: (round(rr[a]["c"] - rr[b]["c"], 3), round(rr[a]["Q"] - rr[b]["Q"], 3))
        print(t, f"l={l} s3000-s1000 (dc,dQ) {d('s3000_lr0.05','s1000_lr0.05')} | s300-s1000 {d('s300_lr0.05','s1000_lr0.05')} | lr0.02-0.05 {d('s1000_lr0.02','s1000_lr0.05')} | lr0.1-0.05 {d('s1000_lr0.1','s1000_lr0.05')}")
