# CELL 4 [S1] -- paired per-system tests of the corrector against the free hybrids + oracle-router headroom (cached data only, ~1 min).  Rules in the first cell.
if RUN["S1"]:
    MS = ["D_stsp", "D_H", "kl_rg", "cd_err", "MASE10", "nrmse128", "nrmse512", "vpt"]
    shared = [n for n in names if all(np.isfinite(val(n, a, "D_stsp")) for a in ("acal_ref", "h4_iaaft", "iaaft"))]
    print(f"===== S1-A: corrector vs free arms, paired over the {len(shared)} systems that have all of acal_ref, h4_iaaft, iaaft  (wins = systems where the FIRST-named arm is lower) =====")
    rows = []
    for ref in ("h4_iaaft", "h1_iaaft", "iaaft", "panda"):
        for cor_ in ("acal_ref", "v2_ref"):
            for k in MS:
                w, n_, p, ci, md = paired_tab(ref, cor_, k, shared)       # b = corrector, a = ref : wins counts systems where the CORRECTOR is lower
                rows.append(dict(ref=ref, corrector=cor_, metric=k, corrector_wins=w, n=n_, p=p, med_diff=md, ci_lo=ci[0], ci_hi=ci[1]))
    S1A = pd.DataFrame(rows); print(S1A[S1A.ref == "h4_iaaft"].round(3).to_string(index=False))
    print("\n(rows for the other references are in S1A; shown here: corrector wins vs iaaft / panda on the four distribution metrics)")
    print(S1A[(S1A.ref.isin(["iaaft", "panda"])) & (S1A.metric.isin(["D_stsp", "D_H", "kl_rg", "cd_err"]))].round(3).to_string(index=False))
    dom = {k: int(sum(val(n, "h4_iaaft", k) < val(n, "acal_ref", k) for n in shared)) for k in ("D_stsp", "D_H", "kl_rg", "cd_err")}
    print(f"\nQ1 (pre-stated): h4_iaaft lower than acal_ref on >= 80% of shared systems for EACH of D_stsp, D_H, kl_rg, cd_err ->", dom, "of", len(shared), "=>",
          "SUPPORTED (corrector dominated by the free hybrid)" if all(v >= 0.8 * len(shared) for v in dom.values()) else "NOT SUPPORTED as pre-stated")
    # ---- oracle router headroom ----
    print("\n===== S1-B: oracle per-system best arm (UPPER BOUND, optimistic: picks the minimum of noisy numbers = winner's curse; NOT an achievable score) =====")
    cand_all = ["iaaft", "parrot", "dynamix", "h1_iaaft", "h2_iaaft", "h4_iaaft", "h1_parrot", "acal_ref", "v2_ref", "panda"]
    cand_all = [a for a in cand_all if any(np.isfinite(val(n, a, "D_stsp")) for n in names)]
    copy_arms = {"parrot", "h1_parrot"}
    for label, cand in (("all arms", cand_all), ("without copy arms (parrot, h1_parrot)", [a for a in cand_all if a not in copy_arms])):
        for k in ("D_stsp", "D_H"):
            T_k = tabof(cand, k, shared); best = T_k.min(axis=1); win = T_k.idxmin(axis=1)
            print(f"  [{label}] {k}: median best-of = {best.median():.3f} | h4_iaaft {tabof(['h4_iaaft'], k, shared).iloc[:, 0].median():.3f} | iaaft {tabof(['iaaft'], k, shared).iloc[:, 0].median():.3f} | winners: {win.value_counts().to_dict()}")
    h4 = tabof(["h4_iaaft"], "D_stsp", shared).iloc[:, 0]; nc = [a for a in cand_all if a not in copy_arms]; gap = (h4 - tabof(nc, "D_stsp", shared).min(axis=1))
    print(f"\nQ2 (pre-stated): headroom = median over systems of [h4_iaaft D_stsp - oracle best-of without copy arms] = {gap.median():.2f} nat (>= 1 nat would mean a per-system router has room; < 1 nat: routing among these arms is not worth building)")
    print("per-system gap (nat):", gap.round(2).to_dict())
