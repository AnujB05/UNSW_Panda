# CELL 5 [P] -- POINTWISE / PROBABILISTIC test with TRUE history (no rollout, no calibration wrapper, no D_stsp).  This is the test that can resolve whether a model uses its inputs.
#   Context for chunk k = the true series ending before chunk k (k = 1, 4, 16 on the dev series; units: normalised by the series' first 512 samples).  Target = the next 128 true samples.  Score: CRPS (fair estimator, NS samples) and MAE of the sample-mean read-out, at horizons 16/32/64/128.
#   Baselines: hold; ridge-AR(16) (a zoo member); Panda chunk 1 (k = 1 only; cached; NEVER in the training zoo); IAAFT surrogate of the context (the no-information null: same marginal and spectrum, random phases).
#   Interventions (these are what make a reading causal, not correlational): SHUFFLED CONTEXT (context of another series of the same system), SHUFFLED FORECAST (forecast of another series), NO FORECAST (same network, forecast token masked), and a VISIBLE-CONTEXT LIMIT (attention mask: only the last 32/128/512 samples visible).
if RUN["P"]:
    PW = {}
    def pw_store(nm): return os.path.join(OUT, "pw", f"pw__{nm}.pkl")
    def score_det(f, tgt): e = f - tgt; return dict(crps={h: np.abs(e[:, :h]).mean(1) for h in HZ}, mae={h: np.abs(e[:, :h]).mean(1) for h in HZ}, mse={h: (e[:, :h] ** 2).mean(1) for h in HZ})
    def score_samp(S_, tgt):
        m = S_.mean(0); e = m - tgt; return dict(crps={h: v4.crps_fair(S_[:, :, :h], tgt[:, :h]) for h in HZ}, mae={h: np.abs(e[:, :h]).mean(1) for h in HZ}, mse={h: (e[:, :h] ** 2).mean(1) for h in HZ})
    def roll1(a): return np.roll(a, 1, 0)
    t_all = time.time()
    for nm in names:
        f = pw_store(nm)
        if os.path.exists(f): PW.update(pickle.load(open(f, "rb"))); continue
        S = R1[nm]; full = np.concatenate([S["ctx"], S["fut"]], 1); out = {}; t0 = time.time()
        for k in EVAL_K:
            st = (k - 1) * 128; hist = ci_(full[:, st:st + 512]).astype(np.float32); tgt = ci_(full[:, st + 512:st + 640]).astype(np.float32); n_ = len(hist)
            if n_ < 3: continue
            hold, ar = v4.fc_hold(hist), v4.fc_ar(hist); fcs = dict(ar=ar); pnd = None
            if k == 1 and "panda" in S["arms"]: pnd = ci_(S["arms"]["panda"][:, :128]).astype(np.float32); fcs["panda"] = pnd
            out[(nm, k, "hold")] = score_det(hold, tgt); out[(nm, k, "ar")] = score_det(ar, tgt)
            if pnd is not None: out[(nm, k, "panda")] = score_det(pnd, tgt)
            sur = np.stack([c7.iaaft_ctx_rollout(hist[:, :, None], 128, seed=1000 * s)[:, :, 0] for s in range(NS)]); out[(nm, k, "surr")] = score_samp(sur, tgt)
            for mn, m in MODELS.items():
                uses_fc = VARIANTS[mn][1] != dict(none=1.0)
                if not uses_fc:
                    out[(nm, k, f"{mn}|nofc")] = score_samp(m.sample(hist, None, n=NS, seed=1), tgt)
                    out[(nm, k, f"{mn}|shufctx")] = score_samp(m.sample(roll1(hist), None, n=NS, seed=1), tgt)
                    for kp in KEEPS[:-1]: out[(nm, k, f"{mn}|keep{kp}")] = score_samp(m.sample(hist, None, n=NS, seed=1, keep=kp), tgt)
                else:
                    out[(nm, k, f"{mn}|nofc")] = score_samp(m.sample(hist, None, n=NS, seed=1), tgt)
                    for fn, fv in fcs.items():
                        out[(nm, k, f"{mn}|{fn}")] = score_samp(m.sample(hist, fv, n=NS, seed=1), tgt)
                        out[(nm, k, f"{mn}|{fn}_shuf")] = score_samp(m.sample(hist, roll1(fv), n=NS, seed=1), tgt)
        pickle.dump(out, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f); PW.update(out); print(f"{nm:28s} {time.time() - t0:5.0f}s  arms {len(out)}", flush=True)
    def pwv(nm, k, arm, kind="crps", h=128):
        d = PW.get((nm, k, arm)); return float(np.nanmedian(d[kind][h])) if d is not None else np.nan
    for k in EVAL_K:
        for h in (32, 128):
            arms_ = ["hold", "ar", "panda", "surr", "L1ch|nofc", "L1ch|shufctx", "L2ch|nofc", "L2ch|ar", "L2ch|ar_shuf", "L2ch|panda", "L2ch|panda_shuf", "L3ch|ar", "L2mx|ar", "L2mx|panda"]
            T_ = pd.DataFrame({a: [pwv(n, k, a, "crps", h) for n in names] for a in arms_}, index=names)
            if T_.drop(columns=[c for c in T_ if T_[c].isna().all()]).shape[1]: print(f"\n===== P: CRPS (MAE for deterministic arms), k={k}, horizon {h}, median over series (lower is better) =====\n{T_.dropna(axis=1, how='all').round(3).to_string()}\nmedians over systems: {T_.median().round(3).to_dict()}")
