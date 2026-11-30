import sys, re, numpy as np, pandas as pd, itertools
GM = lambda v: float(np.exp(np.log(np.clip(np.asarray(v, float), 1e-6, 1e6)).mean()))
def load(f):
    R = pd.read_csv(f, low_memory=False); R["uid"] = R.dataset.astype(str) + "|" + R.series.astype(str); return R
def rat(R, ty, arm, dsets=None, base="BASE"):
    g = R[(R.type == ty) & (R.arm == arm)]; b = R[(R.type == ty) & (R.arm == base)]
    if dsets is not None: g, b = g[g.dataset.isin(dsets)], b[b.dataset.isin(dsets)]
    g, b = g.set_index("uid"), b.set_index("uid"); u = g.index.intersection(b.index)
    if len(u) == 0: return None
    r = {m: GM(g.loc[u, m].values / (b.loc[u, m].values + 1e-9)) for m in ("mae720", "psd", "marg", "p_inc", "p_ac")}; r["Q"] = float(np.sqrt(r["psd"] * r["marg"])); r["c"] = r["mae720"] - 1; return r
A = load("out/ls8b_A_rows.csv")
print("=== PART A ===")
REF = {"C": (0.251, 0.096, 0.339, 0.130), "E": (0.127, -0.089, 0.463, 0.043), "W": (0.219, -0.165, 0.868, 0.027)}
for ty in "CEW":
    q = lambda code: rat(A, ty, f"A_{code}")
    ctx, allo, alld = q("000a"), q("111c"), q("111d"); ref = REF[ty]
    rep = abs(allo["Q"] - ref[0]) <= 0.02 and abs(allo["c"] - ref[1]) <= 0.01 and abs(ctx["Q"] - ref[2]) <= 0.02 and abs(ctx["c"] - ref[3]) <= 0.01
    dQ = ctx["Q"] - allo["Q"]; dc = ctx["c"] - allo["c"]; print(f"\n{ty}: ctx Q {ctx['Q']:.3f} c {ctx['c']:+.3f} | all-oracle-exact Q {allo['Q']:.3f} c {allo['c']:+.3f} | all-oracle-smooth Q {alld['Q']:.3f} c {alld['c']:+.3f} | A-REPLICATE {rep}")
    gains = {}
    for name, code in (("L", "100c"[:0] or "1000"), ("S", "0100"), ("M", "0010"), ("P", "0000")):
        pass
    single = {"L": "100a", "S": "010a", "M": "001a", "P": "000c"}
    for f, code in single.items():
        r = q(code); gq = ctx["Q"] - r["Q"]; gc = ctx["c"] - r["c"]; carries = gq >= 0.5 * dQ and (dc < 0.02 or gc >= 0.5 * dc); gains[f] = gq
        print(f"  single oracle {f}: Q {r['Q']:.3f} (gain {gq:+.3f} = {100 * gq / dQ:+.0f}% of all) c {r['c']:+.3f} (gain {gc:+.3f}; all-oracle c gain {dc:+.3f}) carries={carries}")
    pairs = {"LS": "110a", "LM": "101a", "SM": "011a", "LSM": "111a"}
    for f, code in pairs.items():
        r = q(code); print(f"  oracle {f} (ctx spectrum): Q {r['Q']:.3f} ({100 * (ctx['Q'] - r['Q']) / dQ:.0f}% of all) c {r['c']:+.3f}")
    inter = abs(dQ - sum(gains.values())) / dQ; print(f"  A-INTERACTION: |total - sum singles|/total = {inter:.2f} flagged={inter > 0.3}")
    cs, os_ = q("000b"), q("111d"); print(f"  A-SMOOTH: ctx-smooth Q {cs['Q']:.3f} vs ctx-exact {ctx['Q']:.3f} (diff {cs['Q'] - ctx['Q']:+.3f}, matters={abs(cs['Q'] - ctx['Q']) >= 0.03}); oracle-smooth recovers {100 * (ctx['Q'] - alld['Q']) / dQ:.0f}% of oracle-exact gain (population-level if >=80%)")
    for a in ("AP_trueamp_Rphase", "AP_Ramp_truephase"): r = rat(A, ty, a); print(f"  {a}: c {r['c']:+.3f} Q {r['Q']:.3f} psd {r['psd']:.2f} marg {r['marg']:.2f}")
print("\n=== PART C (types with gated components) ===")
C = load("out/ls8b_C_rows.csv"); GUARD = 1.10; CAPS = {"C": [0.05, 0.10, 0.15], "E": [0.01], "W": [0.01]}
for ty in "CEW":
    fams = sorted({re.match(r"(PRED_\w+|BLEND8)_[\d.]+$", a).group(1) for a in C[C.type == ty].arm.unique() if re.match(r"(PRED_\w+|BLEND8)_[\d.]+$", a)})
    if not [f for f in fams if f.startswith("PRED")]: print(f"{ty}: NO-PREDICTABLE-COMPONENT (no PRED arms; gate failed for every component)"); continue
    st = f"stop_{ty}"
    for cap in CAPS[ty]:
        out = {}
        for fam in fams:
            best = None
            for a in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0):
                r = rat(C, ty, f"{fam}_{a}", [st])
                if r and r["c"] <= cap and r["p_inc"] <= GUARD and r["p_ac"] <= GUARD and (best is None or r["Q"] < best[0] - 0.005): best = (r["Q"], a)
            if best is None: out[fam] = None; continue
            rt = rat(C, ty, f"{fam}_{best[1]}", [d for d in C[C.type == ty].dataset.unique() if not d.startswith("stop_")]); out[fam] = (best[1], best[0], rt)
        print(f"\n{ty} cap {cap}:")
        for fam, v in out.items():
            print(f"  {fam:10s}", "no eligible alpha" if v is None else f"alpha {v[0]} stop Q {v[1]:.3f} | test c {v[2]['c']:+.3f} Q {v[2]['Q']:.3f} psd {v[2]['psd']:.2f} marg {v[2]['marg']:.2f} P-INC {v[2]['p_inc']:.2f} P-AC {v[2]['p_ac']:.2f}")
        bl = out.get("BLEND8")
        for fam, v in out.items():
            if fam != "BLEND8" and v and bl: print(f"  C-BEATS check {fam}: dQ(test) = {v[2]['Q'] - bl[2]['Q']:+.3f} (needs <= -0.03), c {v[2]['c']:+.3f} vs cap+0.01 {cap + 0.01:.2f}; P-AC ratio vs blend {v[2]['p_ac'] / bl[2]['p_ac']:.2f}, P-INC ratio {v[2]['p_inc'] / bl[2]['p_inc']:.2f}")
    # recovery at a=1 vs oracle
    ev = [d for d in C[C.type == ty].dataset.unique() if not d.startswith("stop_")]; r0 = rat(C, ty, "BLEND8_1.0", ev); ro = rat(A, ty, "A_111c")
    for fam in fams:
        if fam.startswith("PRED"):
            rp = rat(C, ty, f"{fam}_1.0", ev); gap = r0["Q"] - ro["Q"]; print(f"  recovery {fam} at a=1: Q {rp['Q']:.3f} vs ctx {r0['Q']:.3f} vs all-oracle {ro['Q']:.3f}; rho = {(r0['Q'] - rp['Q']) / gap:.3f} (reported if gap >= 0.05: {gap >= 0.05}); c {rp['c']:+.3f}")
