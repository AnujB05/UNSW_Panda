# ======================= CELL V3J (phase-source ablation: WHERE does the gap to IAAFT-ctx come from?  no training; ~3 min per dev system; resumable) =======================
# V3H showed: projecting the corrector's 512-blocks onto the context's amplitudes + sorted values (n=1..20 iterations) leaves kl_rg at ~1.7 vs 0.88 for iaaft_ctx.
# CORRECTION to my earlier note: project_rollout is already block-wise (512-step blocks, same reference as iaaft_ctx), so "global vs block-wise" is NOT the difference.
# Remaining differences: (i) the START of the iteration (corrector phases vs random shuffle), (ii) iaaft_ctx uses random-phase init + 40 its, rank step first; (iii) first block untouched.
# Same projection (n=20 or 40, same reference = the real context), different starting blocks:
#   proj_corr   : corrector rollout (anneal + in-loop calibrated) -- from V3H, proj20
#   proj_panda  : raw Panda closed-loop rollout
#   proj_shuf20 / proj_shuf40 : start = random permutation of the context values (standard IAAFT init) -> this machinery should reproduce iaaft (kl ~0.88)
#   proj_real20 : start = the REAL future blocks -> cost of the constraint itself (how bad is "real data forced to the context's spectrum/marginal"?)
# Pre-stated reading (dev only):
#   proj_shuf20 within 15% of iaaft         -> machinery equivalent (else the comparison in V3H was not like for like; stop and fix before reading anything else)
#   proj_corr >= 1.3 x proj_shuf20 on kl_rg -> the corrector's phases are WORSE than random phases for kl_rg (explanation 1)
#   proj_corr ~ proj_shuf20 but both > iaaft -> implementation detail (explanations 2/4), corrector phases not the cause
#   proj_real20 ~ iaaft or worse            -> kl_rg's floor under this constraint is about where iaaft is: the gap to real is the constraint, not the generator
#   proj_panda ~ proj_corr                  -> the corrector adds nothing over Panda inside the constraint
import glob, os, pickle, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
DEV_OUT = globals().get("DEV_OUT", "results_v3dev")
MK = ("kl_rg", "dc_abs", "irrev", "sig_mmd")
def project_src(base, ctx, n_iter, mode="given", T0=512, seed=0):
    out = base.copy(); rng = np.random.default_rng(seed)
    for b in range(base.shape[0]):
        for s in range(T0, base.shape[1] - T0 + 1, T0):
            start = base[b, s:s + T0] if mode == "given" else ctx[b][rng.permutation(T0)]
            out[b, s:s + T0] = iaaft_project(start, ctx[b], n_iter)
    return out
