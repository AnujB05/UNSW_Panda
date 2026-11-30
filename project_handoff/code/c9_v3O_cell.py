# ======================= CELL V3O (v2: in-context dynamics baseline, NVAR = next-generation reservoir computing, fitted on the 512-step context only; no network training; ~2-3 min per dev system per view; resumable) =======================
# Question: does ANY non-copying generator reach low dc_abs (i.e. stay on the attractor's local flow) while keeping IAAFT-level statistics?  V3L/V3N: IAAFT, AR and the corrector sit 4-7 nats above the floor; only parrot (a copier) is near it.
# Method follows Gauthier, Bollt, Griffith, Barbosa 2021 (arXiv 2106.07688):  features = [c, k delayed states (spacing s), polynomial monomials of them], ridge (Tikhonov) regression, target = increment x_{t+1}-x_t (their Eq. 11), free-run.
# What the paper uses:  Lorenz63 k=2, s=1, quadratic, c included, dt giving ~40 samples per Lyapunov time, 400 training points, alpha 2.5e-6, noise-free data;  double-scroll: cubic-only odd monomials (no c) because of odd symmetry, 62 features;
#   noisy data needs a MUCH larger alpha (1.4e-2 in their Supplement).  Their own heuristic: training size must exceed (#features x dimension) (84 for Lorenz63; error saturates near ~250 points); too-small dt visits only a small part of the attractor, too-large dt needs higher-order features.
# Changes in this version, taken from that paper:  (i) feature sets 'q' = c+linear+quadratic and 'c' = linear+cubic (no c, paper Eq. 10);  (ii) k=1 (no delays) allowed;  (iii) ridge grid extended to 1e-1;
#   (iv) a parameter budget  n_features x D <= 300  (their 'parameters < data' heuristic, instead of my earlier per-feature cap);  (v) samples-per-Lyapunov-time (1/(lam*dt)) recorded per system as a covariate;  (vi) chosen configs recorded.
# Per series the configuration (k in {1,2,3,4}, s in {1,2,4,8}, set in {q,c}, ridge) is chosen INSIDE the context only: fit on steps < 400, score = mean squared 32-step free-run error from rolling origins 400..480; then refit on all 512 steps.
# Divergence guard (NOT in the paper): if a state leaves [min - range, max + range] of the context (or is non-finite) restart from a random delay window of the context (counted); > 50 restarts -> remainder filled with the context mean and the series flagged 'failed'.
# What the paper does NOT establish for us: its tests are noise-free simulations of 3-D systems with hand-picked dt, k, s, alpha and training length; long-run 'climate' is checked only qualitatively (unstable steady states, a return map) on Lorenz63; no state-space KL, no one-step consistency, no 3584-step rollouts from 512 noisy samples, no unknown dt.
# Views: 'full' (all channels) and 'ch0' (first channel, delay embedding only).  Arms: nvar, iaaft (skeleton), Panda's NRMSE as reference.
# Pre-stated reading (dev only; iaaft = the numbers from V3N):
#   GO      : nvar dc_abs lower than iaaft by >= 1 nat on >= 7/10 systems AND median kl_rg <= 1.15 x iaaft AND copy >= 0.5 AND median restarts per series <= 1 AND failed share <= 10%.
#   PARTIAL : dc_abs better by >= 1 nat on >= 7/10 but kl_rg > 1.15 x iaaft -> dynamics info is in the context but the invariant measure is off (calibration/projection on top is the next test).
#   FAIL    : dc_abs better by >= 1 nat on < 7/10 -> no cheap in-context dynamics fit reaches the local flow at 512 samples; the 'diagnostic' framing gets stronger.  Read failures against samples-per-Lyapunov-time (paper: ~40 needed) before concluding.
#   Side readout: nvar NRMSE at 128/256/512 vs Panda (0.512/0.720/0.855 in V3K).
import glob, os, pickle, itertools, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); UNI = globals().get("V3O_UNI", True)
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
def _kl(real, gen):
    D = real.shape[1]; a, b = c7.lh._sv(real, D), c7.lh._sv(gen, D); return float(c7.lh.kl_gmm(a, b, 0.15 * float(a.std())))
def _klc(real, gen): return float(np.mean([_kl(real[:, c:c + 1], gen[:, c:c + 1]) for c in range(real.shape[1])]))
def _xcs(x, lags=(0, 4, 16)): z = (x - x.mean(0)) / (x.std(0) + 1e-9); T = len(z); return [z[l:].T @ z[:T - l] / (T - l) for l in lags]
def _xc(real, gen):
    D = real.shape[1]
    if D < 2: return np.nan
    off = ~np.eye(D, dtype=bool); return float(np.mean([np.abs(a - b)[off].mean() for a, b in zip(_xcs(real), _xcs(gen))]))
