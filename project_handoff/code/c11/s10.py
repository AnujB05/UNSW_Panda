# CELL 9 [S5] -- in-context NVAR (next-generation reservoir computing; V3O code, unchanged selection) through the standard estimators, plus two additions:
#   nvar        = V3O's free run with restart guard (replicates the earlier arm under the P0 estimators)
#   nvar_noisy  = the same fitted model with DYNAMIC NOISE: each step adds N(0, (gamma * s_res)^2), s_res = one-step residual sd on the context (turns the deterministic, often unstable free-run into a stochastic generator)
#   h4_nvar     = Panda's first 4 chunks, then the (noisy) NVAR continues from the end of that prefix
# Rules in the first cell.  ~2-3 min per system.
import itertools
KS, SS, SETS, LAMS, VAL_H, VAL_ORIG, MAX_PARAMS, MAX_RESTART = (1, 2, 3, 4), (1, 2, 4, 8), ("q", "c"), (1e-8, 1e-6, 1e-4, 1e-2, 1e-1), 32, range(400, 480, 16), 300, 50
_IDX = {}
def _idx(n, order):
    if (n, order) not in _IDX: _IDX[(n, order)] = np.array(list(itertools.combinations_with_replacement(range(n), order)))
    return _IDX[(n, order)]
def _feats(Z, fs):                                                      # Z [N, n] delay vectors -> features [N, F]
    n = Z.shape[1]
    if fs == "q": i = _idx(n, 2); return np.concatenate([np.ones((len(Z), 1)), Z, Z[:, i[:, 0]] * Z[:, i[:, 1]]], 1)
    i = _idx(n, 3); return np.concatenate([Z, Z[:, i[:, 0]] * Z[:, i[:, 1]] * Z[:, i[:, 2]]], 1)
def _nfeat(n, fs): return 1 + n + n * (n + 1) // 2 if fs == "q" else n + n * (n + 1) * (n + 2) // 6
def _build(x, k, s, fs):
    t0 = (k - 1) * s; ts = np.arange(t0, len(x) - 1); Z = np.concatenate([x[ts - j * s] for j in range(k)], 1); return _feats(Z, fs), x[ts + 1] - x[ts]
def _fit(X, Y, lam): return np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)
def _next(W, win, k, s, fs): z = np.concatenate([win[-1 - j * s] for j in range(k)])[None]; return win[-1] + _feats(z, fs)[0] @ W
def _free_run(W, hist0, k, s, fs, nsteps, lo, hi, ctx, rng, restart=True):
    t0 = (k - 1) * s; D = hist0.shape[1]; buf = np.zeros((t0 + 1 + nsteps, D)); buf[:t0 + 1] = hist0[-(t0 + 1):]; r = hi - lo; i = t0 + 1; nres = 0
    while i < len(buf):
        nxt = _next(W, buf[i - t0 - 1:i], k, s, fs)
        if (not np.all(np.isfinite(nxt))) or np.any(nxt < lo - r) or np.any(nxt > hi + r):
            if not restart: return None, 0, False
            nres += 1
            if nres > MAX_RESTART: buf[i:] = ctx.mean(0); return buf[t0 + 1:], nres, True
            u = int(rng.integers(t0, len(ctx) - 1)); buf[i - t0 - 1:i] = ctx[u - t0:u + 1]; continue
        buf[i] = nxt; i += 1
    return buf[t0 + 1:], nres, False
def nvar_series(x, nsteps, seed=0):
    x = x.astype(np.float64); D = x.shape[1]; lo, hi = x.min(0), x.max(0); rng = np.random.default_rng(seed); best = (np.inf, None)
    for k in KS:
        for s in (SS if k > 1 else (1,)):
            for fs in SETS:
                n = D * k
                if _nfeat(n, fs) * D > MAX_PARAMS or (k - 1) * s > 60: continue
                X, Y = _build(x[:400], k, s, fs)
                for lam in LAMS:
                    W = _fit(X, Y, lam); errs = []
                    for v in VAL_ORIG:
                        out, _, _ = _free_run(W, x[:v + 1], k, s, fs, VAL_H, lo, hi, x, rng, restart=False)
                        if out is None: errs = [np.inf]; break
                        errs.append(float(((out - x[v + 1:v + 1 + VAL_H]) ** 2).mean()))
                    sc = float(np.mean(errs))
                    if sc < best[0]: best = (sc, (k, s, fs, lam))
    if best[1] is None: return np.zeros((nsteps, D), np.float32), (0, 0, "-", 0), nsteps, True
    k, s, fs, lam = best[1]; X, Y = _build(x, k, s, fs); W = _fit(X, Y, lam); out, nres, failed = _free_run(W, x, k, s, fs, nsteps, lo, hi, x, rng); return out.astype(np.float32), best[1], nres, failed

