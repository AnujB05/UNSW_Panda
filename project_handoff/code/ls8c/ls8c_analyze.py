import re, numpy as np, pandas as pd
GM = lambda v: float(np.exp(np.log(np.clip(np.asarray(v, float), 1e-6, 1e6)).mean())); GUARD = 1.10; CAPS = {"C": [0.05, 0.10, 0.15], "E": [0.01], "W": [0.01]}; MAIN = {"C": 0.10, "E": 0.01, "W": 0.01}
R = pd.read_csv("out/ls8c_rows.csv", low_memory=False); R["uid"] = R.dataset.astype(str) + "|" + R.series.astype(str); diag = pd.read_csv("out/ls8c_diag.csv")
IDX = {k: d.set_index("uid") for k, d in R.groupby(["type", "dataset", "arm"])}
def rat(ty, dsets, arm, base="BASE"):
    gs, bs = [], []
    for d in dsets:
        g, b = IDX.get((ty, d, arm)), IDX.get((ty, d, base))
        if g is None or b is None: return None
        u = g.index.intersection(b.index); gs.append(g.loc[u]); bs.append(b.loc[u])
    g, b = pd.concat(gs), pd.concat(bs); r = {m: GM(g[m].values / (b[m].values + 1e-9)) for m in ("mae720", "psd", "marg", "p_inc", "p_ac", "spread")}
    r["Q"] = float(np.sqrt(r["psd"] * r["marg"])); r["c"] = r["mae720"] - 1; r["n"] = len(g); return r
types = [t for t in "CEW" if (R.type == t).any() and (R[(R.type == t)].arm.str.startswith("PROXRI_10")).any()]
ev = {t: sorted(d for d in R[R.type == t].dataset.unique() if not d.startswith("stop_") and d != "conv") for t in types}; st = {t: [f"stop_{t}"] for t in types}
print("=== VALIDITY GATES ===")
valid = True
for t in types:
    s = diag[(diag.type == t) & (diag.kind == "sanity")].val.iloc[0]
    c1, c3, c2 = [diag[(diag.type == t) & (diag.kind == k)].iloc[0] for k in ("conv_s1000", "conv_s3000", "conv_lr02")]
    cr = {k: pd.read_csv(f"out/ls8c_conv_{t}.csv") for k in [0]}[0]; cr["uid"] = cr.series.astype(str)
    def cq(arm):
        g = cr[cr.arm == arm].set_index("uid"); return g
    a, b, c = cq("s1000"), cq("s3000"), cq("lr02"); ba = IDX.get((t, f"stop_{t}", "BASE")).copy(); ba.index = ba.index.str.split("|").str[1]
    def Qc(g):
        u = g.index.intersection(ba.index); psd = GM(g.loc[u, "psd"].values / (ba.loc[u, "psd"].values + 1e-9)); mg = GM(g.loc[u, "marg"].values / (ba.loc[u, "marg"].values + 1e-9)); return np.sqrt(psd * mg), GM(g.loc[u, "mae720"].values / (ba.loc[u, "mae720"].values + 1e-9)) - 1
    (q1, cc1), (q3, cc3), (q2, cc2) = Qc(a), Qc(b), Qc(c); dl = abs(c3["loss"] - c1["loss"]) / abs(c1["loss"])
    ok_c = dl <= 0.02 and abs(q3 - q1) <= 0.02 and abs(cc3 - cc1) <= 0.01 and abs(q2 - q1) <= 0.02
    f = rat(t, ev[t], "PROXR_10.0"); p = rat(t, ev[t], "BLEND8_1.0"); ok_f = f["marg"] <= 1.3 * p["marg"] and f["psd"] <= 1.3 * p["psd"]
    print(f"{t}: sanity {s:.1e} | CONV loss rel {dl:.3f} dQ(3000) {q3 - q1:+.3f} dc {cc3 - cc1:+.3f} dQ(lr.02) {q2 - q1:+.3f} -> {ok_c} | FEAS PROXR l=10 psd {f['psd']:.2f} marg {f['marg']:.2f} vs PROJ psd {p['psd']:.2f} marg {p['marg']:.2f} -> {ok_f}")
    valid &= ok_c and ok_f and s < 1e-9
print("ALL VALID:", valid)
def fam_arms(fam): return sorted({a for a in R.arm.unique() if re.match(rf"{fam}_[\d.]+$", a)}, key=lambda a: float(a.split("_")[1]))
def choose(t, cap, fam):
    best = None
    for a in fam_arms(fam):
        r = rat(t, st[t], a)
        if r is None or r["c"] > cap or r["p_inc"] > GUARD or r["p_ac"] > GUARD: continue
        s = float(a.split("_")[1])
        if best is None or r["Q"] < best[0] - 0.005 or (abs(r["Q"] - best[0]) <= 0.005 and s < best[2]): best = (r["Q"], a, s)
    return None if best is None else best[1]
