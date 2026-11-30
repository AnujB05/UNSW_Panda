# CELL 12 [CACHED CHECKS] -- no training, no model calls; paste AFTER the cell that defines the accessors (cell 3). ~1-2 min.
# Pre-stated rules (plan doc claude/Corrector-v4-redesign-plan-2026-11-21.md):
#  C1 ceiling: if > 30% of series of the corrector/hybrid arms have D_stsp > 10.5, the D_stsp ceiling (~11.7, inferred) hides differences and D_stsp comparisons among those arms are not trusted.
#  C2 router: headroom (h4_iaaft D_stsp minus oracle best-of incl. NVAR arms, no copy arms) < 1 nat -> no router/gate is built. >= 1 nat -> a per-series gate rule must be fixed BEFORE it is evaluated.
#  C3 do-no-harm (pointwise): an arm 'does no harm' vs raw Panda at horizon h if its normalised MSE ratio (arm / panda, median over series, per system) <= 1.05 on >= 70% of systems, for EACH h in {96,192,336,720}.
#      Also reported against 'hold' (repeat last value) because it is the pointwise floor. Arms without stored rollouts are skipped, not imputed.
HZ = (96, 192, 336, 720)
print("===== C1: fraction of series with D_stsp > 10.5 (ceiling ~11.7 is inferred, not verified) =====")
c1 = {}
for a in ("panda", "iaaft", "parrot", "h1_iaaft", "h4_iaaft", "acal_ref", "v2_ref", "nvar", "nvar_noisy", "h4_nvar"):
    xs = [per_of(n, a)["D_stsp"] for n in names if per_of(n, a) is not None and "D_stsp" in per_of(n, a)]
    if xs: v = np.concatenate([np.ravel(x) for x in xs]); v = v[np.isfinite(v)]; c1[a] = (float((v > 10.5).mean()), len(v), float(np.median(v)))
print(pd.DataFrame(c1, index=["frac>10.5", "n_series", "median"]).T.round(3).to_string())
for a in ("acal_ref", "v2_ref", "h4_iaaft"):
    if a in c1: print(f"C1 {a}: {'CEILING MAY HIDE DIFFERENCES' if c1[a][0] > 0.30 else 'ceiling not binding'} ({c1[a][0]:.0%} above 10.5)")

print("\n===== C2: oracle best-of including NVAR arms (UPPER BOUND, winner's curse; no copy arms) =====")
cand = [a for a in ("iaaft", "dynamix", "h1_iaaft", "h2_iaaft", "h4_iaaft", "acal_ref", "v2_ref", "nvar", "nvar_noisy", "h4_nvar", "panda") if any(np.isfinite(val(n, a, "D_stsp")) for n in names)]
sh2 = [n for n in names if all(np.isfinite(val(n, a, "D_stsp")) for a in ("h4_iaaft", "iaaft"))]
for lab, cs in (("with NVAR arms", cand), ("without NVAR arms", [a for a in cand if "nvar" not in a])):
    for k in ("D_stsp", "D_H"):
        Tk = tabof(cs, k, sh2); print(f"  [{lab}] {k}: median best-of {Tk.min(axis=1).median():.3f} | h4_iaaft {tabof(['h4_iaaft'], k, sh2).iloc[:,0].median():.3f} | winners {Tk.idxmin(axis=1).value_counts().to_dict()}")
gap = tabof(["h4_iaaft"], "D_stsp", sh2).iloc[:, 0] - tabof(cand, "D_stsp", sh2).min(axis=1)
print(f"C2 headroom incl. NVAR = {gap.median():.2f} nat over {len(sh2)} systems ->", "ROUTER HAS ROOM: fix a gate rule before evaluating" if gap.median() >= 1 else "< 1 nat: do not build a router/gate")
print("per-system gap:", gap.round(2).to_dict())

print("\n===== C3: pointwise do-no-harm. normalised MSE and MAE (per channel scaled by context variance / sd) =====")
def pw(nm, arm):
    x = rollout_of(nm, arm)
    if x is None: return None
    S = R1[nm]; sd = S["ctx"].std(1, keepdims=True) + 1e-6; fut = S["fut"]; x = _clean(x); o = {}
    for h in HZ:
        e = (x[:, :h] - fut[:, :h]) / sd; o[f"mse{h}"] = np.mean(e ** 2, (1, 2)); o[f"mae{h}"] = np.mean(np.abs(e), (1, 2))
    return o
PW = {(n, a): pw(n, a) for n in names for a in ("panda", "hold", "parrot", "iaaft", "h1_iaaft", "h4_iaaft", "acal_ref", "v2_ref", "nvar", "nvar_noisy", "h4_nvar")}
arms3 = [a for a in ("hold", "parrot", "iaaft", "h1_iaaft", "h4_iaaft", "acal_ref", "v2_ref", "nvar", "nvar_noisy", "h4_nvar") if any(PW[(n, a)] is not None for n in names)]
rows = []
for a in arms3:
    for ref in ("panda", "hold"):
        if a == ref: continue
        for h in HZ:
            for m in ("mse", "mae"):
                r = [np.median(PW[(n, a)][f"{m}{h}"]) / (np.median(PW[(n, ref)][f"{m}{h}"]) + 1e-12) for n in names if PW[(n, a)] is not None and PW[(n, ref)] is not None]
                if r: rows.append(dict(arm=a, vs=ref, h=h, metric=m, med_ratio=float(np.median(r)), frac_le_1_05=float(np.mean(np.array(r) <= 1.05)), n_sys=len(r)))
C3 = pd.DataFrame(rows)
print(C3[(C3.vs == "panda") & (C3.metric == "mse")].pivot(index="arm", columns="h", values="med_ratio").round(2).to_string())
print("\nfraction of systems with MSE ratio vs panda <= 1.05 (do-no-harm needs >= 0.70 at EVERY h):")
print(C3[(C3.vs == "panda") & (C3.metric == "mse")].pivot(index="arm", columns="h", values="frac_le_1_05").round(2).to_string())
print("\nMSE ratio vs hold (<1 means better than repeating the last value):")
print(C3[(C3.vs == "hold") & (C3.metric == "mse")].pivot(index="arm", columns="h", values="med_ratio").round(2).to_string())
ok = C3[(C3.vs == "panda") & (C3.metric == "mse")].groupby("arm").frac_le_1_05.min()
for a, v in ok.items(): print(f"C3 {a}: {'does no harm vs panda' if v >= 0.7 else 'HARMS pointwise accuracy vs panda'} (min over h of fraction = {v:.2f})")
print("\nNote: raw Panda rollouts here are closed-loop 3,584-step chains; if the corrector is only meant to be judged at short h, read h=96 and 192 only.")
