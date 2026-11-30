# CELL 6 [C] -- free controls: is the corrector-vs-IAAFT comparison like-for-like?  Our cached IAAFT is MULTICHANNEL (common random phases keep the cross-channel phase relations; marginals exact); the corrector is channel-independent.
# Here: the SAME IAAFT run channel by channel with independent phases (iaaftI), the cached multichannel one re-evaluated with the same estimator (iaaftM), their Panda-prefix versions, and the binning-free SWD for every arm.  No training.  ~10 min.
T4 = 4 * c9.L
if RUN["C"]:
    def iaaft_ctx_rollout_indep(ctx, n_steps, seed=0):
        n, T, D = ctx.shape; nb = int(math.ceil(n_steps / T)); out = np.zeros((n, n_steps, D), np.float32)
        for i in range(n):
            blocks = [np.concatenate([c7.iaaft(ctx[i][:, [c]], 40, seed + 31 * i + b + 1000 * c) for c in range(D)], 1) for b in range(nb)]
            out[i] = np.concatenate(blocks, 0)[:n_steps]
        return out
    def reconstruct(nm, arm):
        """full rollout of an arm; the hybrids are rebuilt from cached parts."""
        S = R1[nm]
        if arm == "h4_iaaft": return np.concatenate([S["arms"]["panda"][:, :T4], S["arms"]["iaaft"][:, :T_ - T4]], 1)
        if arm == "h4_iaaftI": return np.concatenate([S["arms"]["panda"][:, :T4], rollout_of(nm, "iaaftI")[:, :T_ - T4]], 1)
        if arm == "h4_iaaftM": return np.concatenate([S["arms"]["panda"][:, :T4], S["arms"]["iaaft"][:, :T_ - T4]], 1)
        return rollout_of(nm, arm)
    for nm in names:
        S = R1[nm]; t0 = time.time()
        x = rollout_of(nm, "iaaftI")
        if x is None: x = iaaft_ctx_rollout_indep(S["ctx"], T_, seed=0)
        eval_new(nm, "iaaftI", x)
        eval_new(nm, "iaaftM", S["arms"]["iaaft"]); eval_new(nm, "h4_iaaftI", reconstruct(nm, "h4_iaaftI")); eval_new(nm, "h4_iaaftM", reconstruct(nm, "h4_iaaftM"))
        print(f"{nm:28s} {time.time() - t0:4.0f}s  D_stsp multi {val(nm, 'iaaftM', 'D_stsp'):.2f} indep {val(nm, 'iaaftI', 'D_stsp'):.2f} | h4 multi {val(nm, 'h4_iaaftM', 'D_stsp'):.2f} indep {val(nm, 'h4_iaaftI', 'D_stsp'):.2f}", flush=True)
    # ---------------- SWD for every available arm (post hoc from the saved rollouts)
    SWDF = os.path.join(OUT, "swd.pkl"); SWD = pickle.load(open(SWDF, "rb")) if os.path.exists(SWDF) else {}
    def swd_of(nm, arm):
        if (arm, nm) in SWD: return SWD[(arm, nm)]
        x = reconstruct(nm, arm)
        if x is None: return None
        S = R1[nm]; v = np.array([swd(_clean(x[i, -TAIL_:]), S["fut"][i, -TAIL_:]) for i in range(len(S["fut"]))]); SWD[(arm, nm)] = v; return v
    def swd_med(nm, arm):
        v = swd_of(nm, arm); return float(np.nanmedian(v)) if v is not None else np.nan
    for nm in names:
        for a in ("panda", "iaaft", "h4_iaaft", "iaaftI", "iaaftM", "h4_iaaftI", "h4_iaaftM", "ctl_floorA", "ctl_floorB", "nvar", "nvar_noisy", "h4_nvar"): swd_of(nm, a)
    pickle.dump(SWD, open(SWDF, "wb"))
    def paired(a, b, f, nms=None, B=4000):
        """b vs a on f(system, arm): returns (# systems where b is lower, n, median(b-a), bootstrap 95% CI of that median)."""
        d = np.array([f(n, b) - f(n, a) for n in (nms or names)]); d = d[np.isfinite(d)]
        if len(d) == 0: return 0, 0, np.nan, (np.nan, np.nan)
        rng = np.random.default_rng(0); ci = np.percentile([np.median(rng.choice(d, len(d))) for _ in range(B)], [2.5, 97.5]); return int((d < 0).sum()), len(d), float(np.median(d)), (float(ci[0]), float(ci[1]))
    dS = lambda n, a: val(n, a, "D_stsp"); dH = lambda n, a: val(n, a, "D_H"); kL = lambda n, a: val(n, a, "kl_rg"); cD = lambda n, a: val(n, a, "cd_err")
    print("\n===== C: channel-independent vs multichannel IAAFT (b = independent channels; negative diff = independent is LOWER = no handicap) =====")
    for a, b, lab_ in (("iaaftM", "iaaftI", "IAAFT, full 3584-step rollout"), ("h4_iaaftM", "h4_iaaftI", "h4 hybrid (Panda 512 + IAAFT tail)")):
        for k, f in (("D_stsp", dS), ("D_H", dH), ("kl_rg", kL), ("cd_err", cD), ("SWD", swd_med)):
            w, n_, md, ci = paired(a, b, f); print(f"  {lab_:38s} {k:7s}: independent-channel lower on {w}/{n_} systems, median diff {md:+.3f}  CI [{ci[0]:+.3f}, {ci[1]:+.3f}]")
    multi = [n for n in names if R1[n]["D"] > 1]; w, n_, md, ci = paired("h4_iaaftM", "h4_iaaftI", dS, multi)
    print(f"\nC1 reading (pre-stated): channel independence is a real handicap for the state-space metric if independent-channel IAAFT is worse than multichannel IAAFT by >= 1 nat on >= 70% of the {n_} multichannel systems.  Observed (h4, D_stsp): median diff {md:+.2f} nat, independent lower on {w}/{n_} -> "
          + ("HANDICAP SUPPORTED: the corrector-vs-h4_iaaft comparison is not like-for-like; read the cross-channel (mv) arms" if (md >= 1 and (n_ - w) >= 0.7 * n_) else "NOT SUPPORTED: independent channels do not explain h4_iaaft's lead (the corrector's loss is not mainly channel independence)"))
    print("\nSWD medians (lower is better; binning-free):", {a: round(float(np.nanmedian([swd_med(n, a) for n in names])), 3) for a in ("panda", "iaaft", "h4_iaaft", "iaaftI", "h4_iaaftI", "ctl_floorA", "nvar", "nvar_noisy", "h4_nvar")})
