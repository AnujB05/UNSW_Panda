# CELL 10 -- Panda-prefix hybrids on the standard metrics (rules in the markdown cell).  Resumable per system.
HK = (1, 2, 4)
def make_hybrids(S):
    P, I = S["arms"]["panda"], S["arms"]["iaaft"]; out = {}
    for k in HK: n0 = k * c9.L; out[f"h{k}_iaaft"] = np.concatenate([P[:, :n0], I[:, :T_ - n0]], 1)
    out["h1_parrot"] = _clean(lh.handoff(S["ctx"], P[:, :c9.L], T_, "parrot", E=48))
    return out
def splice_jump(x, n0):
    d = np.abs(np.diff(x, axis=0)).mean(1); return float(d[n0 - 1] / (np.median(d) + 1e-12))
HY = {}
for nm, S in R1.items():
    path = os.path.join(P1D, f"hyb_{nm}.pkl")
    if os.path.exists(path): HY[nm] = pickle.load(open(path, "rb")); continue
    t0 = time.time(); os_ = c7.OneStep(S["judge"]); fut = S["fut"]; refs = []
    for i in range(len(fut)): cd, rad = corr_dim(fut[i, -TAIL_:]); refs.append((rad, cd))
    H = make_hybrids(S); per = {a: eval_arm(x, fut, S["ctx"], os_, S["dt"], S["lam"], refs) for a, x in H.items()}
    sj = {a: float(np.median([splice_jump(x[i], (int(a[1]) * c9.L)) for i in range(len(fut))])) for a, x in H.items()}
    HY[nm] = dict(per=per, sj=sj); pickle.dump(HY[nm], open(path, "wb")); print(f"{nm:28s} {time.time() - t0:4.0f}s  D_stsp " + " ".join(f"{a}:{np.nanmedian(p['D_stsp']):.2f}" for a, p in per.items()), flush=True)
names = [s["name"] for s in P0 if s["name"] in HY]; HA = list(next(iter(HY.values()))["per"]); cols = ["panda", "iaaft"] + HA
def hval(nm, a, k):
    if a in ("panda", "iaaft"): return sysval(next(s for s in P0 if s["name"] == nm), a, k)
    return float(np.nanmedian(HY[nm]["per"][a][k]))
MH = ["D_stsp", "D_H", "kl_rg", "cd_err", "MASE10", "nrmse128", "nrmse512", "vpt", "stdr", "copy"]
tabH = {k: pd.DataFrame({a: [hval(nm, a, k) for nm in names] for a in cols}, index=names) for k in MH}
print(f"\n===== P1-C: hybrids vs Panda and IAAFT (median over {len(names)} systems; lower is better except vpt, stdr~1, copy) =====")
print(pd.DataFrame({k: tabH[k].median() for k in MH}).round(3).to_string())
print("splice jump (|step at the splice| / median |step|), median over systems:", {a: round(float(np.median([HY[nm]['sj'][a] for nm in names])), 2) for a in HA})
def wins(a, b, k):                                           # b lower than a
    d = (tabH[k][b] - tabH[k][a]).values; d = d[np.isfinite(d)]; return int((d < 0).sum()), len(d), float(np.median(d)) if len(d) else np.nan
print("\nwins (hybrid lower than the reference) / n and median paired difference:")
for k in ("D_stsp", "D_H", "kl_rg", "cd_err", "nrmse512"):
    for ref in ("panda", "iaaft"):
        print(f"  {k:8s} vs {ref:5s}: " + "  ".join(f"{a}: {w}/{n_} ({m:+.2f})" for a in HA for (w, n_, m) in [wins(ref, a, k)]))
print("\nC1 / C2 readings:")
for a in [x for x in HA if x.endswith("_iaaft")]:
    wd, nd, _ = wins("panda", a, "D_stsp"); wk, nk, _ = wins("panda", a, "kl_rg"); md, mk, mv = tabH["D_stsp"][a].median(), tabH["kl_rg"][a].median(), tabH["vpt"][a].median()
    ok = (wd >= 0.7 * nd) and (wk >= 0.7 * nk) and (md <= tabH["D_stsp"]["iaaft"].median() + 0.5) and (mk <= 1.25 * tabH["kl_rg"]["iaaft"].median()) and (mv >= 0.9 * tabH["vpt"]["panda"].median())
    print(f"  C1 {a}: {'PASS' if ok else 'fail'}  (beats panda D_stsp {wd}/{nd}, kl_rg {wk}/{nk}; D_stsp {md:.2f} vs iaaft {tabH['D_stsp']['iaaft'].median():.2f}; kl_rg {mk:.2f} vs {tabH['kl_rg']['iaaft'].median():.2f}; vpt {mv:.1f} vs panda {tabH['vpt']['panda'].median():.1f})")
if "h1_iaaft" in HA and "h4_iaaft" in HA:
    dd = tabH["D_stsp"]["h4_iaaft"].median() - tabH["D_stsp"]["h1_iaaft"].median(); print(f"  C2 prefix cost: median D_stsp h4 - h1 = {dd:+.2f} nat ->", "SUPPORTED (>1 nat: a gating rule is needed)" if dd > 1 else "not supported")
