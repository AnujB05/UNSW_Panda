# CELL 6 -- run controls + baselines on the dev systems (resumable: one pickle per system in OUT).  Panda closed loop is the slow part (~30-60 s per system on CPU).
def load_ref(name, shape):
    out = {}
    for d in REF_DIRS:
        for nm in ("v2", "acal"):
            p = os.path.join(d, f"roll_{nm}_{name}.npy")
            if os.path.exists(p):
                a = np.load(p)
                if a.shape == shape: out[nm + "_ref"] = a
    return out
def run_p0(r):
    path = os.path.join(OUT, f"p0_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    t0 = time.time(); test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); n, _, D = ctx.shape; os_ = c7.OneStep(judge)
    refs = []
    for i in range(n):
        cd, rad = corr_dim(fut[i, -TAIL_:]); refs.append((rad, cd))
    arms = dict(make_controls(test, judge, ctx, fut))
    arms["panda"] = cl.closed_loop(predictors["panda"], ctx, c9.K, c9.L, h_len=c9.H)
    arms["parrot"] = lh.parrot_batch(ctx, T_, 48)
    for s in range(N_SEEDS): arms[f"iaaft_s{s}"] = c7.iaaft_ctx_rollout(ctx, T_, seed=s)
    if knn_cw is not None: arms["knn"] = cl.closed_loop(c9.cw_predict(knn_cw.predict_batch), ctx, c9.K, c9.L, h_len=c9.H)
    if DM is not None:
        try: arms["dynamix"] = dynamix_forecast(ctx, T_)
        except Exception as e: print("  dynamix failed on", r["name"], repr(e)[:120])
    arms.update(load_ref(r["name"], (n, T_, D)))
    per = {a: eval_arm(_clean(x), fut, ctx, os_, r["dt"], r["lam"], refs) for a, x in arms.items()}
    out = dict(name=r["name"], D=D, n=n, per=per, secs=time.time() - t0, lam=r["lam"])
    pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
    print(f"{r['name']:28s} D={D} {out['secs']:.0f}s | D_stsp: " + " ".join(f"{a}:{np.nanmedian(p['D_stsp']):.2f}" for a, p in per.items() if not a.startswith("ctl_floorB")), flush=True)
    return out
P0 = []
for r in dev:
    try: P0.append(run_p0(r))
    except Exception as e: print("FAILED", r["name"], repr(e)[:200])
print("done:", len(P0), "of", len(dev), "systems")
