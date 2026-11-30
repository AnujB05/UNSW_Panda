# LS2 analysis: ratios to B (geometric mean over series), series-bootstrap CIs, pre-registered readings. Usage: python ls2_analyze.py [rows.csv]
import sys, numpy as np, pandas as pd
f = sys.argv[1] if len(sys.argv) > 1 else "results_confirm13/ls/ls2_rows.csv"; R = pd.read_csv(f); rng = np.random.default_rng(0)
LOWER = ["mae96", "mae192", "mae336", "mae720", "psd", "marg", "p_inc", "p_abs", "p_ac"]; SC = ["sc_crps", "sc_full_es", "sc_kernel", "sc_vario"]
R["uid"] = R["dataset"] + "|" + R["series"].astype(str)
def gm_ci(r):
    r = np.clip(np.asarray(r, float), 1e-6, 1e6); l = np.log(r); idx = rng.integers(0, len(l), (2000, len(l))); b = np.exp(l[idx].mean(1)); return float(np.exp(l.mean())), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))
def table(ty):
    d = R[R["type"] == ty]; Bs = d[(d.arm == "B") & (d.readout == "single")].set_index("uid"); out = []
    for (arm, ro), g in d.groupby(["arm", "readout"]):
        if arm == "B": continue
        g = g.set_index("uid"); u = g.index.intersection(Bs.index); row = dict(type=ty, arm=arm, readout=ro, n=len(u))
        for m in LOWER:
            if m in g: v, lo, hi = gm_ci(g.loc[u, m].values / (Bs.loc[u, m].values + 1e-9)); row[m] = v; row[m + "_lo"] = lo; row[m + "_hi"] = hi
        for m in SC:
            if m in g and g.loc[u, m].notna().all(): row[m] = float(g.loc[u, m].mean() / Bs.loc[u, m].mean())
        row["spread"] = float(np.clip(g.loc[u, "spread"], 0, 10).mean()); row["spread_B"] = float(np.clip(Bs.loc[u, "spread"], 0, 10).mean())
        if "diversity" in g and g.loc[u, "diversity"].notna().any(): row["diversity"] = float(g.loc[u, "diversity"].mean())
        out.append(row)
    return pd.DataFrame(out)
T = pd.concat([table(t) for t in ("C", "E", "W") if (R["type"] == t).any()]); T.to_csv(f.replace(".csv", "_summary.csv"), index=False)
pd.set_option("display.width", 250, "display.max_columns", 40, "display.float_format", "{:.3f}".format)
cols = ["type", "arm", "readout", "mae96", "mae336", "mae720", "psd", "marg", "spread", "p_inc", "p_abs", "diversity"]; print(T[[c for c in cols if c in T]].sort_values(["type", "arm", "readout"]).to_string(index=False))
# ---- pre-registered readings
def get(ty, arm, ro): r = T[(T.type == ty) & (T.arm == arm) & (T.readout == ro)]; return r.iloc[0] if len(r) else None
def dist_ok(ty, arm):
    s = get(ty, arm, "single"); b = get(ty, "B", "single") if False else None
    if s is None: return None
    ls = abs(np.log(max(s.spread, 1e-6)))
    if ty == "C": return bool(s.marg <= 0.40 and ls <= 0.25)
    lb = abs(np.log(max(s.spread_B, 1e-6))); return bool((s.psd <= 0.8 or ls <= lb - 0.15) and s.marg <= 1.0)
def mae_ok(ty, arm):
    s = get(ty, arm, "median")
    if s is None: return None
    return bool(s.mae720 <= 1.15 and s.mae96 <= 1.05) if ty == "C" else bool(max(s.mae96, s.mae192, s.mae336, s.mae720) <= 1.03)
def vs_proj(ty, arm):
    s, p = get(ty, arm, "single"), get(ty, "P1_ctx", "single"); sm, pm = get(ty, arm, "median"), get(ty, "P1_ctx", "median")
    if s is None or p is None: return None
    worse = max(s[m] / p[m] for m in ("psd", "marg")) > 1.10 or abs(np.log(s.spread)) > abs(np.log(p.spread)) * 1.10 + 0.0 or max(sm[m] / pm[m] for m in ("mae96", "mae192", "mae336", "mae720")) > 1.02
    better = (min(s[m] / p[m] for m in ("psd", "marg")) <= 0.90) or (min(sm[m] / pm[m] for m in ("mae96", "mae192", "mae336", "mae720")) <= 0.97)
    return "WORSE" if worse else ("BETTER" if better else "TIE")
print("\nREADINGS (per arm: type -> DIST / MAE / vs P1_ctx)")
arms = [a for a in sorted(T.arm.unique()) if a.startswith("D")]; passes = {}
for a in arms:
    cells = {ty: (dist_ok(ty, a), mae_ok(ty, a), vs_proj(ty, a)) for ty in ("C", "E", "W") if (T.type == ty).any()}; print(" ", a, cells)
    okt = [ty for ty, c in cells.items() if c[0] and c[1]]; passes[a] = (len(okt), all(c[2] in ("TIE", "BETTER") for c in cells.values()), any(c[2] == "BETTER" for c in cells.values()))
    print(f"    types meeting DIST+MAE: {len(okt)}  proj TIE-or-BETTER on all: {passes[a][1]}  BETTER on >=1: {passes[a][2]}")
print("LS-PASS arms:", [a for a, p in passes.items() if p[0] == 3 and p[1] and p[2]], "| LS-PARTIAL arms:", [a for a, p in passes.items() if p[0] >= 2])
