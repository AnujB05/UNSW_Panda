# CELL 6 [S3] -- closed-loop corrector experiments WITHOUT retraining: protocol check, level guidance, corrector as tail after a Panda prefix.  Needs the pretrained corrector (`cor`).  ~30-60 min.  Rules in the first cell.
torch.set_num_threads(max(1, os.cpu_count() or 1))
def load_cor(path):
    m = cl.EDMCorrector(c9.L, 1, c9.H, hidden=384, depth=3, M=64, seed=0)
    st = torch.load(path); m.net.load_state_dict(st["net"]); m.ema.load_state_dict(st["ema"]); return m
if any(RUN[k] for k in ("S3", "S4a", "S4b")):
    if os.path.exists(CK_PRETRAIN): cor = load_cor(CK_PRETRAIN); print("loaded pretrained corrector", CK_PRETRAIN, "| params", cor.n_params())
    else:
        print(f"{CK_PRETRAIN} not found -> training the original recipe ({TRAIN_STEPS} steps, seed 0) first"); t0 = time.time()
        cor = c9.train_pretrain_corrector(bank, TRAIN_STEPS, ck_path=os.path.join(OUT, "ck", f"base_s0_{TRAIN_STEPS}.pt"), seed=0); print(f"trained in {time.time() - t0:.0f}s")
    cor.net.eval(); cor.ema.eval()
S0_ = 12.0                                                                                       # sigma0 of the v2 pipeline (grid top, as in confirm9)
BURN_ = 2
def calibrated(base_hook, ctx, burn=BURN_):                                                      # = the acal wrapper of V3F/G (amplitude-distribution calibration in the loop)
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
def gen_flat(model, ctx, cal=False, wrap=None, s0=S0_, seed_off=0):
    """Closed loop with a FLAT base (no Panda): every chunk is generated from the noise start at sigma0 given the last 32 samples (the v2 pipeline at sigma0=12, where Panda's chunk is erased)."""
    def base(fl, hist, k): return c9.cw_correct(model, s0, True)(fl, hist, k + seed_off)
    hook = base if wrap is None else wrap(base, ctx)
    if cal: hook = calibrated(hook, ctx)
    return cl.closed_loop(c9.flat_predict, ctx, c9.K, c9.L, h_len=c9.H, correct=hook)
def lvl_params(ctx, L=128, stride=8):
    """Per series/channel, from the CONTEXT only: chunk-mean = a + rho * (last value) + residual (sd s)."""
    n, T, D = ctx.shape; starts = list(range(32, T - L + 1, stride)); A = np.zeros((n, D)); R = np.zeros((n, D)); Sd = np.zeros((n, D))
    for i in range(n):
        for d in range(D):
            h = ctx[i, [s - 1 for s in starts], d]; m = np.array([ctx[i, s:s + L, d].mean() for s in starts]); X = np.stack([np.ones_like(h), h], 1)
            w = np.linalg.lstsq(X, m, rcond=None)[0]; A[i, d], R[i, d], Sd[i, d] = w[0], w[1], max(float((m - X @ w).std()), 1e-3)
    return A, R, Sd
def lvl_wrap(kappa):
    """Level guidance: if a generated chunk's mean lies more than kappa residual-sds from the in-context conditional mean (given the last value), pull the EXCESS back (smooth half-cosine ramp, so the seam is untouched)."""
    def wrap(base, ctx):
        A, R, Sd = lvl_params(ctx)
        def f(fl, hist, k):
            o = base(fl, hist, k); tgt = A + R * hist[:, -1, :]; d = o.mean(1) - tgt; ex = d - np.clip(d, -kappa * Sd, kappa * Sd)
            ramp = (0.5 - 0.5 * np.cos(np.pi * np.arange(o.shape[1]) / (o.shape[1] - 1)))[None, :, None]
            return (o - ramp * ex[:, None, :]).astype(np.float32)
        return f
    return wrap
def gen_prefix_tail(model, nm, n_prefix_chunks=4, cal=False):
    """Panda prefix (cached) then the corrector continues closed-loop from the extended context (flat base)."""
    S = R1[nm]; pre = S["arms"]["panda"][:, :n_prefix_chunks * c9.L]; ctx2 = np.concatenate([S["ctx"], pre], 1)
    K2 = c9.K - n_prefix_chunks; hook = c9.cw_correct(model, S0_, True)
    if cal: hook = calibrated(hook, S["ctx"])
    tail = cl.closed_loop(c9.flat_predict, ctx2, K2, c9.L, h_len=c9.H, correct=hook)
    return np.concatenate([pre, tail], 1)