rowsJ = []
for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"proj_{d['stratum']}_{d['name']}.pkl"))]:
    path = os.path.join(DEV_OUT, f"phase_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsJ.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); P = predictors["panda"]
    xa = np.load(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")); H_ = pickle.load(open(os.path.join(DEV_OUT, f"proj_{r['stratum']}_{r['name']}.pkl"), "rb"))
    rp = os.path.join(DEV_OUT, f"roll_panda_{r['name']}.npy")
    if os.path.exists(rp): xp = np.load(rp)
    else: xp = cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H); np.save(rp, xp)
    arms = {"proj_panda": project_src(xp, ctx, 20), "proj_shuf20": project_src(xa, ctx, 20, "shuffle", seed=1),
            "proj_shuf40": project_src(xa, ctx, 40, "shuffle", seed=2), "proj_real20": project_src(fut, ctx, 20)}
    row = dict(system=r["name"])
    for nm, a in arms.items():
        m = c7.all_metrics(a, fut, ctx, os_, r["dt"], r["lam"])
        for kk in MK: row[f"{nm}:{kk}"] = float(np.median(m[kk]))
    for kk in MK: row[f"proj_corr:{kk}"] = H_[f"proj20:{kk}"]; row[f"acal:{kk}"] = H_[f"acal:{kk}"]; row[f"iaaft:{kk}"] = H_[f"iaaft:{kk}"]
    pickle.dump(row, open(path, "wb")); rowsJ.append(row); print(row["system"], {k: round(v, 2) for k, v in row.items() if k.endswith("kl_rg")}, flush=True)
dJ = pd.DataFrame(rowsJ); AJ = ("acal", "proj_corr", "proj_panda", "proj_shuf20", "proj_shuf40", "proj_real20", "iaaft")
print("\nmedians over systems (lower better):")
print(pd.DataFrame({m: {a: dJ[f"{a}:{m}"].median() for a in AJ} for m in MK}).round(3).to_string())
med = lambda a: dJ[f"{a}:kl_rg"].median()
print("kl_rg ratios of medians:  proj_shuf20/iaaft %.2f | proj_shuf40/iaaft %.2f | proj_corr/proj_shuf20 %.2f | proj_panda/proj_corr %.2f | proj_real20/iaaft %.2f" %
      (med("proj_shuf20") / med("iaaft"), med("proj_shuf40") / med("iaaft"), med("proj_corr") / med("proj_shuf20"), med("proj_panda") / med("proj_corr"), med("proj_real20") / med("iaaft")))
print("systems where proj_corr kl_rg < proj_shuf20:", int((dJ["proj_corr:kl_rg"] < dJ["proj_shuf20:kl_rg"]).sum()), "of", len(dJ), "| proj_shuf20 < proj_corr:", int((dJ["proj_shuf20:kl_rg"] < dJ["proj_corr:kl_rg"]).sum()))

# ======================= CELL V3K (hybrid baseline: Panda's first chunk(s), then a context-only IAAFT continuation; no training; ~2-3 min per dev system; resumable) =======================
# The strongest simple competitor to the corrector: use Panda (or the annealed corrector) only for the part where it has pointwise skill, then hand over to the IAAFT-ctx surrogate with a linear cross-fade (W=64 steps).
#   hyb_p128 / hyb_p256 : Panda's raw closed-loop rollout for the first 128 / 256 steps, cross-fade to iaaft_ctx over the next 64
#   hyb_c128            : the annealed+calibrated corrector rollout for the first 128 steps, cross-fade to iaaft_ctx
# Pre-stated rule (dev only):  the corrector (acal) keeps a role on chaotic systems only if it beats the BEST hybrid on kl_rg on >= 7 of 10 systems AND is not worse on first-chunk / 256 / 512 NRMSE (median).
#   hybrid >= acal on kl_rg and NRMSE -> the corrector adds nothing a two-line baseline does not; the chaotic claim becomes the diagnostic one (rollout metrics, surrogate ceiling).
#   acal better                       -> say exactly on which metric and by how much; that is what the corrector adds.
def nrmse_hs(x, f, H):
    sd = f.std(1, keepdims=True) + 1e-9; return float(np.median(np.sqrt((((x[:, :H] - f[:, :H]) / sd) ** 2).mean((1, 2)))))
def crossfade(src, sur, h0, w=64):
    t = np.arange(src.shape[1]); a = np.clip((t - h0) / float(w), 0.0, 1.0)[None, :, None]
    return ((1 - a) * src + a * sur).astype(np.float32)
rowsK = []
for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"proj_{d['stratum']}_{d['name']}.pkl"))]:
    path = os.path.join(DEV_OUT, f"hyb_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsK.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); P = predictors["panda"]
    xa = np.load(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")); rp = os.path.join(DEV_OUT, f"roll_panda_{r['name']}.npy")
    if os.path.exists(rp): xp = np.load(rp)
    else: xp = cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H); np.save(rp, xp)
    sur = c7.iaaft_ctx_rollout(ctx, c9.K * c9.L)
    arms = {"panda": xp, "acal": xa, "iaaft": sur, "hyb_p128": crossfade(xp, sur, 128), "hyb_p256": crossfade(xp, sur, 256), "hyb_c128": crossfade(xa, sur, 128)}
    row = dict(system=r["name"])
    for nm, a in arms.items():
        for H in (128, 256, 512): row[f"{nm}:nrmse{H}"] = nrmse_hs(a, fut, H)
        if nm in ("panda",): continue
        m = c7.all_metrics(a, fut, ctx, os_, r["dt"], r["lam"])
        for kk in MK: row[f"{nm}:{kk}"] = float(np.median(m[kk]))
    pickle.dump(row, open(path, "wb")); rowsK.append(row); print(row["system"], {k: round(v, 2) for k, v in row.items() if k.endswith("kl_rg")}, flush=True)
dK = pd.DataFrame(rowsK); AK = ("acal", "hyb_p128", "hyb_p256", "hyb_c128", "iaaft")
print("\nmedians over systems (lower better):")
print(pd.DataFrame({m: {a: dK[f"{a}:{m}"].median() for a in AK} for m in MK}).round(3).to_string())
print("\nmedian NRMSE over the first H steps (1.0 = predict the context mean):")
print(pd.DataFrame({f"H={H}": {a: dK[f"{a}:nrmse{H}"].median() for a in ("panda",) + AK} for H in (128, 256, 512)}).round(3).to_string())
for h in ("hyb_p128", "hyb_p256", "hyb_c128"):
    print(f"kl_rg  acal < {h}: {int((dK['acal:kl_rg'] < dK[h + ':kl_rg']).sum())}/{len(dK)} systems | {h} < acal: {int((dK[h + ':kl_rg'] < dK['acal:kl_rg']).sum())}/{len(dK)} | {h} < iaaft: {int((dK[h + ':kl_rg'] < dK['iaaft:kl_rg']).sum())}/{len(dK)}")
