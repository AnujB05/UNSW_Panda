# CELL 7 [S4a] -- retraining controls and speed augmentation (pretrained from scratch, same recipe, 12000 steps each).  Rules in the first cell.
# bs1  = identical recipe, seed 1                       -> seed-to-seed spread of every metric (the noise scale for ALL comparisons below)
# crop = identical recipe, series cropped to 2040 steps -> control for the crop that augmentation needs
# aug  = crop + 2 time-rescaled copies of every series (x'(t) = x(a t), a log-uniform in [0.5, 2]) -> broadens the range of characteristic frequencies / sampling rates seen in pretraining
def speed_aug_bank(bank_, copies=2, lo=0.5, hi=2.0, T_out=2040, seed=0):
    rng = np.random.default_rng(seed); N, T, D = bank_.shape; out = [bank_[:, :T_out]]; t = np.arange(T)
    for c in range(copies):
        a = np.exp(rng.uniform(np.log(lo), np.log(hi), N)); x = np.empty((N, T_out, D), np.float32)
        for i in range(N):
            idx = np.clip(a[i] * np.arange(T_out), 0, T - 1)
            for d in range(D): x[i, :, d] = np.interp(idx, t, bank_[i, :, d])
        out.append(x)
    return np.concatenate(out, 0).astype(np.float32)
def train_variant(tag, bank_, seed, steps=TRAIN_STEPS):
    ck = os.path.join(OUT, "ck", f"{tag}_{steps}.pt"); t0 = time.time()
    m = c9.train_pretrain_corrector(bank_, steps, ck_path=ck, seed=seed, log=print); m.net.eval(); m.ema.eval(); print(f"[{tag}] ready in {time.time() - t0:.0f}s (bank {bank_.shape})"); return m
if RUN["S4a"]:
    _w = cl.Windows(bank[:, :2040], c9.L, c9.H, 128, 6); _m = cl.EDMCorrector(c9.L, 1, c9.H, hidden=384, depth=3, M=64, seed=0); _t = time.time(); _m.fit(_w, steps=60, bs=256, seed=0); _dt = (time.time() - _t) / 60
    print(f"timing: {_dt * 1000:.0f} ms/step -> {TRAIN_STEPS} steps = {_dt * TRAIN_STEPS / 60:.0f} min per model; 3 models = {3 * _dt * TRAIN_STEPS / 60:.0f} min (plus closed-loop evaluation)")
    bank_aug = speed_aug_bank(bank); print("augmented bank:", bank_aug.shape, "(original cropped + 2 rescaled copies)")
    VAR = [("bs1", bank, 1), ("crop", bank[:, :2040], 0), ("aug", bank_aug, 0)]
    MODELS4 = {}
    for tag, b_, sd_ in VAR:
        try:
            MODELS4[tag] = train_variant(tag, b_, sd_); run_arms(tag, MODELS4[tag], names, cal_too=True, wraps=None, prefix=False)
        except Exception as e: print(f"VARIANT {tag} FAILED:", repr(e)[:300])
    MS4 = ["D_stsp", "D_H", "kl_rg", "cd_err", "nrmse128", "stdr", "copy"]
    tags = [t for t in ("base", "bs1", "crop", "aug") if any(np.isfinite(val(n, f"{t}_flat_v2", "D_stsp")) for n in names)]
    print("\n===== S4a: medians over systems, raw (flat_v2) and calibrated (flat_cal) variants, flat-base protocol =====")
    for suffix in ("flat_v2", "flat_cal"):
        print(f"-- {suffix}"); print(pd.DataFrame({k: [np.nanmedian(tabof([f"{t}_{suffix}"], k).iloc[:, 0]) for t in tags] for k in MS4}, index=tags).round(3).to_string())
    print("bars: h4_iaaft", {k: round(float(np.nanmedian(tabof(['h4_iaaft'], k).iloc[:, 0])), 3) for k in ("D_stsp", "D_H", "kl_rg", "cd_err")}, "| iaaft", {k: round(float(np.nanmedian(tabof(['iaaft'], k).iloc[:, 0])), 3) for k in ("D_stsp", "D_H", "kl_rg", "cd_err")})
    # noise scale from the seed control: per-system |bs1 - base|
    eps = {k: float(np.nanmedian([abs(val(n, "bs1_flat_v2", k) - val(n, "base_flat_v2", k)) for n in names])) for k in ("D_stsp", "D_H", "kl_rg")}
    print("\nseed-to-seed spread (median over systems of |bs1 - base|):", {k: round(v, 3) for k, v in eps.items()})
    for t in ("crop", "aug"):
        for suffix in ("flat_v2", "flat_cal"):
            a = f"{t}_{suffix}"; r = f"base_{suffix}"; out_ = []
            for k in ("D_stsp", "D_H", "kl_rg"):
                w, n_, p, ci, md = paired_tab(r, a, k); out_.append(f"{k}: {w}/{n_} lower, median diff {md:+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}]")
            print(f"  {a:14s} vs {r}: " + " | ".join(out_))
    dH = np.nanmedian([val(n, "aug_flat_v2", "D_H") / val(n, "base_flat_v2", "D_H") - 1 for n in names]); dS = np.nanmedian([val(n, "aug_flat_v2", "D_stsp") - val(n, "base_flat_v2", "D_stsp") for n in names])
    wH = sum(val(n, "aug_flat_v2", "D_H") < val(n, "base_flat_v2", "D_H") - 2 * eps["D_H"] for n in names)
    print(f"\nR4a (pre-stated): aug is a REAL gain only if D_H falls >= 25% vs base AND by more than 2x the seed spread on >= 70% of systems, and D_stsp falls >= 1 nat.  Observed: D_H {dH:+.1%} (beyond 2x spread on {wH}/{len(names)}), D_stsp {dS:+.2f} nat ->",
          "REAL GAIN" if (dH <= -0.25 and wH >= 0.7 * len(names) and dS <= -1) else "NOT demonstrated (compare to crop: if crop alone moves the metrics, the crop, not the augmentation, is responsible)")