print("\n=== selection on stop, test on eval ===")
T = {}
for t in types:
    for cap in CAPS[t]:
        for fam in ("BLEND8", "PROXR", "PROXP", "PROXRI"):
            a = choose(t, cap, fam)
            if a is None: print(f"{t} cap {cap} {fam}: no eligible arm"); continue
            rs, rt = rat(t, st[t], a), rat(t, ev[t], a); T[(t, cap, fam)] = (a, rs, rt)
            print(f"{t} cap {cap} {fam:7s} {a:12s} stop c {rs['c']:+.3f} Q {rs['Q']:.3f} | test c {rt['c']:+.3f} Q {rt['Q']:.3f} psd {rt['psd']:.2f} marg {rt['marg']:.2f} P-INC {rt['p_inc']:.2f} P-AC {rt['p_ac']:.2f} spread {rt['spread']:.2f}")
print("\n=== full test frontier (eval ratios to BASE) ===")
for t in types:
    for fam in ("BLEND8", "PROXR", "PROXP", "PROXRI"):
        print(t, fam, " ".join(f"{a.split('_')[1]}:c{rat(t, ev[t], a)['c']:+.3f}/Q{rat(t, ev[t], a)['Q']:.2f}" for a in fam_arms(fam)))
bl = {t: [(rat(t, ev[t], a)["c"], rat(t, ev[t], a)["Q"]) for a in fam_arms("BLEND8")] for t in types}
def below(t, r): return all(q >= r["Q"] + 0.03 for c, q in bl[t] if c <= r["c"])
print("\n=== pre-registered readings ===")
bt, dd = {}, {}
for t in types:
    k = (t, MAIN[t], "PROXR"); b = T.get((t, MAIN[t], "BLEND8"))
    if k in T and b: bt[t] = below(t, T[k][2]); dd[t] = round(T[k][2]["Q"] - b[2]["Q"], 3)
print("PROX-BEATS per type:", bt, "->", sum(bt.values()) >= 2, "| dQ(PROXR - BLEND8) test:", dd)
print("PROX-EQUAL:", all(abs(v) <= 0.03 for v in dd.values()), "| PROX-WORSE:", sum(v > 0.03 for v in dd.values()) >= 2)
ie = {}
for t in types:
    a, b = T.get((t, MAIN[t], "PROXR")), T.get((t, MAIN[t], "PROXP"))
    if a and b: ie[t] = round(a[2]["Q"] - b[2]["Q"], 3)
print("INIT-EFFECT (PROXR Q - PROXP Q; >=0.03 abs flags):", ie)
tg = {}
for t in types:
    a, b = T.get((t, MAIN[t], "PROXR")), T.get((t, MAIN[t], "BLEND8"))
    if a and b: tg[t] = (round(a[2]["p_ac"] / b[2]["p_ac"], 2), round(a[2]["p_inc"] / b[2]["p_inc"], 2))
print("TEMPORAL (PROXR/BLEND8 P-AC, P-INC ratios; OK if <=1.10):", tg)
print("\n=== per-series win fraction + bootstrap of Q difference (PROXR vs BLEND8 at selected points, eval, main cap) ===")
rng = np.random.default_rng(0)
for t in types:
    a, b = T.get((t, MAIN[t], "PROXR")), T.get((t, MAIN[t], "BLEND8"))
    if not (a and b): continue
    ga = pd.concat([IDX[(t, d, a[0])] for d in ev[t]]); gb = pd.concat([IDX[(t, d, b[0])] for d in ev[t]]); u = ga.index.intersection(gb.index)
    d = np.log((ga.loc[u, "marg"] + 1e-9) / (gb.loc[u, "marg"] + 1e-9)).values / 2 + np.log((ga.loc[u, "psd"] + 1e-9) / (gb.loc[u, "psd"] + 1e-9)).values / 2
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]; print(f"{t}: log-Q diff mean {d.mean():+.3f} 95% CI [{np.percentile(bs, 2.5):+.3f}, {np.percentile(bs, 97.5):+.3f}] frac series PROXR better {np.mean(d < 0):.2f} n={len(d)}")
print("\n=== loss-component diagnostics (stop+eval mean at end of optimisation) ===")
for t in types: print(t, diag[(diag.type == t) & diag.kind.str.startswith("PROXR_")][["kind", "lm", "lp", "li", "loss"]].round(3).to_string(index=False))
