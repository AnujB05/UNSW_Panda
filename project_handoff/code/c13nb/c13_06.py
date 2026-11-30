# CELL 6 [R] -- closed-loop ROLLOUTS of the v4 models (28 chunks of 128 on the dev systems) and the standard distribution metrics (the same estimators as every earlier arm).  NO calibration wrapper, NO sigma0 trick: the model is sampled once per chunk from its own conditional distribution and the sample is appended to the context.
#   <model>_h4   : Panda's first 4 cached chunks, then the model continues (like-for-like with h4_iaaft; forecast input for the tail = ridge-AR(16) of the running context for forecast-conditioned models)
#   <model>_roll0: the model from the context alone (no Panda prefix; forecast = ridge-AR)
#   L2ch_h4cal   : DIAGNOSTIC ONLY -- the same as L2ch_h4 with the old in-loop quantile calibration wrapper (shows how much the wrapper alone would add; not a method)
# Known limitation (not solved here): chaining one-chunk-ahead samples is trained only on true histories (exposure bias; scheduled sampling is inconsistent -- Huszar 2015), so long-rollout quality is NOT guaranteed by the one-chunk training objective.
if RUN["R"]:
    def ar_predict(traj):
        B, T, D = traj.shape; h = np.concatenate([traj[:, -512:, c] for c in range(D)], 0).astype(np.float32); f = v4.fc_ar(h); return np.stack([f[c * B:(c + 1) * B] for c in range(D)], 2).astype(np.float32)
    def v4_hook(m, use_fc, seed0=100):
        def f(fl, hist, k):
            B, Lc, D = fl.shape; h = np.concatenate([hist[:, :, c] for c in range(D)], 0).astype(np.float32); fv = np.concatenate([fl[:, :, c] for c in range(D)], 0).astype(np.float32) if use_fc else None
            s = m.sample(h, fv, n=1, seed=seed0 + k)[0]; return s.reshape(D, B, Lc).transpose(1, 2, 0).astype(np.float32)
        return f
    def calibrated13(base_hook, ctx, burn=2):                                    # = the old acal wrapper (diagnostic arm only)
        raw = []; ref = np.sort(ctx, axis=1)
        def f(fl, hist, k):
            o = base_hook(fl, hist, k); raw.append(o)
            if k < burn: return o
            pool = np.sort(np.concatenate(raw, 1), axis=1); out = np.empty_like(o); n_ = pool.shape[1]
            for b in range(o.shape[0]):
                for d in range(o.shape[2]):
                    p = (np.searchsorted(pool[b, :, d], o[b, :, d]) + 0.5) / (n_ + 1); out[b, :, d] = np.quantile(ref[b, :, d], np.clip(p, 0.0, 1.0))
            return out.astype(np.float32)
        return f
    def roll_arm(mn, nm, kind):
        m = MODELS[mn]; S = R1[nm]; use_fc = VARIANTS[mn][1] != dict(none=1.0); pred = ar_predict if use_fc else c9.flat_predict
        hook = v4_hook(m, use_fc)
        if kind == "h4cal": hook = calibrated13(hook, S["ctx"])
        if kind == "roll0": return cl.closed_loop(pred, S["ctx"], c9.K, c9.L, correct=hook, h_len=512)
        pre = S["arms"]["panda"][:, :4 * c9.L]; ctx2 = np.concatenate([S["ctx"], pre], 1); tail = cl.closed_loop(pred, ctx2, c9.K - 4, c9.L, correct=hook, h_len=512); return np.concatenate([pre, tail], 1)
    ROLL_ARMS = [("L1ch", "h4"), ("L2ch", "h4"), ("L2ch", "roll0"), ("L3ch", "h4"), ("L2mx", "h4")]            # (L1ch roll0 and the h4cal diagnostic dropped for run time; add back to the list to run them)
    for nm in names:
        t0 = time.time(); done = []
        for mn, kind in ROLL_ARMS:
            arm = f"v4_{mn}_{kind}"
            if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
            try: eval_new(nm, arm, roll_arm(mn, nm, kind)); done.append(arm)
            except Exception as e: print(f"  FAILED {arm} on {nm}: {repr(e)[:200]}")
        if done: print(f"{nm:28s} {time.time() - t0:5.0f}s  " + " ".join(f"{a[3:]}: D_stsp {val(nm, a, 'D_stsp'):.2f} D_H {val(nm, a, 'D_H'):.3f}" for a in done), flush=True)
    cols_ = ["panda", "h4_iaaft", "pooled-h32-ci-s0_flatcal"] + [f"v4_{m}_{k}" for m, k in ROLL_ARMS]
    print("\n===== R: medians over the dev systems (lower is better; bar = h4_iaaft) =====")
    print(pd.DataFrame({a: [np.nanmedian([val(n, a, k) for n in names]) for k in ("D_stsp", "D_H", "kl_rg", "cd_err", "copy")] for a in cols_ if any(np.isfinite([val(n, a, "D_stsp") for n in names]))}, index=["D_stsp", "D_H", "kl_rg", "cd_err", "copy"]).T.round(3).to_string())
