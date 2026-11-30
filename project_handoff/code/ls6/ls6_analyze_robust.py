# LS6 analysis (pre-registration: LS6-preregistration-2026-11-28). Usage: python ls6_analyze.py ls5_rows.csv ls6_rows.csv ls4a_rows.csv
import sys, itertools, numpy as np, pandas as pd
R5 = pd.read_csv(sys.argv[1]); R6 = pd.read_csv(sys.argv[2]); R4 = pd.read_csv(sys.argv[3]) if len(sys.argv) > 3 else None
R = pd.concat([R5[R5.arm.str.startswith("BLEND")], R6], ignore_index=True); R["uid"] = R.dataset + "|" + R.series.astype(str)
R["sidx"] = R.groupby(["dataset", "arm"]).cumcount()   # series index within dataset (same order in every arm)
sets = [t for t in dict.fromkeys(R5.type)]; AL = (0.25, 0.5, 0.75, 1.0); rng = np.random.default_rng(0)
def gm(v): v = np.clip(np.asarray(v, float), 1e-6, 1e6); return float(np.exp(np.log(v).mean()))
MET = ("mae720", "psd", "marg", "p_inc", "p_ac")
def sub(ty, arm, par=None):
    d = R[(R.type == ty) & (R.arm == arm)]
    return d if par is None else d[d.sidx % 2 == par]
def ratios(ty, arm, par=None, idx=None):
    g = sub(ty, arm, par).set_index("uid"); B = sub(ty, "BLEND_0.0", par).set_index("uid"); u = g.index.intersection(B.index)
    if idx is not None: u = u[idx[idx < len(u)]]
    if len(u) == 0: return None
    r = {m: gm(g.loc[u, m].values / (B.loc[u, m].values + 1e-9)) for m in MET}; r["Q"] = float(np.sqrt(r["psd"] * r["marg"])); r["c"] = r["mae720"] - 1; return r
def blend_pts(ty, par=None, idx=None):
    P = [ratios(ty, f"BLEND_{a}", par, idx) for a in (0.0, 0.25, 0.5, 0.75, 1.0)]
    F = [p for p in P if not any((q is not p) and q["c"] <= p["c"] and q["Q"] <= p["Q"] and (q["c"] < p["c"] or q["Q"] < p["Q"]) for q in P)]   # Pareto frontier (A2 robust reading)
    return sorted(F, key=lambda r: r["c"])
def blend_at(ty, c, key="Q", par=None, idx=None):
    pts = blend_pts(ty, par, idx)
    if len(pts) == 1: return pts[0][key] if abs(c - pts[0]["c"]) < 1e-9 else None
    if c < pts[0]["c"] or c > pts[-1]["c"]: return None
    for p0, p1 in zip(pts[:-1], pts[1:]):
        if p0["c"] <= c <= p1["c"]: return p0[key] + (p1[key] - p0[key]) * (c - p0["c"]) / (p1["c"] - p0["c"] + 1e-12)
pd.set_option("display.width", 220, "display.float_format", "{:.3f}".format)
print("SANITY: BAND_1_1_1 == BLEND_1.0 (psd/marg within 1%):", all(abs(ratios(t, "BAND_1.0_1.0_1.0")["psd"] / ratios(t, "BLEND_1.0")["psd"] - 1) < .01 and abs(ratios(t, "BAND_1.0_1.0_1.0")["marg"] / ratios(t, "BLEND_1.0")["marg"] - 1) < .01 for t in sets),
      "| BAND_0_0_0, QM_0, RESID_0 == BASE:", all(abs(ratios(t, a)["mae720"] - 1) < 1e-4 for t in sets for a in ("BAND_0.0_0.0_0.0", "QM_0.0", "RESID_0.0")))
