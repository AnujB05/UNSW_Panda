# CELL 9 [F] -- purpose-trained NVAR baselines on the SAME specialised data (the reviewer's objection: "why not just fit a dynamical model on that data?").
#   nvar-pooled : one NVAR (quadratic features, delays chosen by validation) fitted on trajectories of ALL D=3 pretraining systems
#   nvar-famK   : the same fitted on the family's pretraining systems only
#   nvar-sys    : ORACLE per-system upper bound: fitted on the held-out system's OWN other trajectories (the "judge" set, never seen by any other arm) -> what abundant per-system data buys a classical model
# All run free (noisy, with a restart guard from the context's own range) from each context for 3584 steps; evaluated with the standard estimators.  ~10-20 min.
import itertools
_IDX = {}
def _idx(n, order):
    if (n, order) not in _IDX: _IDX[(n, order)] = np.array(list(itertools.combinations_with_replacement(range(n), order)))
    return _IDX[(n, order)]
def _feats(Z, fs):
    n = Z.shape[1]; i = _idx(n, 2); return np.concatenate([np.ones((len(Z), 1)), Z, Z[:, i[:, 0]] * Z[:, i[:, 1]]], 1)
def _nfeat(n): return 1 + n + n * (n + 1) // 2
def _build(x, k, s):
    t0 = (k - 1) * s; ts = np.arange(t0, len(x) - 1); Z = np.concatenate([x[ts - j * s] for j in range(k)], 1); return _feats(Z, "q"), x[ts + 1] - x[ts]
def _fit(X, Y, lam): return np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)
def _next(W, win, k, s): z = np.concatenate([win[-1 - j * s] for j in range(k)])[None]; return win[-1] + _feats(z, "q")[0] @ W
NV_KS, NV_SS, NV_LAMS, NV_MAX_PARAMS, NV_VAL_H, NV_MAXTRAJ, NV_MAX_RESTART, NV_GAMMA = (1, 2, 3), (1, 2, 4), (1e-8, 1e-6, 1e-4, 1e-2, 1e-1), 300, 64, 48, 50, 1.0
def _znorm(X):
    X = np.asarray(X, np.float64); m = X[:, :512].mean(1, keepdims=True); s = X[:, :512].std(1, keepdims=True); return (X - m) / np.where(s < 1e-6, 1.0, s)
def _roll(W, hist0, k, s, n, lo, hi):
    t0 = (k - 1) * s; D = hist0.shape[1]; buf = np.zeros((t0 + 1 + n, D)); buf[:t0 + 1] = hist0[-(t0 + 1):]; r = hi - lo
    for i in range(t0 + 1, len(buf)):
        nxt = _next(W, buf[i - t0 - 1:i], k, s)
        if (not np.all(np.isfinite(nxt))) or np.any(nxt < lo - r) or np.any(nxt > hi + r): return None
        buf[i] = nxt
    return buf[t0 + 1:]
