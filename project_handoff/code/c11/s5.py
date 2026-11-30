# CELL 5 [S2] -- spectrum / drift diagnostics on the STORED corrector rollouts (acal_ref, v2_ref) and the free arms.  S2-C is an intervention: the SMOOTHED power spectrum (what D_H sees) of the generated series is forced to the true one in one band; EXACT = oracle with the true per-bin magnitudes.  Cached data only, ~10-20 min (D_stsp calls).  Rules in the first cell.
if RUN["S2"]:
    A2 = [a for a in ("acal_ref", "v2_ref", "iaaft", "parrot", "panda") if any(a in R1[n]["arms"] for n in names)]
    S2n = [n for n in names if "acal_ref" in R1[n]["arms"]]
    Lc = c9.L
    def chunk_means(x): n, T, D = x.shape; return x.reshape(n, T // Lc, Lc, D).mean(2)                      # [n, K, D]
    def rw_stats(x):
        M = chunk_means(x); sd = M.std(1); inc1 = np.diff(M, axis=1); v1 = inc1.var(1) + 1e-12; q = 8
        vq = (M[:, q:] - M[:, :-q]).var(1); VR = vq / (q * v1)                                                  # variance ratio: ~1 random walk, <1 mean reverting
        Mc = M - M.mean(1, keepdims=True); lag1 = (Mc[:, 1:] * Mc[:, :-1]).mean(1) / (M.var(1) + 1e-12)
        shift = np.abs(M[:, -8:].mean(1) - M[:, :4].mean(1))
        return dict(sd=float(np.median(sd)), VR8=float(np.median(VR)), lag1=float(np.median(lag1)), shift=float(np.median(shift)))
    rows = []
    for n in S2n:
        S = R1[n]; r_ = {"truth": rw_stats(S["fut"])}
        for a in A2:
            if a in S["arms"]: r_[a] = rw_stats(S["arms"][a])
        for a, d_ in r_.items(): rows.append(dict(system=n, arm=a, **d_))
    RW = pd.DataFrame(rows); print("===== S2-A: chunk-mean (level) statistics, 28 chunks of 128; level in context-sd units; median over series/channels, then over systems =====")
    print(RW.groupby("arm")[["sd", "VR8", "lag1", "shift"]].median().round(3).to_string())
    T_sd = RW[RW.arm == "truth"].set_index("system"); T_vr = T_sd["VR8"]; ok = {}
    for a in ("acal_ref", "v2_ref"):
        Ra = RW[RW.arm == a].set_index("system"); ok[a] = int(sum((Ra.loc[n, "sd"] >= 2 * T_sd.loc[n, "sd"]) and (Ra.loc[n, "VR8"] >= 2 * T_vr[n]) for n in Ra.index))
    print(f"R2a (pre-stated) random-walk signature = chunk-mean sd >= 2x truth AND variance-ratio(8) >= 2x truth, on >= 70% of systems: {ok} of {len(S2n)} ->",
          "SUPPORTED" if all(v >= 0.7 * len(S2n) for v in ok.values()) else "NOT SUPPORTED as pre-stated")
    # ---- B: remove slow wander from BOTH gen and truth, recompute the authors' D_H ----
    def hp(x, kcut):                                                                                            # zero rfft bins < kcut (kcut=20: periods > 179; 100: > 36), per series & channel
        F = np.fft.rfft(x, axis=1); F[:, :kcut] = 0; return np.fft.irfft(F, n=x.shape[1], axis=1).astype(np.float32)
    def dh_med(x, fut): return float(np.nanmedian([dmm.temporal_misalignment(_clean(x[i]), fut[i], smoothing=20) for i in range(len(fut))]))
    rowsB = []
    for n in S2n:
        S = R1[n]
        for a in A2:
            if a not in S["arms"]: continue
            x = S["arms"][a]; rowsB.append(dict(system=n, arm=a, DH=dh_med(x, S["fut"]), DH_no_B0=dh_med(hp(x, 20), hp(S["fut"], 20)), DH_no_B0B1=dh_med(hp(x, 100), hp(S["fut"], 100))))
    DB = pd.DataFrame(rowsB); g_ = DB.groupby("arm")[["DH", "DH_no_B0", "DH_no_B0B1"]].median()
    g_["rel_change_noB0"] = g_["DH_no_B0"] / g_["DH"] - 1; g_["rel_change_noB0B1"] = g_["DH_no_B0B1"] / g_["DH"] - 1
    print("\n===== S2-B: D_H before / after removing slow wander (periods > 179, then > 179 and 36-179) from BOTH generated and true series =====")
    print(g_.round(3).to_string())
    rc = g_.loc["acal_ref", "rel_change_noB0"] if "acal_ref" in g_.index else np.nan
    print(f"R2b (pre-stated prediction, from the earlier band shares): removing the slowest band lowers acal's D_H by < 20% (expected about -9%).  Observed: {rc:+.1%} ->",
          "drift/low-band wander is NOT the main driver" if rc > -0.20 else "low-band wander matters more than predicted (>= 20% of D_H)")
    # ---- C: intervention -- give the generated series the TRUE Fourier magnitudes in one band (phases kept) and see what happens to the state-space divergence ----
    T0 = c9.K * c9.L; edges = {"B0": (1, 20), "B1": (20, 100), "B2": (100, 400), "B3": (400, T0 // 2 + 1), "ALL": (1, T0 // 2 + 1)}
    from scipy.ndimage import gaussian_filter1d
    def swap_env(gen, true, lo, hi, sig=20):                                                                    # envelope fix: rescale the generated Fourier amplitudes in [lo,hi) so that their SMOOTHED power (sigma 20 bins, as in D_H) equals the true one; fine structure and phases are the generator's own
        G = np.fft.rfft(gen, axis=0); Tr = np.fft.rfft(true, axis=0)
        pg = gaussian_filter1d(np.abs(G) ** 2, sig, axis=0, mode="nearest"); pt = gaussian_filter1d(np.abs(Tr) ** 2, sig, axis=0, mode="nearest")
        ratio = np.clip(np.sqrt(pt / (pg + 1e-12)), 1e-3, 1e3); G[lo:hi] = G[lo:hi] * ratio[lo:hi]; return np.fft.irfft(G, n=gen.shape[0], axis=0).astype(np.float32)
    def swap_exact(gen, true):                                                                                  # ORACLE upper bound: the true per-bin magnitudes (leaks the true autocorrelation exactly), generated phases
        G = np.fft.rfft(gen, axis=0); Tr = np.fft.rfft(true, axis=0); G[1:] = np.abs(Tr[1:]) * np.exp(1j * np.angle(G[1:])); return np.fft.irfft(G, n=gen.shape[0], axis=0).astype(np.float32)
    def dstsp_med(x, fut):
        return float(np.nanmedian([dmm.geometrical_misalignment(torch.tensor(_clean(x[i])), torch.tensor(fut[i].astype(np.float32)), n_bins=nbins_for(fut.shape[-1])) for i in range(len(fut))]))
    rowsC = []
    for n in S2n:
        S = R1[n]
        for a in [a for a in ("acal_ref", "v2_ref", "iaaft") if a in S["arms"]]:
            x = S["arms"][a]; row = dict(system=n, arm=a, D_stsp=dstsp_med(x, S["fut"]), D_H=dh_med(x, S["fut"]))
            for e, (lo, hi) in edges.items():
                xs = np.stack([swap_env(x[i], S["fut"][i], lo, hi) for i in range(len(x))]); row[f"D_stsp|{e}"] = dstsp_med(xs, S["fut"]); row[f"D_H|{e}"] = dh_med(xs, S["fut"])
            xs = np.stack([swap_exact(x[i], S["fut"][i]) for i in range(len(x))]); row["D_stsp|EXACT"] = dstsp_med(xs, S["fut"]); row["D_H|EXACT"] = dh_med(xs, S["fut"])
            rowsC.append(row)
    DC = pd.DataFrame(rowsC); gC = DC.groupby("arm").median(numeric_only=True)
    print("\n===== S2-C: intervention.  D_stsp / D_H after forcing the generated SMOOTHED power spectrum to the true one in the named band (own fine structure and phases kept); EXACT = oracle true per-bin magnitudes (leaks the true autocorrelation); median over systems =====")
    print(gC[["D_stsp"] + [f"D_stsp|{e}" for e in edges] + ["D_stsp|EXACT"]].round(2).to_string()); print(gC[["D_H"] + [f"D_H|{e}" for e in edges] + ["D_H|EXACT"]].round(3).to_string())
    print("(D_H is a function of the smoothed spectrum, so its drop is bookkeeping, not evidence; the informative columns are D_stsp.  EXACT is an upper bound that uses information beyond the spectral envelope.)")
    if "acal_ref" in gC.index and "iaaft" in gC.index:
        d_all = gC.loc["acal_ref", "D_stsp"] - gC.loc["acal_ref", "D_stsp|ALL"]; best_b = max(((gC.loc["acal_ref", "D_stsp"] - gC.loc["acal_ref", f"D_stsp|{e}"], e) for e in ("B0", "B1", "B2", "B3")))
        print(f"R2c (pre-stated): forcing the true smoothed spectrum in ALL bands lowers acal's D_stsp by {d_all:.2f} nat (< 1: spectrum magnitude is not what separates the corrector from IAAFT in state space; >= 2: it is); largest single band: {best_b[1]} ({best_b[0]:.2f} nat).")
        print(f"   acal D_stsp {gC.loc['acal_ref','D_stsp']:.2f} -> {gC.loc['acal_ref','D_stsp|ALL']:.2f}  vs iaaft {gC.loc['iaaft','D_stsp']:.2f} (iaaft already has the context's magnitudes; not the truth's)")
    DB.to_csv(os.path.join(OUT, "S2B.csv"), index=False); DC.to_csv(os.path.join(OUT, "S2C.csv"), index=False); RW.to_csv(os.path.join(OUT, "S2A.csv"), index=False)
