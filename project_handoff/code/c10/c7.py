# CELL 7 -- readout. Part A = P0a estimator validity gate; part B = P0b baseline table, pairwise tests, E1/E2 checks, bar.  Rules are in the first cell.
from scipy.stats import wilcoxon
KEYM = ["D_stsp", "D_H", "kl_rg", "cd_err"]
def med(p, a, k): return float(np.nanmedian(p[a][k])) if a in p else np.nan
# ---------------- A. estimator validity (controls only) ----------------
print("===== P0a: do the shared estimators separate a structure-free control from a real trajectory? (n systems =", len(P0), ") =====")
rowsA = []
for k in KEYM + ["dc_abs", "psd_hel2"]:
    fl = np.array([med(s["per"], "ctl_floorA", k) for s in P0]); fb = np.array([med(s["per"], "ctl_floorB", k) for s in P0])
    ga = np.array([med(s["per"], "ctl_gauss_cov", k) for s in P0]); ia = np.array([med(s["per"], "ctl_iaaft_real", k) for s in P0]); fm = (fl + fb) / 2
    rowsA.append(dict(metric=k, floor=np.nanmedian(fm), floor_noise=np.nanmedian(np.abs(fl - fb)), iaaft_real=np.nanmedian(ia), gauss_cov=np.nanmedian(ga),
                      gauss_resolves=int(np.nansum(ga >= 2 * fm)), iaaft_gt_floor=int(np.nansum(ia > fm)), n=int(np.isfinite(ga).sum())))
A = pd.DataFrame(rowsA).set_index("metric"); print(A.round(3).to_string())
gate = {k: A.loc[k, "gauss_resolves"] >= 0.8 * A.loc[k, "n"] for k in KEYM}
print("\nP0a gate (gauss_cov >= 2x floor on >= 80% of systems):", {k: bool(v) for k, v in gate.items()}, "->", "PASS" if all(gate.values()) else "FAIL for: " + str([k for k, v in gate.items() if not v]) + " (do not use those metrics downstream)")
print("(dc_abs and psd_hel2 are shown for reference only; V3W found dc saturating)")
# ---------------- B. baselines ----------------
def arm_group(a): return "iaaft" if a.startswith("iaaft_s") else a
arms_all = sorted({a for s in P0 for a in s["per"] if not a.startswith("ctl_")}, key=lambda a: (arm_group(a), a))
groups = sorted({arm_group(a) for a in arms_all})
def sysval(s, g, k):               # per-system median over series, averaged over seeds for seeded arms
    v = [med(s["per"], a, k) for a in arms_all if arm_group(a) == g]; return float(np.nanmean(v)) if v else np.nan
METS = ["D_stsp", "D_H", "kl_rg", "cd_err", "lyap_err", "MASE10", "nrmse128", "nrmse512", "vpt", "smape128", "stdr", "dc_abs", "irrev", "copy"]
pres = pd.DataFrame({g: [any(a in s["per"] and arm_group(a) == g for a in arms_all) for s in P0] for g in groups}, index=[s["name"] for s in P0])   # arm was run on this system
tab = {k: pd.DataFrame({g: [sysval(s, g, k) for s in P0] for g in groups}, index=[s["name"] for s in P0]) for k in METS}
nan_ct = {g: int(sum((np.isnan(tab[k][g]) & pres[g]).sum() for k in KEYM[:3])) for g in groups}      # FAILED = arm present, metric NaN
for k in METS:                                                                                           # impute failures only; absent arms stay NaN and drop out of medians and tests
    worst = tab[k].max(axis=1, skipna=True); tab[k] = tab[k].where(~(tab[k].isna() & pres), tab[k].apply(lambda col: worst, axis=0))