GAMMA = 1.0
def nvar_arms(x, nsteps, prefix=None, seed=0):
    """x [512,D] context -> dict of rollouts [nsteps,D] and diagnostics.  The configuration is selected inside the context only (as in V3O)."""
    out_det, cfg, nres, failed = nvar_series(x, nsteps, seed=seed)
    if cfg[2] == "-": return dict(nvar=out_det, nvar_noisy=out_det, h4_nvar=None, cfg=cfg, restarts=nres, failed=True, noisy_failed=True)
    k, s, fs, lam = cfg; x64 = x.astype(np.float64); X, Y = _build(x64, k, s, fs); W = _fit(X, Y, lam); sres = (Y - X @ W).std(0); lo, hi = x64.min(0), x64.max(0); rng = np.random.default_rng(seed + 1)
    t0 = (k - 1) * s
    def run_noisy(hist0, n):
        D = hist0.shape[1]; buf = np.zeros((t0 + 1 + n, D)); buf[:t0 + 1] = hist0[-(t0 + 1):]; r = hi - lo; i = t0 + 1; nres_ = 0
        while i < len(buf):
            nxt = _next(W, buf[i - t0 - 1:i], k, s, fs) + GAMMA * sres * rng.standard_normal(D)
            if (not np.all(np.isfinite(nxt))) or np.any(nxt < lo - r) or np.any(nxt > hi + r):
                nres_ += 1
                if nres_ > MAX_RESTART: buf[i:] = x64.mean(0); return buf[t0 + 1:], nres_, True
                u = int(rng.integers(t0, len(x64) - 1)); buf[i - t0 - 1:i] = x64[u - t0:u + 1]; continue
            buf[i] = nxt; i += 1
        return buf[t0 + 1:], nres_, False
    noisy, nres2, fail2 = run_noisy(x64, nsteps); h4 = None
    if prefix is not None:
        tail, _, _ = run_noisy(np.concatenate([x64, prefix.astype(np.float64)], 0), nsteps - len(prefix)); h4 = np.concatenate([prefix, tail], 0)
    return dict(nvar=out_det, nvar_noisy=noisy.astype(np.float32), h4_nvar=(h4.astype(np.float32) if h4 is not None else None), cfg=cfg, restarts=nres, failed=failed, noisy_restarts=nres2, noisy_failed=fail2)
if RUN["S5"]:
    S5n = names[:NVAR_MAX_SYS] if NVAR_MAX_SYS else names; NVD = {}
    for nm in S5n:
        S = R1[nm]; need = [a for a in ("nvar", "nvar_noisy", "h4_nvar") if not os.path.exists(os.path.join(OUT, "arms", f"{a}__{nm}.pkl"))]
        if not need: continue
        t0 = time.time(); res = [nvar_arms(S["ctx"][i], T_, prefix=(S["arms"]["panda"][i, :4 * c9.L] if "panda" in S["arms"] else None), seed=i) for i in range(len(S["ctx"]))]
        NVD[nm] = dict(restarts=float(np.median([r["restarts"] for r in res])), failed=float(np.mean([r["failed"] for r in res])), noisy_failed=float(np.mean([r["noisy_failed"] for r in res])), cubic=float(np.mean([r["cfg"][2] == "c" for r in res])))
        pickle.dump(NVD[nm], open(os.path.join(OUT, "arms", f"nvardiag__{nm}.diag"), "wb"))
        for a in need:
            if a == "h4_nvar" and any(r["h4_nvar"] is None for r in res): continue
            try: eval_new(nm, a, np.stack([r[a] for r in res]))
            except Exception as e: print(f"  FAILED {a} on {nm}: {repr(e)[:150]}")
        print(f"{nm:28s} {time.time() - t0:5.0f}s  restarts {NVD[nm]['restarts']:.0f} failed {NVD[nm]['failed']:.2f}/{NVD[nm]['noisy_failed']:.2f} | " + " ".join(f"{a}: D_stsp {val(nm, a, 'D_stsp'):.2f} D_H {val(nm, a, 'D_H'):.3f}" for a in ("nvar", "nvar_noisy", "h4_nvar")), flush=True)
    for f in glob.glob(os.path.join(OUT, "arms", "nvardiag__*.diag")): NVD[os.path.basename(f)[:-5].split("__")[1]] = pickle.load(open(f, "rb"))
    A5 = [a for a in ("nvar", "nvar_noisy", "h4_nvar", "h4_iaaft", "iaaft", "panda") if any(np.isfinite(val(n, a, "D_stsp")) for n in names)]
    print("\n===== S5: medians over systems =====")
    print(pd.DataFrame({k: [np.nanmedian(tabof([a], k).iloc[:, 0]) for a in A5] for k in ("D_stsp", "D_H", "kl_rg", "cd_err", "nrmse128", "nrmse512", "vpt", "stdr", "copy")}, index=A5).assign(n=[int(np.isfinite(tabof([a], "D_stsp").iloc[:, 0]).sum()) for a in A5]).round(3).to_string())
    if NVD: print("NVAR diagnostics (median over systems): restarts", np.median([v["restarts"] for v in NVD.values()]), "| failed share (det / noisy)", round(float(np.mean([v["failed"] for v in NVD.values()])), 2), "/", round(float(np.mean([v["noisy_failed"] for v in NVD.values()])), 2))
    for a in ("nvar", "nvar_noisy"):
        w, n_, p, ci, md = paired_tab("iaaft", a, "D_stsp"); w2, n2, p2, ci2, md2 = paired_tab("iaaft", a, "kl_rg")
        print(f"  {a} vs iaaft: D_stsp lower on {w}/{n_} (median diff {md:+.2f}), kl_rg lower on {w2}/{n2} (median diff {md2:+.2f})")
    kl_ratio = np.nanmedian(tabof(["nvar_noisy"], "kl_rg").iloc[:, 0]) / max(np.nanmedian(tabof(["iaaft"], "kl_rg").iloc[:, 0]), 1e-9); w, n_, *_ = paired_tab("iaaft", "nvar_noisy", "D_stsp"); fl = np.mean([v["noisy_failed"] for v in NVD.values()]) if NVD else np.nan
    print(f"R5 (pre-stated): nvar_noisy is a USABLE in-context dynamics base only if median kl_rg <= 1.5x iaaft AND D_stsp lower than iaaft on >= 70% of systems AND failed share <= 10%.  Observed: kl ratio {kl_ratio:.2f}, D_stsp wins {w}/{n_}, failed {fl:.2f} ->",
          "USABLE" if (kl_ratio <= 1.5 and n_ and w >= 0.7 * n_ and fl <= 0.10) else "not met (V3O's deterministic NVAR also failed on kl_rg; this tests whether dynamic noise repairs it)")