def _nr(x, f, H): sd = f.std(1, keepdims=True) + 1e-9; return float(np.median(np.sqrt((((x[:, :H] - f[:, :H]) / sd) ** 2).mean((1, 2)))))
def run_view(r, view):
    path = os.path.join(DEV_OUT, f"nvar2_{view}_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); T = c9.K * c9.L; TL = c7.TAIL
    if view == "ch0": ctx, fut, judge = ctx[:, :, :1], fut[:, :, :1], judge[:, :, :1]
    os_ = c7.OneStep(judge); res = [nvar_series(ctx[i], T, seed=i) for i in range(len(ctx))]; xn = np.stack([a[0] for a in res]); sur = c7.iaaft_ctx_rollout(ctx, T)
    lam_, dt_ = r.get("lam"), r.get("dt"); ppl = float(1.0 / (lam_ * dt_)) if (lam_ and dt_ and lam_ > 0) else np.nan
    cfgs = [a[1] for a in res]
    row = dict(system=r["name"], view=view, D=int(ctx.shape[-1]), ppl=ppl, restarts=float(np.median([a[2] for a in res])), failed=float(np.mean([a[3] for a in res])),
               share_cubic=float(np.mean([c[2] == "c" for c in cfgs])), med_k=float(np.median([c[0] for c in cfgs])), med_s=float(np.median([c[1] for c in cfgs])), med_lam=float(np.median([c[3] for c in cfgs])))
    for nm, x in (("nvar", xn), ("iaaft", sur)):
        m = c7.all_metrics(x, fut, ctx, os_, r["dt"], None if view == "ch0" else r["lam"])
        for k in ("kl_rg", "dc_abs", "irrev", "sig_mmd", "copy"): row[f"{nm}:{k}"] = float(np.median(m[k]))
        row[f"{nm}:dc_signed"] = float(np.median([np.log(os_.err(x[i, -TL:]) / (os_.err(fut[i, -TL:]) + 1e-12) + 1e-12) for i in range(len(fut))]))
        row[f"{nm}:kl_chan"] = float(np.median([_klc(fut[i, -TL:], x[i, -TL:]) for i in range(len(fut))]))
        xs = [_xc(fut[i, -TL:], x[i, -TL:]) for i in range(len(fut))]; row[f"{nm}:xc_err"] = float(np.nanmedian(xs)) if not np.all(np.isnan(xs)) else np.nan
        for H in (128, 256, 512): row[f"{nm}:nrmse{H}"] = _nr(x, fut, H)
    pickle.dump(row, open(path, "wb")); print(view, row["system"], "ppl %.0f | kl nvar/iaaft %.2f/%.2f  dc %.2f/%.2f  restarts %.0f failed %.2f | k %.0f s %.0f cubic %.2f" % (ppl, row["nvar:kl_rg"], row["iaaft:kl_rg"], row["nvar:dc_abs"], row["iaaft:dc_abs"], row["restarts"], row["failed"], row["med_k"], row["med_s"], row["share_cubic"]), flush=True); return row
MN = ("kl_rg", "dc_abs", "dc_signed", "irrev", "sig_mmd", "xc_err", "kl_chan", "copy", "nrmse128", "nrmse256", "nrmse512")
for view in (("full", "ch0") if UNI else ("full",)):
    dO = pd.DataFrame([run_view(r, view) for r in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy"))])
    print(f"\n===== view {view} (n={len(dO)} systems; medians; dc_abs lower better, dc_signed + = rougher than real) =====")
    print(pd.DataFrame({m: {a: dO[f"{a}:{m}"].median() for a in ("nvar", "iaaft")} for m in MN}).round(3).to_string())
    n_dc = int(((dO["iaaft:dc_abs"] - dO["nvar:dc_abs"]) >= 1.0).sum()); klr = dO["nvar:kl_rg"].median() / dO["iaaft:kl_rg"].median()
    print(f"nvar vs iaaft: dc_abs lower by >= 1 nat on {n_dc}/{len(dO)} systems | median kl_rg ratio {klr:.2f} | copy (median) {dO['nvar:copy'].median():.2f} | restarts per series (median over systems) {dO['restarts'].median():.1f} | failed share {dO['failed'].mean():.2f}")
    print("per system  dc_abs nvar/iaaft, samples per Lyapunov time (paper: ~40 works), kl nvar/iaaft:", {s[:10]: (round(a, 2), round(b, 2), round(p) if np.isfinite(p) else None, round(k1, 2), round(k2, 2)) for s, a, b, p, k1, k2 in zip(dO["system"], dO["nvar:dc_abs"], dO["iaaft:dc_abs"], dO["ppl"], dO["nvar:kl_rg"], dO["iaaft:kl_rg"])})
    print("chosen configs (median k, median s, share cubic, median ridge):", {s[:10]: (r_.med_k, r_.med_s, round(r_.share_cubic, 2), r_.med_lam) for s, r_ in zip(dO["system"], dO.itertuples())})
    print("Panda reference (V3K, full view): NRMSE 128/256/512 = 0.512 / 0.720 / 0.855")
