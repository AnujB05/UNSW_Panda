# CELL 4 [T] -- train the ladder.  SAME network, optimiser, noise schedule and steps for every variant; only (spectral pre-whitening) x (forecast conditioning) x (training data) change.  Resumable (a checkpoint per variant).
#   L1ch : no forecast ever (the model sees only the 512-sample context)           L2ch : + forecast conditioning, trained against a zoo of imperfect forecasts (hold / ridge-AR / corrupted truth / a wrong window's forecast / none)
#   L3ch : L2ch + spectral pre-whitening (context-PSD filter)                       L2mx : L2ch trained on chaos + synthetic NON-chaotic series (70:30)
# Panda is NOT in the training zoo (held-out forecaster).  Training windows come from the pooled D-channel pretraining systems, each channel used as its own series; dev systems are never trained on.
def ci_(a): return np.concatenate([a[:, :, c] for c in range(a.shape[2])], 0)          # [n,T,D] -> [n*D,T], channel-major (each channel is its own series)
if RUN["T"]:
    def pick_threads():                                                       # CPU thread count matters a lot for a model this small (oversubscription can make it 2-3x slower): time 10 steps at a few settings and keep the fastest
        nc = os.cpu_count() or 1; cands = sorted({nc, max(1, nc // 2), min(nc, 6), min(nc, 4), min(nc, 2)}); best = (1e9, cands[0]); WB = cl.Windows(np.concatenate([PSYS[s]["X"][:, :, :1] for s in sorted(PSYS)][:6], 0).astype(np.float32), c9.L, v4.C_LEN, 128, 6)
        for nt in cands:
            torch.set_num_threads(nt); mb = v4.V4(d=V4_D, layers=V4_LAYERS, seed=99); mb.fit(WB, steps=3, bs=128, verbose=False); t0 = time.time(); mb.fit(WB, steps=8, bs=128, verbose=False); dt = (time.time() - t0) / 8; print(f"  threads {nt}: {dt:.3f} s/step"); best = min(best, (dt, nt))
        torch.set_num_threads(best[1]); print(f"using {best[1]} threads ({best[0]:.3f} s/step => ~{best[0] * STEPS / 60:.0f} min per model at STEPS={STEPS})"); return best[1]
    pick_threads()
    BANK_CH = np.concatenate([np.concatenate([PSYS[s]["X"][:, :, c:c + 1] for c in range(PSYS[s]["D"])], 0) for s in sorted(PSYS) if PSYS[s]["D"] <= 3], 0).astype(np.float32)
    BANK_SY = v4.synth_bank(N_SYNTH, 4096, seed=123)
    print(f"training bank: chaotic series {BANK_CH.shape}, synthetic non-chaotic {BANK_SY.shape}")
    W_CH = cl.Windows(BANK_CH, c9.L, v4.C_LEN, 128, 6); W_SY = cl.Windows(BANK_SY, c9.L, v4.C_LEN, 128, 6)
    BANKS = {"chaos": W_CH, "mixed": v4.MixBank([W_CH, W_SY], MIX_W)}
    MODELS = {}
    def get_v4(name):
        if name in MODELS: return MODELS[name]
        whiten, probs, data = VARIANTS[name]; m = v4.V4(whiten=whiten, probs=probs, d=V4_D, layers=V4_LAYERS, seed=SEED); ck = os.path.join(OUT, "ck", f"{name}-s{SEED}.pt")
        if os.path.exists(ck): m.load(ck)
        else:
            t0 = time.time(); print(f"[train] {name}: whiten={whiten} data={data} params={m.n_params()} steps={STEPS}", flush=True); m.fit(BANKS[data], steps=STEPS, bs=128, seed=SEED, log_every=max(1, STEPS // 6)); m.save(ck); print(f"[train] {name} done in {time.time() - t0:.0f}s", flush=True)
        MODELS[name] = m; return m
    for nm_ in VARIANTS: get_v4(nm_)
    # held-out denoising loss on DEV windows (in-distribution check; not a skill measure): same noise levels for all models, true forecast = ridge-AR when the model uses one
    def dev_windows(ks=(1,)):
        H_, C_ = [], []
        for n in names:
            S = R1[n]; full = np.concatenate([S["ctx"], S["fut"]], 1)
            for k in ks:
                st = (k - 1) * 128; hh = full[:, st:st + 512]; cc = full[:, st + 512:st + 640]; H_.append(np.concatenate([hh[:, :, c] for c in range(hh.shape[2])], 0)); C_.append(np.concatenate([cc[:, :, c] for c in range(cc.shape[2])], 0))
        return np.concatenate(H_, 0).astype(np.float32), np.concatenate(C_, 0).astype(np.float32)
    HD, CD = dev_windows((1, 4)); rows = []
    for nm_, m in MODELS.items():
        rng = np.random.default_rng(5); torch.manual_seed(5); fc, has = (v4.fc_ar(HD), np.ones(len(HD), np.float32)) if VARIANTS[nm_][1] != dict(none=1.0) else (np.zeros_like(CD), np.zeros(len(HD), np.float32))
        ctx, fct, y, st = m.prep(HD, fc, CD); sig = torch.exp(-1.2 + 1.2 * torch.randn(len(HD))); xn = y + sig[:, None] * torch.randn_like(y)
        with torch.no_grad(): den, _ = m._D(m.ema, ctx, xn, fct, torch.from_numpy(has), sig)
        w = (sig ** 2 + 1.0) / sig ** 2; rows.append(dict(model=nm_, dev_loss=float((w[:, None] * (den - y) ** 2).mean())))
    print("\n===== T: held-out dev denoising loss (whitened models live in another space: compare within the whiten flag only) =====\n" + pd.DataFrame(rows).round(4).to_string(index=False))
