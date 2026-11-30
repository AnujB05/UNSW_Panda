# CELL 8 [S4b] -- closed-loop spectral fine-tune (CLFT).  Starting from the pretrained corrector, add to the denoising loss a loss on UNROLLED generations:
# generate 4 consecutive chunks (512 steps) from a real 32-sample history with a differentiable 8-step Euler sampler at sigma0 = 12 (the deployed regime), and match the batch-mean log band power spectrum and the std
# of the generated windows to real windows of the SAME pretraining system.  Only pretraining systems are used (dev/test systems never enter).  Rules in the first cell.
if RUN["S4b"]:
    G_SYS = bank_groups(reg); W_ALL = cl.Windows(bank, c9.L, c9.H, 128, 6); W_SYS = [cl.Windows(g, c9.L, c9.H, 128, 6) for g in G_SYS]
    dev_bank = np.concatenate([np.concatenate([R1[n]["judge"][:, :, c:c + 1] for c in range(R1[n]["judge"].shape[-1])], 0) for n in names if R1[n]["judge"] is not None and R1[n]["judge"].shape[1] >= 1281], 0).astype(np.float32); W_DEV = cl.Windows(dev_bank, c9.L, c9.H, 128, 6)
    print(f"{len(G_SYS)} pretraining systems; dev windows for the damage check: {dev_bank.shape}")
    NCH = 4; EDGES = [(1, 2), (2, 3), (3, 4), (4, 6), (6, 8), (8, 12), (12, 16), (16, 24), (24, 32), (32, 48), (48, 64), (64, 96), (96, 128), (128, 192), (192, 257)]
    def sample_seg(w, B, rng):
        i = rng.integers(0, w.N, B); s0 = (rng.random(B) * (w.T - w.span_max)).astype(int); off = rng.integers(0, 2 * c9.L + 1, B)
        mu, sd = w.stats(i, s0); s = s0 + cl.CTX_STAT + off; idx = s[:, None] - c9.H + np.arange(c9.H + NCH * c9.L)[None, :]
        seg = ((w.x[i[:, None], idx] - mu[:, None]) / sd[:, None]).astype(np.float32)
        return torch.from_numpy(seg[:, :c9.H]), torch.from_numpy(seg[:, c9.H:])
    def unroll(net, hist0, nch, s0, nsteps, rho=7.0, smin=0.005):
        B = hist0.shape[0]; ii = np.arange(nsteps); sig = list((s0 ** (1 / rho) + ii / max(nsteps - 1, 1) * (smin ** (1 / rho) - s0 ** (1 / rho))) ** rho) + [0.0]
        h = hist0; outs = []; ones = torch.ones(B)
        for c in range(nch):
            hl = h[:, -1, :]; hr = h - hl[:, None, :]; x = s0 * torch.randn(B, c9.L, 1)
            for i in range(nsteps):
                s, sn = float(sig[i]), float(sig[i + 1]); den = net(x, s * ones, hr, hl, ones); x = x + (sn - s) * (x - den) / s
            ch = x + hl[:, None, :]; outs.append(ch); h = ch[:, -c9.H:, :]
        return torch.cat(outs, 1)
    def band_logpow(x):
        z = x[..., 0]; z = z - z.mean(1, keepdim=True); P = (torch.fft.rfft(z * torch.hann_window(z.shape[1]), dim=1).abs() ** 2).mean(0)
        return torch.stack([P[a:b].mean() for a, b in EDGES]).clamp_min(1e-8).log()
    def spec_loss(gen, real):
        ls = ((band_logpow(gen) - band_logpow(real)) ** 2).mean(); lstd = (torch.log(gen.std() + 1e-6) - torch.log(real.std() + 1e-6)) ** 2; return ls + lstd, ls.item(), lstd.item()
    def dsm_loss(net, w, bs, rng, p_drop=0.25):
        b = w.sample(bs, rng); x0 = torch.from_numpy(b["chunk"]); h = torch.from_numpy(b["hist"]); hl = h[:, -1, :]; x0 = x0 - hl[:, None, :]; hr = h - hl[:, None, :]
        sigma = torch.exp(-1.0 + 1.4 * torch.randn(bs)); c0 = net.to_coef(x0); cn = c0 + sigma[:, None, None] * torch.randn_like(c0); mask = (torch.rand(bs) > p_drop).float()
        den, c_out = net.denoise_coef(cn, sigma, hr, hl, mask, None); return (((den - c0) / c_out) ** 2).mean()
    def dev_dsm(m):                                                                                # held-out denoising loss (fixed windows and noise) of the EMA network
        rng = np.random.default_rng(123); torch.manual_seed(123)
        with torch.no_grad(): return float(np.mean([dsm_loss(m.ema, W_DEV, 512, rng).item() for _ in range(8)]))
    def clft(lam, steps=CLFT_STEPS, B=32, nsteps=8, lr=1e-4, seed=0):
        tag = f"clft{lam}"; ck = os.path.join(OUT, "ck", f"{tag}_{steps}.pt"); m = cl.EDMCorrector(c9.L, 1, c9.H, hidden=384, depth=3, M=64, seed=0)
        if os.path.exists(ck): st = torch.load(ck); m.net.load_state_dict(st["net"]); m.ema.load_state_dict(st["ema"]); m.net.eval(); m.ema.eval(); return m, None
        m.net.load_state_dict(cor.net.state_dict()); m.ema.load_state_dict(cor.ema.state_dict()); opt = torch.optim.AdamW(m.net.parameters(), lr=lr, weight_decay=0.0)
        rng = np.random.default_rng(seed); torch.manual_seed(seed); hist_log = []; t0 = time.time(); bad = 0
        for it in range(steps):
            m.net.train(); l_dsm = dsm_loss(m.net, W_ALL, 256, rng); hist0, real = sample_seg(W_SYS[int(rng.integers(len(W_SYS)))], B, rng)
            gen = unroll(m.net, hist0, NCH, S0_, nsteps); l_sp, ls, lstd = spec_loss(gen, real); loss = l_dsm + lam * l_sp
            if not torch.isfinite(loss): bad += 1; continue
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.net.parameters(), 1.0); opt.step()
            with torch.no_grad():
                for pe, pn in zip(m.ema.parameters(), m.net.parameters()): pe.mul_(0.99).add_(pn, alpha=0.01)
            hist_log.append((l_dsm.item(), ls, lstd))
            if it in (4, 49) or it % 250 == 0 or it == steps - 1:
                a = np.mean(hist_log[-50:], 0); el = time.time() - t0; print(f"  [{tag}] it {it:5d} dsm {a[0]:.3f} spec {a[1]:.3f} std {a[2]:.3f} | {el:.0f}s, est total {el / (it + 1) * steps / 60:.0f} min", flush=True)
        m.net.eval(); m.ema.eval(); torch.save(dict(net=m.net.state_dict(), ema=m.ema.state_dict()), ck); print(f"[{tag}] done, non-finite steps skipped: {bad}"); return m, hist_log
    base_dsm = dev_dsm(cor); print(f"held-out denoising loss of the base corrector: {base_dsm:.4f}")
    DAMAGE = {}
    for lam in CLFT_LAMS:
        try:
            m, _ = clft(lam); DAMAGE[lam] = dev_dsm(m) / base_dsm; print(f"[clft{lam}] held-out denoising loss ratio (fine-tuned / base): {DAMAGE[lam]:.3f}")
            run_arms(f"clft{lam}", m, names, cal_too=True, wraps=None, prefix=False)
        except Exception as e: print(f"CLFT {lam} FAILED:", repr(e)[:300])
    tagsB = ["base"] + [f"clft{l}" for l in CLFT_LAMS if any(np.isfinite(val(n, f"clft{l}_flat_v2", "D_stsp")) for n in names)]
    print("\n===== S4b: medians over systems (flat-base protocol) =====")
    for suffix in ("flat_v2", "flat_cal"):
        print(f"-- {suffix}"); print(pd.DataFrame({k: [np.nanmedian(tabof([f"{t}_{suffix}"], k).iloc[:, 0]) for t in tagsB] for k in ("D_stsp", "D_H", "kl_rg", "cd_err", "nrmse128", "stdr", "copy")}, index=tagsB).round(3).to_string())
    print("bars: h4_iaaft", {k: round(float(np.nanmedian(tabof(['h4_iaaft'], k).iloc[:, 0])), 3) for k in ("D_stsp", "D_H", "kl_rg", "cd_err")})
    for lam in CLFT_LAMS:
        a = f"clft{lam}_flat_v2"
        if not any(np.isfinite(val(n, a, "D_H")) for n in names): continue
        rH = [val(n, a, "D_H") / val(n, "base_flat_v2", "D_H") - 1 for n in names if np.isfinite(val(n, a, "D_H"))]; dS = [val(n, a, "D_stsp") - val(n, "base_flat_v2", "D_stsp") for n in names if np.isfinite(val(n, a, "D_stsp"))]
        sd_ = np.nanmedian(tabof([a], "stdr").iloc[:, 0]); ok = (np.median(rH) <= -0.25 and sum(x <= -0.25 for x in rH) >= 0.7 * len(rH) and np.median(dS) <= -1 and sum(x < 0 for x in dS) >= 0.7 * len(dS) and DAMAGE.get(lam, 9) <= 1.10 and 0.7 <= sd_ <= 1.4)
        print(f"R4b lam={lam}: D_H {np.median(rH):+.1%} (>=25% lower on {sum(x <= -0.25 for x in rH)}/{len(rH)}), D_stsp {np.median(dS):+.2f} nat ({sum(x < 0 for x in dS)}/{len(dS)} lower), held-out DSM ratio {DAMAGE.get(lam, np.nan):.3f}, stdr {sd_:.2f} -> {'POSITIVE as pre-stated' if ok else 'not met'}")