gain = {t: ratios(t, "BLEND_1.0")["Q"] < 0.90 for t in sets}; gset = [t for t in sets if gain[t]]
def g_of(ty, r, key="Q"): return (1 - r[key]) / (1 - ratios(ty, "BLEND_1.0")[key])
# ---------------- S1
if R4 is not None:
    R4["uid"] = R4.dataset + "|" + R4.series.astype(str); S = []
    for ds in dict.fromkeys(R4.dataset):
        d = R4[R4.dataset == ds]; B = d[d.arm == "Panda"].set_index("uid"); out = {}
        for arm in ("P1_ctx", "H3_IAAFT"): g = d[d.arm == arm].set_index("uid"); u = g.index.intersection(B.index); out[arm] = gm(g.loc[u, "mae720"].values / (B.loc[u, "mae720"].values + 1e-9)) - 1
        S.append(dict(set=ds, c_proj=out["P1_ctx"], c_h3=out["H3_IAAFT"], s=(out["P1_ctx"] / out["H3_IAAFT"] if out["H3_IAAFT"] > 0.03 else np.nan)))
    S = pd.DataFrame(S); print("\nS1 headroom proxy:"); print(S.to_string(index=False)); ms = S.s.dropna()
    print(f"LS6-FLOOR (median s >= 0.7, n={len(ms)}):", bool(np.median(ms) >= 0.7) if len(ms) else None, "| median s =", float(np.median(ms)) if len(ms) else None, "| (s < 0.4 -> headroom plausible:", bool(np.median(ms) < 0.4) if len(ms) else None, ")")
# ---------------- S2
singles = {"low": "BAND_1.0_0.0_0.0", "mid": "BAND_0.0_1.0_0.0", "high": "BAND_0.0_0.0_1.0"}; rows2 = []
for t in sets:
    for w in itertools.product((0, 1), repeat=3):
        if sum(w) == 0: continue
        r = ratios(t, "BAND_%.1f_%.1f_%.1f" % w); rows2.append(dict(set=t, bands="".join("LMH"[i] for i in range(3) if w[i]), c=r["c"], psd=r["psd"], marg=r["marg"], Q=r["Q"]))
S2 = pd.DataFrame(rows2); print("\nS2 band-subset table (ratios to BASE):"); print(S2.to_string(index=False))
elig = [t for t in sets if ratios(t, "BLEND_1.0")["c"] > 0.03]; diff = 0; det = {}
for t in elig:
    rr = {b: ratios(t, a) for b, a in singles.items()}; cb = max(rr, key=lambda b: rr[b]["c"]); gb = min(rr, key=lambda b: rr[b]["psd"]); det[t] = (cb, gb); diff += cb != gb
print("costliest band vs largest-psd-gain band per eligible set:", det); print(f"LS6-LOCALISED (differ on >=60% of {len(elig)} eligible sets):", bool(diff >= 0.6 * len(elig)) if elig else None, f"({diff}/{len(elig)})")
# ---------------- S3
W3 = list(itertools.product((0.0, 0.5, 1.0), repeat=3)); wname = lambda w: "BAND_%.1f_%.1f_%.1f" % w
best, bs = None, None
for w in W3:
    cs, gs = [], []
    for t in gset:
        r = ratios(t, wname(w), 0)
        if r is None: continue
        cs.append(r["c"]); gs.append(g_of(t, r) if True else 0)
    if not cs or np.median(cs) > 0.02: continue
    sc = (np.median(gs), -sum(w))
    if bs is None or sc > bs: bs, best = sc, w
print("\nBAND selection (even-index series; max median g s.t. median c<=0.02):", best, bs)
ARMS = {"BAND": [wname(best)] if best else [], "HRAMP": [f"HRAMP_{a}" for a in AL], "QM": [f"QM_{a}" for a in AL], "RESID": [f"RESID_{a}" for a in AL]}
points = {op: {t: [dict(ratios(t, a, 1 if op == "BAND" else None), arm=a) for a in arms] for t in sets} for op, arms in ARMS.items()}
win = {}; WINPTS = {}
for op, d in points.items():
    ws = []
    for t in sets:
        if t not in d: continue
        par = 1 if op == "BAND" else None; hit = None
        for r in d[t]:
            bq = blend_at(t, r["c"], "Q", par)
            if bq is not None and r["Q"] <= bq - 0.03 and (hit is None or r["Q"] - bq < hit[1]): hit = (r, r["Q"] - bq)
        if hit: ws.append(t); WINPTS[(op, t)] = hit[0]
    win[op] = ws; print(f"LS6-OP-WIN {op}: {len(ws)}/{len(sets)} sets beat the blend by >=0.03 Q at equal cost ->", len(ws) >= 8, "| sets:", ws)
