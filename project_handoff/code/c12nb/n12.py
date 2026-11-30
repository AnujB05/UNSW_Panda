# CELL 12 [I] -- does the GENERATOR's phase structure carry information beyond what IAAFT gets from random phases?  (no training; cached rollouts only; run after cell 11)
#   Each cached rollout is projected onto the CONTEXT's marginal and Welch spectrum by IAAFT iterations that START FROM THE GENERATOR'S OWN PHASES (spectrum and amplitude distribution then match the context exactly, so any difference to IAAFT is down to the phases).
#   Arms: trained = pooled-h32 flatcal rollouts projected; null = the F=0 network's rollouts projected (control: is the information in the NETWORK or only in the wrapper?); iaaftI = independent-channel IAAFT with random phases (like-for-like with a channel-independent generator); h4_iaaft = the bar (multichannel).
#   Pre-stated readings:
#     I1  trained-proj vs iaaftI: lower by >= 0.5 nat on >= 70% of systems -> the generator's phases carry dynamical information beyond random phases.  Within 0.5 nat on >= 70% -> no information beyond IAAFT (the approach reduces to a surrogate).  Worse by >= 0.5 nat on >= 70% -> the generator's phases are WORSE than random.
#     I2  trained-proj vs null-proj: |diff| < 0.5 nat on >= 70% -> the trained network's phases add nothing over the wrapper (consistent with H2).
if RUN.get("I", True):
    from scipy.signal import welch
    def iaaft_project(x, ctx, n_iter=20):
        out = np.empty(x.shape, np.float32); T = x.shape[1]; fr = np.linspace(0.0, 0.5, T // 2 + 1)
        for i in range(x.shape[0]):
            for d in range(x.shape[2]):
                c = ctx[i, :, d].astype(np.float64); g_ = x[i, :, d].astype(np.float64); fc, Pc = welch(c, nperseg=128, noverlap=64)
                amp = np.sqrt(np.interp(fr, fc, Pc) + 1e-12); amp[0] = 0.0; q = np.quantile(c, (np.arange(T) + 0.5) / T); y = g_.copy()
                for _ in range(n_iter):
                    y = q[np.argsort(np.argsort(y))]; Y = np.fft.rfft(y - y.mean()); y = np.fft.irfft(amp * np.exp(1j * np.angle(Y)), n=T)
                out[i, :, d] = q[np.argsort(np.argsort(y))]
        return out
    ref_tag_I = tag_of("pooled", 32, "ci", SEEDS[0]); armT, armN = "audit_iaaftproj_trained", "audit_iaaftproj_null"
    for nm in names:
        S = R1[nm]; t0 = time.time()
        if (("iaaftI", nm) not in NEW) and rollout_of(nm, "iaaftI") is not None: eval_new(nm, "iaaftI", rollout_of(nm, "iaaftI"))
        for arm, src in ((armT, f"{ref_tag_I}_flatcal"), (armN, "audit_nullF_flatcal")):
            if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
            x = rollout_of(nm, src)
            if x is None: print(f"  missing rollout {src} on {nm}"); continue
            try: eval_new(nm, arm, iaaft_project(x, S["ctx"]))
            except Exception as e: print(f"  FAILED {arm} on {nm}: {repr(e)[:200]}")
        print(f"{nm:28s} {time.time() - t0:4.0f}s  proj-trained D_stsp {val(nm, armT, 'D_stsp'):.2f}  proj-null {val(nm, armN, 'D_stsp'):.2f}  iaaftI {val(nm, 'iaaftI', 'D_stsp'):.2f}  h4_iaaft {val(nm, 'h4_iaaft', 'D_stsp'):.2f}", flush=True)
    print("\n===== I: medians over the dev systems (lower is better) =====")
    cols = {"generator raw (pooled-h32 flatcal)": f"{ref_tag_I}_flatcal", "generator + IAAFT projection": armT, "null network + IAAFT projection": armN, "IAAFT independent channels": "iaaftI", "h4_iaaft (the bar, multichannel)": "h4_iaaft"}
    T_ = pd.DataFrame({k: [np.nanmedian([val(n, a, m) for n in names]) for m in ("D_stsp", "D_H", "kl_rg", "cd_err", "SWD")] for k, a in cols.items()}, index=["D_stsp", "D_H", "kl_rg", "cd_err", "SWD"]).T
    print(T_.round(3).to_string())
    def cmp2(a, b, label):
        d = np.array([val(n, b, "D_stsp") - val(n, a, "D_stsp") for n in names]); d = d[np.isfinite(d)]
        if len(d) == 0: print(f"  {label}: no data"); return None
        r = (float(np.mean(np.abs(d) < 0.5)), float(np.mean(d <= -0.5)), float(np.mean(d >= 0.5)))
        print(f"  {label:58s} D_stsp: median diff {np.median(d):+.2f} | within 0.5 on {r[0]:.0%} | b lower by >=0.5 on {r[1]:.0%} | b higher by >=0.5 on {r[2]:.0%} (n={len(d)})"); return r
    r1 = cmp2("iaaftI", armT, "I1 trained-proj (b) vs independent-channel IAAFT (a)"); r2 = cmp2(armN, armT, "I2 trained-proj (b) vs null-proj (a)"); cmp2("h4_iaaft", armT, "trained-proj (b) vs the bar h4_iaaft (a)")
    if r1: print("I1 reading: " + ("the generator's phases carry dynamical information beyond random phases" if r1[1] >= 0.7 else ("NO information beyond IAAFT with random phases (within 0.5 nat on >= 70%)" if r1[0] >= 0.7 else ("the generator's phases are WORSE than random" if r1[2] >= 0.7 else "mixed: read the per-system numbers"))))
    if r2: print("I2 reading: " + ("the trained network's phases add nothing over the wrapper (consistent with H2)" if r2[0] >= 0.7 else "the network does change the projected result: read the table"))
    print("\nprojection done")
