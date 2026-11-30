# CELL 8 [E] -- rollouts of every model on the dev systems + the pointwise column.  Resumable.  Arms (per model tag):
#   <tag>_flatcal : the deployed generator regime (sigma0 = 12 erases the flat base; given the last h samples; in-loop quantile amplitude calibration after a 2-chunk burn-in) = the acal recipe, no Panda in the loop
#   <tag>_h4cor   : Panda's first 4 chunks (cached), then THIS corrector continues closed loop (+ calibration) -> the like-for-like challenger of h4_iaaft (Panda in the loop)
#   pointwise (chunk 1 only, cached Panda chunk): gentle refinement of Panda's chunk at sigma0 = 0.1 (one-shot Tweedie, and SDEdit-ODE), and a MEAN read-out = average of NS_MEAN generator samples (a deterministic forecast) -> MSE ratio vs raw Panda and vs hold at h = 32/64/96/128
# Scope: pooled models run on every dev system; a family model runs on every dev system for flatcal (cross-family transfer) but h4cor/pointwise only in-family; its matched random-group control runs in-family only.  mv (cross-channel) models run on the D=3 dev systems.
if RUN["E"]:
    S0_, BURN_, PW_H = 12.0, 2, (32, 64, 96, 128)
    def calibrated(base_hook, ctx, burn=BURN_):                                                      # = the acal wrapper (amplitude-distribution calibration in the loop), unchanged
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
    def hook_for(model, chan, s0, noise_init=True):
        if chan == "ci": return c9.cw_correct(model, s0, noise_init)
        def f(fl, hist, k): return model.correct(fl, hist, mode="ode", sigma0=s0, seed=7 + k, noise_init=noise_init)
        return f
    def gen_flat(model, chan, ctx, cal=True):
        hook = hook_for(model, chan, S0_, True); hook = calibrated(hook, ctx) if cal else hook
        return cl.closed_loop(c9.flat_predict, ctx, c9.K, c9.L, h_len=model.h_len, correct=hook)
    def gen_prefix_tail(model, chan, nm, n_prefix=4, cal=True):
        S = R1[nm]; pre = S["arms"]["panda"][:, :n_prefix * c9.L]; ctx2 = np.concatenate([S["ctx"], pre], 1); hook = hook_for(model, chan, S0_, True); hook = calibrated(hook, S["ctx"]) if cal else hook
        tail = cl.closed_loop(c9.flat_predict, ctx2, c9.K - n_prefix, c9.L, h_len=model.h_len, correct=hook); return np.concatenate([pre, tail], 1)
    def cw_run(model, chan, fl, hist, **kw):
        if chan == "mv": return model.correct(fl, hist, **kw)
        B, Lc, D = fl.shape; a = np.ascontiguousarray(fl.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1))
        return model.correct(a, h, **kw).reshape(B, D, Lc).transpose(0, 2, 1)
    def mean_readout(model, chan, hist, ns=NS_MEAN):
        B, H_, D = hist.shape
        if chan == "mv": return model.posterior_samples(hist, n_samples=ns, sigma_start=S0_, mode="ode", seed=11).mean(0)
        h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, H_, 1)); s = model.posterior_samples(h, n_samples=ns, sigma_start=S0_, mode="ode", seed=11)
        return s.mean(0)[..., 0].reshape(B, D, -1).transpose(0, 2, 1)
    PW1 = {}
    def pw1(model, chan, tag, nm):
        f = os.path.join(OUT, "pw1", f"{tag}__{nm}.pkl")
        if (tag, nm) in PW1: return PW1[(tag, nm)]
        if os.path.exists(f): PW1[(tag, nm)] = pickle.load(open(f, "rb")); return PW1[(tag, nm)]
        S = R1[nm]; ctx, fut = S["ctx"], S["fut"]; P1 = S["arms"]["panda"][:, :c9.L]; hist = ctx[:, -model.h_len:, :]; sd = ctx.std(1, keepdims=True) + 1e-6
        outs = dict(panda=P1, hold=np.repeat(ctx[:, -1:, :], c9.L, 1), tw01=cw_run(model, chan, P1, hist, mode="tweedie", sigma0=0.1),
                    ode01=cw_run(model, chan, P1, hist, mode="ode", sigma0=0.1, noise_init=True, seed=7), meanread=mean_readout(model, chan, hist))
        res = {k: {h: np.mean(((_clean(v)[:, :h] - fut[:, :h]) / sd) ** 2, (1, 2)) for h in PW_H} for k, v in outs.items()}
        pickle.dump(res, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f); PW1[(tag, nm)] = res; return res
    def eval_scope(train, chan):
        base = [n for n in names if (chan == "ci" or R1[n]["D"] == 3)]
        if train == "pooled": return base, base
        fk = next(fk for fk in FAMS if train in (fk, RANDS[fk])); inn = [n for n in base if n in FAM[fk]["dev_in"]]
        return (base, inn) if train == fk else (inn, inn)
    n_roll = sum(len(eval_scope(t, c)[0]) + len(eval_scope(t, c)[1]) for (t, h, c) in ZOO) * len(SEEDS)
    print(f"{n_roll} rollouts to evaluate (each = 28 chunks closed loop + the standard metrics; roughly 0.5-1 min each on a CPU) -- already-cached arms are skipped")
    for seed in SEEDS:
        for (t, h, c) in ZOO:
            model = get_model(t, h, c, seed); tag = tag_of(t, h, c, seed); flat_s, h4_s = eval_scope(t, c)
            for nm in flat_s:
                S = R1[nm]; t0 = time.time(); done = []
                todo = [(f"{tag}_flatcal", lambda: gen_flat(model, c, S["ctx"]))]
                if nm in h4_s: todo.append((f"{tag}_h4cor", lambda: gen_prefix_tail(model, c, nm)))
                for arm, fn in todo:
                    if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
                    try: eval_new(nm, arm, fn()); done.append(arm)
                    except Exception as e: print(f"  FAILED {arm} on {nm}: {repr(e)[:200]}")
                if nm in h4_s:
                    try: pw1(model, c, tag, nm)
                    except Exception as e: print(f"  FAILED pointwise {tag} on {nm}: {repr(e)[:200]}")
                if done: print(f"{nm:28s} {time.time() - t0:5.0f}s  " + " ".join(f"{a.split('_')[-1]}: D_stsp {val(nm, a, 'D_stsp'):.2f} D_H {val(nm, a, 'D_H'):.3f}" for a in done) + f"   [{tag}]", flush=True)
    print("evaluation done")
