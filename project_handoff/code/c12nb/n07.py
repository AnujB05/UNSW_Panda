# CELL 7 [D] -- the model zoo: SAME architecture, loss, optimiser, noise schedule and steps for every model; only (training systems) x (history length) x (channels) change.  Resumable (a checkpoint per model).  ~10 min per model at 12000 steps.
#   train  : pooled = all D=3 pretraining systems | famK = the frozen family K | randK = a random group of the same size as famK (control for "fewer systems / more passes per system")
#   history: h = number of previous samples the denoiser sees (32 = deployed; 512 = the whole context; a flat 512*D input to the same MLP, no new architecture)
#   chan   : ci = channel-independent D=1 model applied per channel (deployed) | mv = ONE D=3 model that sees all three channels (cross-channel coupling)
if RUN["D"]:
    torch.set_num_threads(max(1, os.cpu_count() or 1))
    TRAINS = ["pooled"] + [t for fk in FAMS for t in (fk, RANDS[fk])]
    def train_systems(train):
        if train == "pooled": return U_ALL
        for fk in FAMS:
            if train == fk: return FAM[fk]["train"]
            if train == RANDS[fk]: return FAM[fk]["rand_train"]
        raise KeyError(train)
    def bank_for(train, chan):
        X = np.concatenate([PSYS[s]["X"] for s in train_systems(train)], 0)
        return (np.concatenate([X[:, :, c:c + 1] for c in range(X.shape[-1])], 0) if chan == "ci" else X).astype(np.float32)
    HMV = (max(CTX_LENS),)                                                           # the cross-channel model is trained at the full-context length only
    ZOO = [(t, h, "ci") for t in TRAINS for h in CTX_LENS] + [(t, h, "mv") for t in ["pooled"] + FAMS for h in HMV]
    def tag_of(train, h, chan, seed): return f"{train}-h{h}-{chan}-s{seed}"
    def base_of(train, h, chan): return f"{train}-h{h}-{chan}"
    MODELS = {}
    def get_model(train, h, chan, seed):
        tg = tag_of(train, h, chan, seed)
        if tg in MODELS: return MODELS[tg]
        D = 1 if chan == "ci" else 3; ck = os.path.join(OUT, "ck", tg + ".pt"); m = cl.EDMCorrector(c9.L, D, h, hidden=384, depth=3, M=64, seed=seed)
        if os.path.exists(ck):
            st = torch.load(ck); m.net.load_state_dict(st["net"]); m.ema.load_state_dict(st["ema"])
        else:
            t0 = time.time(); B = bank_for(train, chan); W = cl.Windows(B, c9.L, h, 128, 6); print(f"[train] {tg}: bank {B.shape}, {len(train_systems(train))} systems, {STEPS} steps", flush=True)
            m.fit(W, steps=STEPS, bs=256, seed=seed, verbose=True); torch.save(dict(net=m.net.state_dict(), ema=m.ema.state_dict()), ck); print(f"[train] {tg} done in {time.time() - t0:.0f}s, params {m.n_params()}", flush=True)
        m.net.eval(); m.ema.eval(); MODELS[tg] = m; return m
    print(f"zoo: {len(ZOO)} model types x {len(SEEDS)} seed(s) = {len(ZOO) * len(SEEDS)} trainings (~10 min each at 12000 steps => ~{len(ZOO) * len(SEEDS) * 10 / 60:.1f} h; lower STEPS in cell 1 for a quick first pass)")
    for seed in SEEDS:
        for (t, h, c) in ZOO: get_model(t, h, c, seed)
    # ------------------------------------------------ held-out denoising diagnostics on dev windows (no rollouts): in-distribution loss, and HOW MUCH the model uses its history (loss with history masked minus loss with it)
    dev_series = {n: R1[n]["judge"] for n in names if R1[n]["judge"] is not None and R1[n]["judge"].shape[1] >= 1281}
    def dsm_dev(m, chan, h, nm_list, reps=4, bs=256):
        if chan == "ci": X = np.concatenate([dev_series[n][:, :, c:c + 1] for n in nm_list if n in dev_series for c in range(dev_series[n].shape[-1])], 0).astype(np.float32)
        else: X = np.concatenate([dev_series[n] for n in nm_list if n in dev_series], 0).astype(np.float32)
        W = cl.Windows(X, c9.L, h, 128, 6); out = {}
        for use_h in (1.0, 0.0):
            rng = np.random.default_rng(123); torch.manual_seed(123); ls = []
            with torch.no_grad():
                for _ in range(reps):
                    b = W.sample(bs, rng); x0 = torch.from_numpy(b["chunk"]); hh = torch.from_numpy(b["hist"]); hl = hh[:, -1, :]; x0 = x0 - hl[:, None, :]; hr = hh - hl[:, None, :]
                    sg = torch.exp(-1.0 + 1.4 * torch.randn(bs)); c0 = m.net.to_coef(x0); cn = c0 + sg[:, None, None] * torch.randn_like(c0)
                    den, c_out = m.ema.denoise_coef(cn, sg, hr, hl, torch.full((bs,), use_h), None); ls.append((((den - c0) / c_out) ** 2).mean().item())
            out[use_h] = float(np.mean(ls))
        return out[1.0], out[0.0]
    rows = []; d3 = [n for n in names if R1[n]["D"] == 3]
    for seed in SEEDS:
        for (t, h, c) in ZOO:
            m = get_model(t, h, c, seed); nl_ = d3 if c == "mv" else names; l1, l0 = dsm_dev(m, c, h, nl_)
            rows.append(dict(model=tag_of(t, h, c, seed), dev_loss=l1, dev_loss_no_history=l0, history_gain=(l0 - l1) / l0))
    DSM = pd.DataFrame(rows); print("\n===== D: held-out denoising loss on dev windows (lower = better in-distribution; history_gain = relative loss drop from seeing the history = how much it USES it) =====")
    print(DSM.round(4).to_string(index=False))
    DSM.to_csv(os.path.join(OUT, "D_dsm.csv"), index=False)
