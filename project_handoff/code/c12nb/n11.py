# CELL 11 [H] -- AUDIT: is the confirm12 null result real, or a bug / wrapper artefact?  No training; uses the cell-7 checkpoints.  Run AFTER cell 10.  Resumable (rollouts are cached under results_confirm12/arms).
# Pre-stated readings (written before any audit number exists):
#   H1 history path.  On TRAINING windows, for the h32 models at noise levels 0.02 and 0.1, replacing the true history by another window's history raises the denoising loss by >= 10% -> the history path is alive and used.
#       If the loss is unchanged (< 2%) at every level the history is effectively ignored (a learning/architecture issue, NOT proof of a bug).  If the output does not change AT ALL (sensitivity < 1e-6) the path is disconnected = BUG.
#   H2 null network.  Same pipeline, but the network output F is zero (only the Wiener skip, the sampler noise and the in-loop calibration remain).  If its D_stsp is within 0.5 nat of pooled-h32 on >= 70% of systems, the trained network adds nothing measurable and R1/R2 cannot be read (the wrapper dominates).  If the null is worse by >= 0.5 nat on >= 70%, the network matters and the near-identical arms are a real finding about conditioning/training distribution.
#   H3 calibration.  pooled-h32 WITHOUT the in-loop calibration vs with it: reports what the wrapper contributes (descriptive).
#   H4 rollout-level history.  pooled-h32 with the history masked at every chunk vs unmasked: within 0.5 nat on >= 70% -> history is irrelevant at rollout level too.
#   H5 output differences: the four channel-independent flatcal arms give different rollouts (not byte-identical, not a shared cache).
#   H6 consistency with the earlier acal_ref (same recipe, different pretraining set: 46 D=3 systems here vs 52 incl. D=4/6 there, one seed): differences up to a few tenths of a nat are expected, a large systematic shift is not.
if RUN.get("H", True):
    SIG_LEVELS = (0.02, 0.1, 0.4, 1.5, 6.0)
    def dev_windows(chan, h, nm_list):
        if chan == "ci": X = np.concatenate([dev_series[n][:, :, c:c + 1] for n in nm_list if n in dev_series for c in range(dev_series[n].shape[-1])], 0).astype(np.float32)
        else: X = np.concatenate([dev_series[n] for n in nm_list if n in dev_series], 0).astype(np.float32)
        return cl.Windows(X, c9.L, h, 128, 6)
    def hist_probe(m, W, reps=4, bs=256):
        rng = np.random.default_rng(321); torch.manual_seed(321); res = {s: dict(true=[], shuf=[], none=[], sens=[]) for s in SIG_LEVELS}
        with torch.no_grad():
            for _ in range(reps):
                b = W.sample(bs, rng); x0 = torch.from_numpy(b["chunk"]); hh = torch.from_numpy(b["hist"]); hl = hh[:, -1, :]; x0 = x0 - hl[:, None, :]; hr = hh - hl[:, None, :]
                c0 = m.net.to_coef(x0); eps = torch.randn_like(c0); perm = torch.randperm(bs)
                for s in SIG_LEVELS:
                    sg = torch.full((bs,), float(s)); cn = c0 + s * eps; outs = {}
                    for key, hrr, mk in (("true", hr, 1.0), ("shuf", hr[perm], 1.0), ("none", hr, 0.0)):
                        den, c_out = m.ema.denoise_coef(cn, sg, hrr, hl, torch.full((bs,), mk), None); outs[key] = den; res[s][key].append((((den - c0) / c_out) ** 2).mean().item())
                    res[s]["sens"].append(float(((outs["true"] - outs["shuf"]) ** 2).mean().sqrt() / (((outs["true"] - c0) ** 2).mean().sqrt() + 1e-12)))
        return {s: {k: float(np.mean(v)) for k, v in d.items()} for s, d in res.items()}
    # ---------------------------------------------------------------- H1
    rows = []
    for (t, h, c) in ZOO:
        m = get_model(t, h, c, SEEDS[0]); tag = tag_of(t, h, c, SEEDS[0]); nl_ = [n for n in names if (c == "ci" or R1[n]["D"] == 3)]
        sets = {"train": cl.Windows(bank_for(t, c), c9.L, h, 128, 6), "dev": dev_windows(c, h, nl_)}
        for sname, W in sets.items():
            pr = hist_probe(m, W)
            for s in SIG_LEVELS: rows.append(dict(model=tag, windows=sname, sigma=s, loss_true=pr[s]["true"], shuf_over_true=pr[s]["shuf"] / pr[s]["true"], none_over_true=pr[s]["none"] / pr[s]["true"], sens=pr[s]["sens"]))
    H1 = pd.DataFrame(rows); H1.to_csv(os.path.join(OUT, "H1_history_probe.csv"), index=False)
    print("\n===== H1: does the denoiser use its history?  shuf_over_true = loss with ANOTHER window's history / loss with the true one (1.00 = history ignored); none_over_true = loss with history masked; sens = relative change of the denoised output when the history is shuffled (0 = disconnected) =====")
    for sname in ("train", "dev"):
        print(f"-- {sname} windows"); print(H1[H1.windows == sname].pivot(index="model", columns="sigma", values="shuf_over_true").round(3).to_string()); print("   sens:"); print(H1[H1.windows == sname].pivot(index="model", columns="sigma", values="sens").round(4).to_string())
    h32 = H1[(H1.windows == "train") & H1.model.str.contains("-h32-") & H1.sigma.isin([0.02, 0.1])]
    mx = h32.groupby("model").shuf_over_true.max(); mn_sens = float(H1.sens.min())
    print(f"\nH1 reading: h32 models on TRAINING windows, max shuf_over_true over sigma 0.02/0.1 = {mx.round(3).to_dict()};  smallest sensitivity anywhere = {mn_sens:.2e}")
    print("  -> " + ("history path DISCONNECTED (BUG)" if mn_sens < 1e-6 else ("history path alive and used (>= 10% loss increase when shuffled)" if (mx >= 1.10).all() else ("history effectively IGNORED on training windows (< 2% effect): a learning/architecture limitation, not a wiring bug" if (mx < 1.02).all() else "history used weakly/partially (2-10%): inspect the table"))))
    # ---------------------------------------------------------------- H2-H4: rollout-level controls (pooled h32 channel-independent, flatcal regime, all dev systems)
    ref_t, ref_h = "pooled", 32; ref_model = get_model(ref_t, ref_h, "ci", SEEDS[0]); ref_tag = tag_of(ref_t, ref_h, "ci", SEEDS[0])
    null_model = cl.EDMCorrector(c9.L, 1, ref_h, hidden=384, depth=3, M=64, seed=0); null_model.net.s.copy_(ref_model.net.s); null_model.ema.s.copy_(ref_model.ema.s); null_model.net.eval(); null_model.ema.eval()   # out layer is zero-initialised -> F = 0
    def hook_nohist(model, s0):
        def f(fl, hist, k):
            B, Lc, D = fl.shape; a = np.ascontiguousarray(fl.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h_ = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1))
            return model.correct(a, h_, mode="ode", sigma0=s0, seed=7 + k, noise_init=True, use_hist=False).reshape(B, D, Lc).transpose(0, 2, 1)
        return f
    def gen_nohist(model, ctx): return cl.closed_loop(c9.flat_predict, ctx, c9.K, c9.L, h_len=model.h_len, correct=calibrated(hook_nohist(model, S0_), ctx))
    CTRL = {"audit_nullF_flatcal": lambda S: gen_flat(null_model, "ci", S["ctx"]), "audit_pooledh32_nocal": lambda S: gen_flat(ref_model, "ci", S["ctx"], cal=False), "audit_pooledh32_nohist_flatcal": lambda S: gen_nohist(ref_model, S["ctx"])}
    for nm in names:
        S = R1[nm]; t0 = time.time(); done = []
        for arm, fn in CTRL.items():
            if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
            try: eval_new(nm, arm, fn(S)); done.append(arm)
            except Exception as e: print(f"  FAILED {arm} on {nm}: {repr(e)[:200]}")
        if done: print(f"{nm:28s} {time.time() - t0:5.0f}s  " + " ".join(f"{a.replace('audit_', '')}: D_stsp {val(nm, a, 'D_stsp'):.2f} D_H {val(nm, a, 'D_H'):.3f}" for a in done), flush=True)
    refarm = f"{ref_tag}_flatcal"
    def cmp(a, b, label, metric="D_stsp"):
        d = np.array([val(n, b, metric) - val(n, a, metric) for n in names]); d = d[np.isfinite(d)]
        if len(d) == 0: print(f"  {label}: no data"); return None
        within = float(np.mean(np.abs(d) < 0.5)); worse = float(np.mean(d >= 0.5)); better = float(np.mean(d <= -0.5))
        print(f"  {label:60s} {metric}: median diff {np.median(d):+.2f} | |diff|<0.5 on {within:.0%} | worse by >=0.5 on {worse:.0%} | better by >=0.5 on {better:.0%}   (n={len(d)})"); return within, worse, better
    print(f"\n===== H2-H4: rollout-level controls vs {refarm} (positive diff = the control is WORSE than the trained pooled-h32 generator) =====")
    r2 = [cmp(refarm, "audit_nullF_flatcal", "H2 null network (F = 0) + calibration", m_) for m_ in ("D_stsp", "D_H")]
    cmp(refarm, "audit_pooledh32_nocal", "H3 no in-loop calibration"); cmp(refarm, "audit_pooledh32_nohist_flatcal", "H4 history masked at every chunk")
    if r2[0]: print("H2 reading: " + ("the trained network adds NOTHING measurable beyond skip + noise + calibration (>= 70% within 0.5 nat): R1/R2 cannot be read, the wrapper dominates" if r2[0][0] >= 0.7 else ("the network matters (null worse by >= 0.5 nat on >= 70%): near-identical arms are a finding about conditioning/training distribution, not about the wrapper" if r2[0][1] >= 0.7 else "mixed: read the per-system table")))
    # ---------------------------------------------------------------- H7 spectral post-filter (DIAGNOSTIC, not a method): is the D_H gap a linear spectral-shape error?
    #   Reading (pre-stated): if a per-series linear filter that matches the rollout's Welch spectrum to the CONTEXT's spectrum brings median D_H down by >= 0.1 (toward the bar 0.065) without raising D_stsp by >= 0.5 nat, the D_H gap is mostly a correctable
    #   linear spectral mismatch (high-band / noise handling); if D_H stays above 0.3 the spectral shape is not the whole story.
    from scipy.signal import welch
    def spec_filter(x, ctx):
        out = np.empty_like(x)
        for i in range(x.shape[0]):
            for d in range(x.shape[2]):
                g_, c_ = x[i, :, d].astype(np.float64), ctx[i, :, d].astype(np.float64); mu = g_.mean(); fg, Pg = welch(g_, nperseg=128, noverlap=64); fc, Pc = welch(c_, nperseg=128, noverlap=64)
                gain = np.clip(np.sqrt((Pc + 1e-12) / (Pg + 1e-12)), 0.05, 20.0); X = np.fft.rfft(g_ - mu); fr = np.linspace(0.0, 0.5, len(X)); X = X * np.interp(fr, fg, gain); out[i, :, d] = np.fft.irfft(X, n=len(g_)) + mu
        return out.astype(np.float32)
    for nm in names:
        arm = "audit_pooledh32_specfilt"
        if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
        x = rollout_of(nm, refarm)
        if x is None: continue
        try: eval_new(nm, arm, spec_filter(x, R1[nm]["ctx"]))
        except Exception as e: print(f"  FAILED {arm} on {nm}: {repr(e)[:200]}")
    print("\n===== H7: spectral post-filter on the cached pooled-h32 flatcal rollouts (diagnostic) =====")
    for mname in ("D_H", "D_stsp", "kl_rg", "cd_err"):
        a_ = [val(n, refarm, mname) for n in names]; b_ = [val(n, "audit_pooledh32_specfilt", mname) for n in names]; c_ = [val(n, "h4_iaaft", mname) for n in names]
        print(f"  {mname:7s} median: before {np.nanmedian(a_):.3f} | after spectral filter {np.nanmedian(b_):.3f} | h4_iaaft bar {np.nanmedian(c_):.3f}")
    dH_b, dH_a = np.nanmedian([val(n, refarm, "D_H") for n in names]), np.nanmedian([val(n, "audit_pooledh32_specfilt", "D_H") for n in names]); dS_b, dS_a = np.nanmedian([val(n, refarm, "D_stsp") for n in names]), np.nanmedian([val(n, "audit_pooledh32_specfilt", "D_stsp") for n in names])
    print("H7 reading: " + ("D_H gap is largely a correctable LINEAR spectral mismatch (D_H down by >= 0.1, D_stsp not worse by >= 0.5)" if (dH_b - dH_a >= 0.1 and dS_a - dS_b < 0.5) else ("spectral shape is NOT the whole story (D_H still > 0.3)" if dH_a > 0.3 else "mixed: read the medians above")))
    # ---------------------------------------------------------------- H5 output differences between arms
    print("\n===== H5: are the four channel-independent flatcal arms actually different rollouts?  (mean |difference| / series std, averaged over systems; 0.000 = identical) =====")
    A4 = [f"{tag_of(t, h, 'ci', SEEDS[0])}_flatcal" for t in ("pooled", FAMS[0]) for h in CTX_LENS]; M5 = pd.DataFrame(index=A4, columns=A4, dtype=float)
    for a in A4:
        for b in A4:
            ds = []
            for nm in names:
                xa, xb = rollout_of(nm, a), rollout_of(nm, b)
                if xa is not None and xb is not None: ds.append(float(np.mean(np.abs(xa - xb)) / (np.std(xa) + 1e-9)))
            M5.loc[a, b] = np.mean(ds) if ds else np.nan
    print(M5.round(3).to_string())
    # ---------------------------------------------------------------- H6 consistency with the earlier acal reference
    print("\n===== H6: pooled-h32 flatcal (this notebook, 46 D=3 systems, one seed) vs the stored earlier acal reference (52 systems), per dev system =====")
    t6 = pd.DataFrame({"earlier_acal": [val(n, "acal_ref", "D_stsp") for n in names], "confirm12_pooled_h32": [val(n, refarm, "D_stsp") for n in names]}, index=names); t6["diff"] = t6.confirm12_pooled_h32 - t6.earlier_acal
    print(t6.round(2).to_string()); print(f"median diff {np.nanmedian(t6['diff']):+.2f} nat (D_stsp seed spread 0.21; the pretraining sets differ, so a few tenths are expected)")
    print("\naudit done")
