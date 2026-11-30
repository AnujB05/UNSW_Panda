# CELL 5 [B] -- context-computable dynamical fingerprints, families, and the matched random-group control (no training).  FROZEN BEFORE any model is trained or evaluated; never re-run after seeing results.  ~2 min.
if RUN["B"]:
    def perm_entropy(x, m=4, tau=1):
        n = len(x) - (m - 1) * tau; idx = np.arange(m)[None, :] * tau + np.arange(n)[:, None]; patt = np.argsort(x[idx], 1); code = (patt * (m ** np.arange(m))).sum(1)
        _, c = np.unique(code, return_counts=True); p = c / c.sum(); return float(-(p * np.log(p)).sum() / np.log(math.factorial(m)))
    def fp_channel(s):
        s = np.asarray(s, np.float64); s = (s - s.mean()) / (s.std() + 1e-9); T = len(s); P = np.abs(np.fft.rfft(s)) ** 2; P = P[1:]; pn = P / (P.sum() + 1e-12)
        sent = float(-(pn * np.log(pn + 1e-12)).sum() / np.log(len(pn))); kdom = int(np.argmax(P)) + 1; per = T / kdom
        ac = np.fft.irfft(np.abs(np.fft.rfft(s, 2 * T)) ** 2)[:T]; ac = ac / (ac[0] + 1e-12); below = np.where(ac < 1 / np.e)[0]; lag = int(below[0]) if len(below) else T // 2
        k = np.arange(1, len(P) + 1); edges = np.unique(np.geomspace(1, min(64, len(P)), 9).astype(int)); xs, ys = [], []
        for a_, b_ in zip(edges[:-1], edges[1:]):
            sel = (k >= a_) & (k < max(b_, a_ + 1)); 
            if sel.any(): xs.append(np.log(k[sel].mean())); ys.append(np.log(P[sel].mean() + 1e-12))
        slope = float(np.polyfit(xs, ys, 1)[0]) if len(xs) >= 3 else 0.0
        rough = float(np.std(np.diff(s)) / (np.std(s) + 1e-9))
        return [perm_entropy(s), sent, math.log(per), math.log(lag + 1), slope, math.log(rough + 1e-6)]
    FP_NAMES = ["perm_entropy", "spec_entropy", "log_dom_period", "log_acf_time", "spec_slope", "log_roughness", "cross_corr"]
    def fingerprint(x):
        """x [T,D] one normalised 512-step window -> 7 features (channel median; cross-channel mean |corr|, 0 when D=1)."""
        f = np.median(np.array([fp_channel(x[:, c]) for c in range(x.shape[1])]), 0)
        cc = 0.0
        if x.shape[1] > 1: C = np.corrcoef(x.T); cc = float(np.abs(C[np.triu_indices(x.shape[1], 1)]).mean())
        return np.append(f, cc)
    def fp_system(arr, starts=(0, 2048), n_ser=6):
        """arr [n,4096,D] raw trajectories -> median fingerprint over series/windows (each window z-scored by itself, like a context)."""
        out = []
        for i in range(min(n_ser, len(arr))):
            for s0 in starts:
                w = arr[i, s0:s0 + 512].astype(np.float64); w = (w - w.mean(0)) / (w.std(0) + 1e-9); out.append(fingerprint(w))
        return np.median(np.array(out), 0)
    U_ALL = sorted(n for n, v in PSYS.items() if v["D"] == 3)
    FPU = np.array([fp_system(PSYS[n]["X"]) for n in U_ALL]); mu_f, sd_f = FPU.mean(0), FPU.std(0) + 1e-9; ZU = (FPU - mu_f) / sd_f
    DEV_FP = {n: np.median(np.array([fingerprint(R1[n]["ctx"][i]) for i in range(len(R1[n]["ctx"]))]), 0) for n in names}; ZD = {n: (v - mu_f) / sd_f for n, v in DEV_FP.items()}
    from scipy.cluster.hierarchy import linkage, fcluster
    lab = fcluster(linkage(ZU, "ward"), K_CLUST, "maxclust") - 1; cent = np.array([ZU[lab == k].mean(0) for k in range(K_CLUST)])
    dev_lab = {n: int(np.argmin(((cent - ZD[n]) ** 2).sum(1))) for n in names}
    print("===== B: fingerprints (z-scored over the D=3 pretraining systems), Ward clusters =====")
    print(f"{len(U_ALL)} D=3 pretraining systems, K={K_CLUST}")
    for k in range(K_CLUST):
        mem = [U_ALL[i] for i in range(len(U_ALL)) if lab[i] == k]; dv = [n for n in names if dev_lab[n] == k]
        print(f"  cluster {k}: {len(mem)} pretrain | centre {dict(zip(FP_NAMES, np.round(cent[k], 2)))}\n     pretrain: {mem}\n     dev ({len(dv)}): {[(n, R1[n]['D']) for n in dv]}")
    # nearest pretraining system in fingerprint space for every dev system (overlap audit; distance in z units)
    print("\nnearest pretraining system in fingerprint space (small distance + same stem = inspect for near-duplicate parameter sets):")
    for n in names:
        d_ = ((ZU - ZD[n]) ** 2).sum(1) ** 0.5; j = np.argsort(d_)[:2]; print(f"  {n:28s} -> {U_ALL[j[0]]} ({d_[j[0]]:.2f}), {U_ALL[j[1]]} ({d_[j[1]]:.2f})")
    # ---- frozen family definition
    FAM = {}
    if MANUAL_FAMILY:
        FAM["fam1"] = dict(train=list(MANUAL_FAMILY["train"]), dev_in=[n for n in names if n in MANUAL_FAMILY["dev"]], cluster=None)
    else:
        cand = sorted(range(K_CLUST), key=lambda k: -sum(dev_lab[n] == k for n in names))
        for k in cand:
            mem = [U_ALL[i] for i in range(len(U_ALL)) if lab[i] == k]; dv = [n for n in names if dev_lab[n] == k]
            if len(mem) >= MIN_FAM_TRAIN and len(dv) >= 2 and len(FAM) < N_FAM: FAM[f"fam{len(FAM) + 1}"] = dict(train=mem, dev_in=dv, cluster=k)
        if not FAM: print(f"\nNO cluster has >= {MIN_FAM_TRAIN} pretraining and >= 2 dev systems.  Lower MIN_FAM_TRAIN / K_CLUST in cell 1, or set MANUAL_FAMILY, then re-run cells 1-5.")
    rng_ = np.random.default_rng(0)
    for fk, f in FAM.items():
        f["rand_train"] = sorted(rng_.choice(U_ALL, size=len(f["train"]), replace=False).tolist()); f["overlap_rand_fam"] = len(set(f["rand_train"]) & set(f["train"]))
    FAMS = list(FAM); RANDS = {fk: "rand" + fk[3:] for fk in FAM}
    print("\n===== frozen families =====")
    for fk, f in FAM.items(): print(f"{fk}: train systems {len(f['train'])}: {f['train']}\n   dev in-family ({len(f['dev_in'])}): {f['dev_in']}\n   matched random group ({RANDS[fk]}): {f['rand_train']}  (shares {f['overlap_rand_fam']} systems with the family)")
    json.dump(dict(FAM=FAM, U_ALL=U_ALL, dev_lab=dev_lab, K_CLUST=K_CLUST, fp_names=FP_NAMES), open(os.path.join(OUT, "families.json"), "w"), indent=1)
    print("\nDev systems outside every family (used for the cross-family / transfer-failure reading):", [n for n in names if not any(n in f["dev_in"] for f in FAM.values())])