tab = []
for op, d in points.items():
    for t in sets:
        for i, r in enumerate(d.get(t, [])): tab.append(dict(set=t, op=op, k=(AL[i] if op != "BAND" else str(best)), c=r["c"], Q=r["Q"], blendQ=blend_at(t, r["c"], "Q", 1 if op == "BAND" else None)))
print("\nS3 points (blendQ = blend curve Q at the same c; None = outside blend range):"); print(pd.DataFrame(tab).to_string(index=False))
# QM-MARG
def pick(arm_fmt, ty):
    ok = [(a, ratios(ty, arm_fmt % a)) for a in AL]; ok = [(a, r) for a, r in ok if r["c"] <= 0.03]; return ok[-1] if ok else None
mg = [t for t in sets if ratios(t, "BLEND_1.0")["marg"] < 0.90]; nq = nb = 0
for t in mg:
    q = pick("QM_%s", t); b = pick("BLEND_%s", t); pm = 1 - ratios(t, "BLEND_1.0")["marg"]
    if q and (1 - q[1]["marg"]) / pm >= 0.5: nq += 1
    if b and (1 - b[1]["marg"]) / pm >= 0.5: nb += 1
print(f"LS6-QM-MARG: QM keeps >=50% marg gain at c<=0.03 on {nq}/{len(mg)} marg-gain sets (blend: {nb}) ->", nq >= 8 and nq >= nb + 3)  # A1: was nb<=2
for t in ("TREND", "RW", "exchange_rate"):
    if t in sets: print(f"LS6-TREND-FIX {t}: RESID any a with Q<1 and c<=0.03:", any(r["Q"] < 1 and r["c"] <= 0.03 for r in points["RESID"][t]), "| blend:", any(r["Q"] < 1 and r["c"] <= 0.03 for r in (ratios(t, f"BLEND_{a}") for a in AL)))
# TEMPORAL
for op, ws in win.items():
    if not ws: continue
    rr = []
    for t in ws:
        r = WINPTS[(op, t)]; par = 1 if op == "BAND" else None; bi, ba = blend_at(t, r["c"], "p_inc", par), blend_at(t, r["c"], "p_ac", par)
        if bi and ba: rr.append((r["p_inc"] / bi, r["p_ac"] / ba))
    if rr: m = np.mean(rr, 0); print(f"LS6-TEMPORAL {op}: mean (P-INC, P-AC) ratio vs blend at matched c = {m.round(3)} -> ok (<=1.10): {bool((m <= 1.10).all())}")
# bootstrap CI (series bootstrap, 300 draws) of Q_op - Q_blend(at equal c) for the best winning point of each winning set
print("\nBootstrap 95% CI of (Q_op - blend Q at equal c) for winning points (negative = op better):")
for (op, t), r in WINPTS.items():
    par = 1 if op == "BAND" else None; n = len(sub(t, "BLEND_0.0", par)); ds = []
    for _ in range(150):
        idx = rng.integers(0, n, n); ro = ratios(t, r["arm"], par, idx); bq = blend_at(t, ro["c"], "Q", par, idx)
        if bq is not None: ds.append(ro["Q"] - bq)
    if ds: print(f"  {op:6s} {t:14s} {r['arm']:18s} diff {np.mean(ds):+.3f}  CI [{np.percentile(ds, 2.5):+.3f}, {np.percentile(ds, 97.5):+.3f}]  (n_valid={len(ds)})")