print("\n===== P0b: median over the systems where the arm was run (n per arm below); lower is better except vpt, copy, stdr~1 =====")
print(pd.DataFrame({k: tab[k].median() for k in METS}).assign(n_sys=pres.sum()).round(3).to_string()); print("FAILED (present but NaN) D_stsp/D_H/kl_rg entries imputed with the worst value in that system:", nan_ct)
# floor-adjusted columns: EXPLORATORY (defined after seeing P0a: the floor varies 0.5-9 across systems), same recipe for every arm
fl_sys = {k: np.array([(med(s["per"], "ctl_floorA", k) + med(s["per"], "ctl_floorB", k)) / 2 for s in P0]) for k in KEYM}
ex = {k: tab[k].sub(fl_sys[k], axis=0) for k in KEYM}
ctl = pd.DataFrame({"floor": fl_sys["D_stsp"], "iaaft_real": [med(s["per"], "ctl_iaaft_real", "D_stsp") for s in P0], "gauss_cov": [med(s["per"], "ctl_gauss_cov", "D_stsp") for s in P0]}, index=pres.index)
print("\nEXPLORATORY floor-adjusted medians (metric minus the system's own floor; 0 = as close to a second real trajectory as another real trajectory is):")
print(pd.DataFrame({k: ex[k].median() for k in KEYM}).round(3).to_string())
print("\nP0a detail: systems where gauss_cov < 2 x floor:", {k: [s["name"] for s, f, g_ in zip(P0, fl_sys[k], [med(s["per"], "ctl_gauss_cov", k) for s in P0]) if not g_ >= 2 * f] for k in KEYM})
print("\nper-system D_stsp (arms) with the controls:"); print(pd.concat([ctl, tab["D_stsp"]], axis=1).round(2).to_string())
def paired(a, b, k, B=2000, seed=0):
    d = (tab[k][b] - tab[k][a]).values; d = d[np.isfinite(d)]    # only systems where both arms were run
    try: p = wilcoxon(d).pvalue if len(d) >= 6 and np.any(d != 0) else np.nan
    except Exception: p = np.nan
    rng = np.random.default_rng(seed); ci = np.percentile([np.median(rng.choice(d, len(d))) for _ in range(B)], [2.5, 97.5]) if len(d) else (np.nan, np.nan)
    return int((d < 0).sum()), len(d), p, ci
print("\nB beats A (wins = systems where B's value is lower), paired Wilcoxon p, bootstrap 95% CI of median(B - A):")
for k in ("D_stsp", "D_H", "kl_rg", "MASE10"):
    for a, b in (("panda", "iaaft"), ("panda", "parrot"), ("iaaft", "dynamix"), ("iaaft", "knn"), ("panda", "dynamix"), ("panda", "v2_ref")):
        if a in groups and b in groups:
            w, n_, p, ci = paired(a, b, k); print(f"  {k:7s} {b:8s} vs {a:6s}: wins {w:2d}/{n_:2d}  p={p:.3f}  CI [{ci[0]:+.3f}, {ci[1]:+.3f}]")
# ---------------- expectations and bar ----------------
nsys = len(P0)
if "iaaft" in groups and "panda" in groups:
    e1 = {k: int((tab[k]["iaaft"] < tab[k]["panda"]).sum()) for k in ("kl_rg", "D_stsp")}
    print(f"\nE1 (iaaft beats panda on >= 70% of systems): kl_rg {e1['kl_rg']}/{nsys}, D_stsp {e1['D_stsp']}/{nsys} ->", "HOLDS" if all(v >= 0.7 * nsys for v in e1.values()) else "VIOLATED: check estimators before interpreting")
cand = [g for g in groups if g in tab["MASE10"].columns]
if "panda" in cand:
    best_mase = tab["MASE10"][cand].idxmin(axis=1); e2 = int((best_mase == "panda").sum())
    print(f"E2 (panda has the best MASE10 on >= 60% of systems): {e2}/{nsys} ->", "HOLDS" if e2 >= 0.6 * nsys else "VIOLATED: check estimators / who wins instead: " + str(best_mase.value_counts().to_dict()))
usable = [k for k in ("D_stsp", "D_H", "kl_rg") if gate.get(k, True)]
nonref = [g for g in groups if g not in ("panda", "v2_ref", "acal_ref")]
def medrank(tabs, keys): return pd.concat([tabs[k][nonref].rank(axis=1) for k in keys]).groupby(level=0).mean().mean()
print("\nBAR by the PRE-STATED rule (gate-passing metrics only):", usable, "->", medrank(tab, usable).sort_values().round(2).to_dict() if usable else "n/a",
      "\n  caution: D_H alone is blind to nonlinear structure (iaaft_real scores below the floor on it), so this bar is not informative when D_H is the only usable metric")
print("EXPLORATORY bar (floor-adjusted D_stsp, kl_rg and D_H; NOT pre-stated):", medrank({**tab, "D_stsp": ex["D_stsp"], "kl_rg": ex["kl_rg"]}, ["D_stsp", "D_H", "kl_rg"]).sort_values().round(2).to_dict(), "| floor noise:", A.loc[["D_stsp", "D_H", "kl_rg"], "floor_noise"].round(3).to_dict())
