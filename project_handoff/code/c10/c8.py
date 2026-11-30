# CELL 8 -- cache full rollouts per system (resumable).  Panda is the slow part.
P1D = os.path.join(OUT, "p1"); os.makedirs(P1D, exist_ok=True); R1 = {}
def cached(name, nm, fn):
    p = os.path.join(P1D, f"{nm}_{name}.npy")
    if os.path.exists(p): return np.load(p)
    x = _clean(fn()); np.save(p, x); return x
for r in dev:
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); n, _, D = ctx.shape; nm = r["name"]; t0 = time.time()
    arms = {"panda": cached(nm, "panda", lambda: cl.closed_loop(predictors["panda"], ctx, c9.K, c9.L, h_len=c9.H)),
            "parrot": cached(nm, "parrot", lambda: lh.parrot_batch(ctx, T_, 48)),
            "iaaft": cached(nm, "iaaft", lambda: c7.iaaft_ctx_rollout(ctx, T_, seed=0)),
            "hold": np.repeat(ctx[:, -1:, :], T_, 1).astype(np.float32)}
    if DM is not None: arms["dynamix"] = cached(nm, "dynamix", lambda: dynamix_forecast(ctx, T_))
    arms.update({k: _clean(v) for k, v in load_ref(nm, (n, T_, D)).items()})
    R1[nm] = dict(ctx=ctx, fut=fut, D=D, dt=r["dt"], lam=r["lam"], judge=judge, arms=arms)
    print(f"{nm:28s} D={D} {time.time() - t0:5.0f}s arms: {list(arms)}", flush=True)