def run_arms(tag, model, nms, cal_too=True, wraps=None, prefix=True, label=None):
    """Evaluate `model` under the flat-base protocol on each system; arms are named f'{tag}_flat_v2', f'{tag}_flat_cal', f'{tag}_lvl_k<kappa>', f'{tag}_h4cor'."""
    for nm in nms:
        S = R1[nm]; t0 = time.time(); done = []
        todo = [(f"{tag}_flat_v2", lambda: gen_flat(model, S["ctx"]))]
        if cal_too: todo.append((f"{tag}_flat_cal", lambda: gen_flat(model, S["ctx"], cal=True)))
        for kp, w in (wraps or {}).items(): todo.append((f"{tag}_lvl_k{kp}", (lambda w=w: gen_flat(model, S["ctx"], wrap=w))))
        if prefix and "panda" in S["arms"]: todo.append((f"{tag}_h4cor", lambda: gen_prefix_tail(model, nm, 4)))
        for arm, fn in todo:
            if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
            try: eval_new(nm, arm, fn()); done.append(arm)
            except Exception as e: print(f"  FAILED {arm} on {nm}: {repr(e)[:160]}")
        if done: print(f"{nm:28s} {time.time() - t0:5.0f}s  " + " ".join(f"{a.split('_', 1)[1]}: D_stsp {val(nm, a, 'D_stsp'):.2f} D_H {val(nm, a, 'D_H'):.3f}" for a in done), flush=True)
if RUN["S3"]:
    KAPS = (0.5, 1.0, 2.0)
    print("===== S3: base corrector under the flat-base protocol, level guidance, Panda-prefix + corrector tail =====")
    run_arms("base", cor, names, cal_too=True, wraps={k: lvl_wrap(k) for k in KAPS}, prefix=True)
    A3 = ["base_flat_v2", "base_flat_cal", "v2_ref", "acal_ref"] + [f"base_lvl_k{k}" for k in KAPS] + ["base_h4cor", "h4_iaaft", "iaaft"]
    A3 = [a for a in A3 if any(np.isfinite(val(n, a, "D_stsp")) for n in names)]; MS3 = ["D_stsp", "D_H", "kl_rg", "cd_err", "nrmse128", "nrmse512", "vpt", "stdr", "copy"]
    print("\nmedians over systems (n = systems where the arm exists):"); print(pd.DataFrame({k: [np.nanmedian(tabof([a], k).iloc[:, 0]) for a in A3] for k in MS3}, index=A3).assign(n=[int(np.isfinite(tabof([a], "D_stsp").iloc[:, 0]).sum()) for a in A3]).round(3).to_string())
    sh = [n for n in names if np.isfinite(val(n, "base_flat_v2", "D_stsp")) and np.isfinite(val(n, "v2_ref", "D_stsp"))]
    rel = lambda k: np.nanmedian([abs(val(n, "base_flat_v2", k) / val(n, "v2_ref", k) - 1) for n in sh])
    print(f"\nR3a (protocol check, pre-stated): base_flat_v2 within 15% of the stored v2_ref (Panda base, sigma0=12) on median |relative difference| of D_stsp, D_H, kl_rg: {rel('D_stsp'):.2f}, {rel('D_H'):.2f}, {rel('kl_rg'):.2f} on {len(sh)} systems ->",
          "OK, flat-base arms stand in for the stored pipeline" if max(rel('D_stsp'), rel('D_H'), rel('kl_rg')) <= 0.15 else "NOT within 15%: read S3/S4 only relative to base_flat_v2, not to v2_ref")
    for kp in KAPS:
        a = f"base_lvl_k{kp}"; rD = [val(n, a, "D_H") / val(n, "base_flat_v2", "D_H") - 1 for n in names if np.isfinite(val(n, a, "D_H"))]; rS = [val(n, a, "D_stsp") - val(n, "base_flat_v2", "D_stsp") for n in names if np.isfinite(val(n, a, "D_stsp"))]
        print(f"  {a}: D_H relative change median {np.median(rD):+.1%} (improved >= 20% on {sum(x <= -0.2 for x in rD)}/{len(rD)}), D_stsp change median {np.median(rS):+.2f} nat ({sum(x < 0 for x in rS)}/{len(rS)} lower)")
    print("R3b (pre-stated): level guidance matters if some kappa lowers D_H by >= 20% on >= 70% of systems (prediction from the band shares: it does not).")
    w, n_, p, ci, md = paired_tab("h4_iaaft", "base_h4cor", "D_stsp"); w2, n2, p2, ci2, md2 = paired_tab("h4_iaaft", "base_h4cor", "D_H")
    print(f"R3c (pre-stated): Panda-prefix + corrector tail beats Panda-prefix + IAAFT tail on D_stsp AND D_H on >= 70% of systems?  D_stsp {w}/{n_} (median diff {md:+.2f}), D_H {w2}/{n2} ({md2:+.3f}) ->",
          "YES" if (n_ and w >= 0.7 * n_ and w2 >= 0.7 * n2) else "NO (expected: the corrector tail was worse than the IAAFT tail in every earlier comparison)")