def nvar_fit(trajs, seed=0):
    """trajs [N,T,D] raw -> dict(W,k,s,sres) or None.  Delays/ridge chosen by a free-run validation (64 steps from 4 starts) on held-out trajectories; features quadratic."""
    X = _znorm(trajs); rng = np.random.default_rng(seed); D = X.shape[-1]
    if len(X) > NV_MAXTRAJ: X = X[rng.choice(len(X), NV_MAXTRAJ, replace=False)]
    nv = max(1, len(X) // 6); tr, va = X[:-nv], X[-nv:]; lo, hi = tr.reshape(-1, D).min(0), tr.reshape(-1, D).max(0); best = (np.inf, None)
    for k in NV_KS:
        for s in (NV_SS if k > 1 else (1,)):
            if (k - 1) * s > 60 or _nfeat(D * k) * D > NV_MAX_PARAMS: continue
            B = [_build(x, k, s) for x in tr]; Xt = np.concatenate([b[0][::2] for b in B]); Yt = np.concatenate([b[1][::2] for b in B])
            for lam in NV_LAMS:
                W = _fit(Xt, Yt, lam); errs = []
                for v in va:
                    for st in (200, 600, 1000, 1400):
                        o = _roll(W, v[:st + 1], k, s, NV_VAL_H, lo, hi)
                        if o is None: errs = [np.inf]; break
                        errs.append(float(((o - v[st + 1:st + 1 + NV_VAL_H]) ** 2).mean()))
                    if errs and errs[-1] == np.inf: break
                sc = float(np.mean(errs)) if errs else np.inf
                if sc < best[0]: best = (sc, (k, s, lam))
    if best[1] is None: return None
    k, s, lam = best[1]; B = [_build(x, k, s) for x in X]; Xt = np.concatenate([b[0][::2] for b in B]); Yt = np.concatenate([b[1][::2] for b in B]); W = _fit(Xt, Yt, lam)
    return dict(W=W, k=k, s=s, lam=lam, sres=(Yt - Xt @ W).std(0), val=best[0])
def nvar_run(M, ctx, n_steps, seed=0):
    """ctx [n,512,D] normalised -> [n,n_steps,D] noisy free runs (dynamic noise = gamma * one-step residual sd; restart from a random context window when a step leaves the context's range x2)."""
    n, T, D = ctx.shape; out = np.zeros((n, n_steps, D), np.float32); W, k, s, sres = M["W"], M["k"], M["s"], M["sres"]; t0 = (k - 1) * s; nfail = 0
    for i in range(n):
        x = ctx[i].astype(np.float64); lo, hi = x.min(0), x.max(0); r = hi - lo; rng = np.random.default_rng(seed + i); buf = np.zeros((t0 + 1 + n_steps, D)); buf[:t0 + 1] = x[-(t0 + 1):]; j = t0 + 1; nres = 0
        while j < len(buf):
            nxt = _next(W, buf[j - t0 - 1:j], k, s) + NV_GAMMA * sres * rng.standard_normal(D)
            if (not np.all(np.isfinite(nxt))) or np.any(nxt < lo - r) or np.any(nxt > hi + r):
                nres += 1
                if nres > NV_MAX_RESTART: buf[j:] = x.mean(0); nfail += 1; break
                u = int(rng.integers(t0, len(x) - 1)); buf[j - t0 - 1:j] = x[u - t0:u + 1]; continue
            buf[j] = nxt; j += 1
        out[i] = buf[t0 + 1:]
    return out, nfail
if RUN["F"]:
    NVM = {}
    def nv_model(key, trajs):
        if key not in NVM: t0 = time.time(); NVM[key] = nvar_fit(trajs); print(f"[nvar] fitted {key}: " + ("FAILED (no admissible configuration)" if NVM[key] is None else f"k={NVM[key]['k']} s={NVM[key]['s']} lam={NVM[key]['lam']:.0e} val {NVM[key]['val']:.3f}") + f" ({time.time() - t0:.0f}s)", flush=True)
        return NVM[key]
    def pick(systems, per=None):
        per = per or max(1, int(math.ceil(NV_MAXTRAJ / max(1, len(systems))))); return np.concatenate([PSYS[s]["X"][:per] for s in systems], 0)
    NVF = {}
    plan = [("nvar-pooled", pick(U_ALL), [n for n in names if R1[n]["D"] == 3])] + [(f"nvar-{fk}", pick(FAM[fk]["train"]), [n for n in names if n in FAM[fk]["dev_in"] and R1[n]["D"] == 3]) for fk in FAMS]
    for arm, trajs, sysl in plan:
        M = nv_model(arm, trajs)
        for nm in sysl:
            if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
            if M is None: continue
            t0 = time.time(); x, nf = nvar_run(M, R1[nm]["ctx"], T_); NVF[(arm, nm)] = nf; eval_new(nm, arm, x); print(f"{nm:28s} {arm:12s} {time.time() - t0:4.0f}s fail {nf}/{len(x)}  D_stsp {val(nm, arm, 'D_stsp'):.2f} D_H {val(nm, arm, 'D_H'):.3f}", flush=True)
    for nm in names:                                                                                                    # oracle per-system model from the system's OWN other trajectories
        arm = "nvar-sys"
        if os.path.exists(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")): NEW[(arm, nm)] = pickle.load(open(os.path.join(OUT, "arms", f"{arm}__{nm}.pkl"), "rb")); continue
        J = R1[nm]["judge"]
        if J is None: continue
        M = nv_model(f"sys:{nm}", J)
        if M is None: continue
        t0 = time.time(); x, nf = nvar_run(M, R1[nm]["ctx"], T_); NVF[(arm, nm)] = nf; eval_new(nm, arm, x); print(f"{nm:28s} {arm:12s} {time.time() - t0:4.0f}s fail {nf}/{len(x)}  D_stsp {val(nm, arm, 'D_stsp'):.2f} D_H {val(nm, arm, 'D_H'):.3f}", flush=True)
    print("NVAR baselines done")
