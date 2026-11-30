import sys, numpy as np, pandas as pd
R = pd.read_csv(sys.argv[1]); rng = np.random.default_rng(0)
def gm(r):
    r = np.clip(np.asarray(r, float), 1e-6, 1e6); l = np.log(r); idx = rng.integers(0, len(l), (2000, len(l))); b = np.exp(l[idx].mean(1)); return float(np.exp(l.mean())), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))
MET = ["mae720", "psd", "marg", "p_inc", "p_abs"]; out = []
for ds in R.dataset.unique():
    d = R[R.dataset == ds]; P = d[d.arm == "Panda"].set_index("series")
    for arm in ("P1_ctx", "P1_c256", "H3_IAAFT"):
        g = d[d.arm == arm].set_index("series").loc[P.index]; row = dict(dataset=ds, arm=arm, n=len(P))
        for m in MET: v, lo, hi = gm(g[m].values / (P[m].values + 1e-9)); row[m] = v; row[m + "_lo"] = lo; row[m + "_hi"] = hi
        row["spread"] = float(np.clip(g.spread, 0, 10).mean()); row["spread_P"] = float(np.clip(P.spread, 0, 10).mean()); out.append(row)
T = pd.DataFrame(out); T.to_csv("ls4a_summary.csv", index=False)
def verdict(r):
    gain = (r.psd <= 0.90 and r.psd_hi < 1.0) or (r.marg <= 0.90 and r.marg_hi < 1.0); noharm = r.mae720 <= 1.05; harm = (r.psd >= 1.10 and r.psd_lo > 1.0) or (r.marg >= 1.10 and r.marg_lo > 1.0)
    return "WORKS" if gain and noharm else "TRADEOFF" if gain else "HARMS" if (harm or not noharm) else "NEUTRAL"
pd.set_option("display.width", 250, "display.float_format", "{:.3f}".format)
p = T[T.arm == "P1_ctx"].copy(); p["verdict"] = p.apply(verdict, axis=1)
print(p[["dataset", "n", "mae720", "psd", "marg", "p_inc", "p_abs", "spread", "spread_P", "verdict"]].to_string(index=False))
print(T[T.arm == "P1_c256"][["dataset", "mae720", "psd", "marg", "spread"]].to_string(index=False)); print(T[T.arm == "H3_IAAFT"][["dataset", "mae720", "psd", "marg", "spread"]].to_string(index=False))
real = ["exchange_rate", "solar_AL", "electricity", "traffic"]; v = dict(zip(p.dataset, p.verdict))
print("PROJ-GENERAL:", all(v[x] in ("WORKS", "TRADEOFF") for x in real + ["STATSEAS", "SPIKY"]), "| NONSTAT-FAIL:", sum(v[x] in ("HARMS",) or False for x in ("RW", "TREND", "REGIME")) >= 2)
c = T[T.arm == "P1_c256"].set_index("dataset"); x = p.set_index("dataset"); n = 0
for ds in ("RW", "TREND", "REGIME", "CHPER"):
    better = c.loc[ds, "mae720"] < x.loc[ds, "mae720"] and c.loc[ds, "psd"] <= x.loc[ds, "psd"] * 1.03 and c.loc[ds, "marg"] <= x.loc[ds, "marg"] * 1.03; n += better; print(" c256 better than ctx on", ds, better)
print("PROJ-C256:", n >= 2)
