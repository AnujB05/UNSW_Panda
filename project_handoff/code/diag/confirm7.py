"""
confirm7.py -- metrics a linear surrogate cannot trivially satisfy, honest baselines, validity checks, Halvorsen audit.   Panda only.

Why: confirm6 showed an AR(24) fit on the context matches the corrector on PSD / ACF / W1 for linear-stochastic series.  Those are second-order
statistics, so they cannot separate a nonlinear corrector from a linear surrogate.  Here we (a) add metrics that are sensitive to nonlinear structure,
(b) CHECK on each system that each metric really separates a linear surrogate from the real series (validity), and (c) add stronger classical arms.

New per-series metrics (generated TAIL vs real tail, context-normalised units, all computed by us -- compare arms, not to published numbers):
  kl_rg     state-space KL(real || generated) with Gaussian-kernel mixtures (as in lhlib; D=1 uses a delay embedding)
  sig_mmd   MMD^2 between depth-3 truncated path SIGNATURES of sliding windows (time-augmented, RBF on standardised features)
  dc_ratio  dynamical consistency: one-step squared error of a kNN one-step model fitted on REAL TRAIN series, on the generated tail / on the real tail (1 = as consistent as real)
  irrev     time-reversal asymmetry distance (normalised third moments of lag-tau increments); zero for any time-reversible linear Gaussian process
  sf_half   structure-function distance for p=0.5 (mean |log S_gen/S_real| over lags); a variogram-type path statistic, NOT a proper scoring rule
  lyap_ratio  Rosenstein lambda1 of generated tail / of real tail (chaotic systems only; noisy estimator)
  copy      copy ratio (lhlib): ~0 = copies the context
  plus the old PSD Hellinger^2, ACF distance, W1, std ratio, MSE.
Validity (no Panda needed): for each system and metric, level of  floor (real first half vs real second half),  iaaft_real (an IAAFT surrogate of the REAL tail, i.e. same
spectrum and marginal, nonlinear structure destroyed),  ar_real (AR(24) fitted on the real tail, sampled).  A metric can support a claim on a system only if
iaaft_real and ar_real are well above the floor there.
Arms: panda | v1 | v2 (sigma0 from the confirm4 selection) | recipe (arm with the best validation score2 among panda, v1, v2, ar) | parrot | ar | iaaft_ctx |
      knn (analog forecaster fitted on the train windows, run closed loop).  DynaBase is off by default: with alpha=1.006 over 3584 steps from a 512-step library it diverged (MSE ~4e5) in a stub test.
"""
import os, math, pickle, time
import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import wasserstein_distance
import corrlib as cl, lhlib as lh
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm2 as c2, confirm4 as c4, confirm6 as c6

L, K, H, TAIL = dg.L, dg.K, cf.H, dg.TAIL
LAGS_IRR = (1, 2, 4, 8)
LAGS_SF = (1, 2, 4, 8, 16, 32, 64)

# ---------------------------------------------------------------- surrogates --------------------------------------------------------------------
def iaaft(x, n_iter=60, seed=0):
    """Multichannel IAAFT: same marginal (exact) and approximately the same spectrum per channel; common random phases keep cross-channel phase relations."""
    x = np.asarray(x, np.float64); T, D = x.shape; rng = np.random.default_rng(seed)
    srt = np.sort(x, 0); F = np.fft.rfft(x, axis=0); amp = np.abs(F)
    ph = rng.uniform(0, 2 * np.pi, (F.shape[0], 1)); ph[0] = 0
    if T % 2 == 0: ph[-1] = 0
    y = np.fft.irfft(F * np.exp(1j * ph), n=T, axis=0); ar = np.arange(D)
    for _ in range(n_iter):
        y = srt[np.argsort(np.argsort(y, 0), 0), ar]
        y = np.fft.irfft(amp * np.exp(1j * np.angle(np.fft.rfft(y, axis=0))), n=T, axis=0)
    return srt[np.argsort(np.argsort(y, 0), 0), ar].astype(np.float32)

def iaaft_ctx_rollout(ctx, n_steps, seed=0):
    """Crude baseline: independent IAAFT surrogates of the 512-step context, concatenated (seams are not smoothed)."""
    n, T, D = ctx.shape; nb = int(math.ceil(n_steps / T)); out = np.zeros((n, n_steps, D), np.float32)
    for i in range(n):
        out[i] = np.concatenate([iaaft(ctx[i], 40, seed + 31 * i + b) for b in range(nb)], 0)[:n_steps]
    return out

def ar_on(x, seed=0):
    """AR(24) fitted on x [T,D] (independent channels) and sampled for len(x) steps."""
    rng = np.random.default_rng(seed); out = np.zeros_like(x, dtype=np.float32)
    for d in range(x.shape[1]):
        a, sd = c6.fit_ar(x[:, d].astype(np.float64)); out[:, d] = c6.ar_sample(a, sd, x[-c6.P_AR:, d], len(x), rng)
    return out

# ---------------------------------------------------------------- signature MMD -----------------------------------------------------------------
def _sig3(paths):
    """paths [N,W,d] -> truncated signature depth 3, flattened [N, d+d^2+d^3] (piecewise-linear path, Chen's identity)."""
    N, W, d = paths.shape; dl = np.diff(paths, axis=1)
    s1 = np.zeros((N, d)); s2 = np.zeros((N, d, d)); s3 = np.zeros((N, d, d, d))
    for t in range(W - 1):
        b1 = dl[:, t]; b2 = 0.5 * b1[:, :, None] * b1[:, None, :]; b3 = (1 / 6.0) * (b1[:, :, None, None] * b1[:, None, :, None] * b1[:, None, None, :])
        s3 = s3 + b3 + np.einsum("ni,njk->nijk", s1, b2) + np.einsum("nij,nk->nijk", s2, b1)
        s2 = s2 + b2 + np.einsum("ni,nj->nij", s1, b1)
        s1 = s1 + b1
    return np.concatenate([s1, s2.reshape(N, -1), s3.reshape(N, -1)], 1)

def sig_feats(x, W=48, stride=24):
    """x [T,D] -> signature features of sliding windows with a time channel."""
    T, D = x.shape; idx = np.arange(0, T - W + 1, stride)
    P = np.stack([x[s:s + W] for s in idx]); tt = np.broadcast_to(np.linspace(0, 1, W)[None, :, None], (len(idx), W, 1))
    return _sig3(np.concatenate([tt, P], -1))

def sig_mmd(gen, real, W=48, stride=24):
    Fg, Fr = sig_feats(gen, W, stride), sig_feats(real, W, stride)
    mu, sd = Fr.mean(0), Fr.std(0) + 1e-6; Fg, Fr = (Fg - mu) / sd, (Fr - mu) / sd
    sub = Fr[np.random.default_rng(0).choice(len(Fr), min(len(Fr), 80), replace=False)]
    d = np.sqrt(((sub[:, None] - sub[None]) ** 2).sum(-1)); bw = float(np.median(d[d > 0])) if (d > 0).any() else 1.0
    return cl._mmd2_unbiased(Fg, Fr, bws=(0.5 * bw, bw, 2 * bw))

# ---------------------------------------------------------------- one-step consistency ----------------------------------------------------------
class OneStep:
    """kNN one-step model fitted on REAL train series (context-normalised): state = last m steps, target = next step."""
    def __init__(self, train_arr, m=6, max_pairs=40000, k=5, seed=0):
        ctx, fut = cl.make_test_set(train_arr, K, L); full = np.concatenate([ctx, fut], 1); self.m, self.k = m, k
        X, Y = [], []
        for s in full:
            idx = np.arange(m, len(s) - 1, 2); X.append(np.stack([s[i - m:i].ravel() for i in idx])); Y.append(s[idx])
        X, Y = np.concatenate(X), np.concatenate(Y); rng = np.random.default_rng(seed)
        if len(X) > max_pairs: j = rng.choice(len(X), max_pairs, replace=False); X, Y = X[j], Y[j]
        self.tree, self.Y = cKDTree(X), Y
    def err(self, x, stride=2):
        idx = np.arange(self.m, len(x) - 1, stride); X = np.stack([x[i - self.m:i].ravel() for i in idx]); _, j = self.tree.query(X, k=self.k)
        pred = self.Y[j].mean(1); return float(((pred - x[idx]) ** 2).mean())

# ---------------------------------------------------------------- small statistics --------------------------------------------------------------
def irrev_stat(x):
    q = []
    for t in LAGS_IRR:
        d = x[t:] - x[:-t]; q.append(np.mean(d ** 3, 0) / (np.mean(d ** 2, 0) ** 1.5 + 1e-12))
    return np.array(q)                                                         # [lags, D]

def sf_stat(x, p=0.5):
    return np.array([np.mean(np.abs(x[t:] - x[:-t]) ** p, 0) for t in LAGS_SF])  # [lags, D]

def nl_metrics(gen, real, ctx, onestep=None, dt=None, lam=None, sv_sigma=0.15):
    """gen, real [T,D] tails.  Returns a dict of the new metrics (floats)."""
    D = gen.shape[1]; svr, svg = lh._sv(real, D), lh._sv(gen, D); sg = sv_sigma * float(svr.std())
    out = dict(kl_rg=lh.kl_gmm(svr, svg, sg), sig_mmd=sig_mmd(gen, real),
               irrev=float(np.abs(irrev_stat(gen) - irrev_stat(real)).mean()),
               sf_half=float(np.abs(np.log((sf_stat(gen) + 1e-9) / (sf_stat(real) + 1e-9))).mean()))
    out["dc_ratio"] = onestep.err(gen) / (onestep.err(real) + 1e-12) if onestep is not None else np.nan
    out["copy"] = lh.copy_ratio(gen, ctx, real)
    if lam is not None and lam > 0 and dt is not None:
        lg, lr = lh.lyap_rosenstein(gen, dt, lam), lh.lyap_rosenstein(real, dt, lam); out["lyap_ratio"] = lg / lr if (np.isfinite(lg) and np.isfinite(lr) and lr > 0) else np.nan
    else: out["lyap_ratio"] = np.nan
    return out

def all_metrics(roll, fut, ctx, onestep, dt, lam, tail=TAIL):
    """per-series dict of arrays: old metrics (cf.per_series_metrics) + new metrics on the generated tail vs the real tail."""
    per = cf.per_series_metrics(roll, fut); rows = [nl_metrics(roll[i, -tail:], fut[i, -tail:], ctx[i], onestep, dt, lam) for i in range(len(fut))]
    for k in rows[0]: per[k] = np.array([r[k] for r in rows])
    per["dc_abs"] = np.abs(np.log(np.maximum(per["dc_ratio"], 1e-9)))     # 0 = as one-step consistent as the real tail
    return per

# ---------------------------------------------------------------- validity ----------------------------------------------------------------------
NEWKEYS = ("psd_hel2", "acf_dist", "w1", "kl_rg", "sig_mmd", "dc_ratio", "irrev", "sf_half")

def validity(nm, test_arr, train_arr, dt=None, lam=None, log=print):
    """Reference levels per metric, no forecaster involved.  floor: real first half vs real second half (disjoint, 1792 each);
    iaaft_real / ar_real: surrogate of the real SECOND half vs the real first half.  Returns {metric: (floor, iaaft, ar)} (means over series)."""
    ctx, fut = cl.make_test_set(test_arr, K, L); os_ = OneStep(train_arr); n = len(fut); h = 1792
    rows = {"floor": [], "iaaft_real": [], "ar_real": []}
    for i in range(n):
        a, b = fut[i, :h], fut[i, -h:]
        for nmk, g in (("floor", b), ("iaaft_real", iaaft(b, seed=i)), ("ar_real", ar_on(b, seed=i))):
            m = dg.tail_stats(g, a); m.update(nl_metrics(g, a, ctx[i], os_, dt, lam)); rows[nmk].append(m)
    res = {k: tuple(float(np.mean([r[k] for r in rows[a]])) for a in ("floor", "iaaft_real", "ar_real")) for k in NEWKEYS}
    log(f"VALID {nm:20s} " + " | ".join(f"{k} {v[0]:.3f}/{v[1]:.3f}/{v[2]:.3f}" for k, v in res.items()))
    return res

def validity_table(V):
    rows = []
    for nm, res in V.items():
        for k, (f, ia, ar) in res.items():
            sep = lambda x: (x - f) / (abs(f) + 0.02) if k in ("kl_rg", "sig_mmd", "irrev", "sf_half", "psd_hel2", "acf_dist", "w1") else (abs(x - 1) / (abs(f - 1) + 0.1))
            rows.append(dict(system=nm, metric=k, floor=f, iaaft_real=ia, ar_real=ar, iaaft_over_floor=sep(ia), ar_over_floor=sep(ar)))
    return rows

# ---------------------------------------------------------------- arms ---------------------------------------------------------------------------
def arm_rollouts(nm, predict, cor, sel, ctx, train_arr, parrot_E=48, dynabase=False):
    arms = {"panda": cl.closed_loop(predict, ctx, K, L, h_len=H)}
    arms["v1"], _ = c4.run_arm(predict, ctx, K, cor, sel["s_v1"])
    arms["v2"], _ = c4.run_arm(predict, ctx, K, cor, sel["s_v2"], True)
    arms["parrot"] = lh.parrot_batch(ctx, K * L, parrot_E)
    arms["ar"] = c6.ar_rollout(ctx, K * L)
    arms["iaaft_ctx"] = iaaft_ctx_rollout(ctx, K * L)
    knn = cl.KNNAnalog(ctx.shape[-1], L).fit(cl.Windows(train_arr, L, H, 128, 6)); arms["knn"] = cl.closed_loop(knn.predict_batch, ctx, K, L, h_len=H)
    if dynabase and ctx.shape[-1] > 1: arms["dynabase"] = lh.dynabase_batch(ctx, K * L)
    return arms

def recipe_choice(predict, val_arr, sel):
    """Arm with the lowest validation score2 among panda / v1 / v2 / ar.  Validation series only."""
    ctx, fut = cl.make_test_set(val_arr, K, L)
    sc = {"panda": c2.score2(cf.per_series_metrics(cl.closed_loop(predict, ctx, K, L, h_len=H), fut)),
          "ar": c2.score2(cf.per_series_metrics(c6.ar_rollout(ctx, K * L), fut)),
          "v1": min(sel["t1"].values()), "v2": min(v[0] for v in sel["t2"].values())}
    return min(sc, key=sc.get), sc

# ---------------------------------------------------------------- runner -------------------------------------------------------------------------
def run_system(nm, predict, train, val, test, steps, ck_dir, out_dir, c4_dir=None, dt=None, lam=None, log=print):
    path = os.path.join(out_dir, f"c7_{nm}.pkl")
    if os.path.exists(path): log(f"C7 {nm}: loaded"); return pickle.load(open(path, "rb"))
    log(f"C7 {nm}")
    cor = cf.train_corrector(train[nm], steps, ck_path=os.path.join(ck_dir, f"edm_{nm}_{steps}.pt"), log=log)
    p4 = os.path.join(c4_dir or "", f"c4_{nm}.pkl")
    sel = pickle.load(open(p4, "rb"))["sel"] if (c4_dir and os.path.exists(p4)) else c4.select(cor, predict, val[nm], log=log)
    ctx, fut = cl.make_test_set(test[nm], K, L); os_ = OneStep(train[nm])
    arms = arm_rollouts(nm, predict, cor, sel, ctx, train[nm])
    per = {a: all_metrics(r, fut, ctx, os_, dt, lam) for a, r in arms.items()}
    choice, vsc = recipe_choice(predict, val[nm], sel); per["recipe"] = per[choice]
    floor = {k: float(np.mean(v)) for k, v in cf.floor_metrics(fut).items()}
    out = dict(per=per, floor=floor, sel={k: sel[k] for k in ("s_v1", "s_v2")}, recipe=choice, recipe_scores=vsc, n=len(fut),
               example={a: r[0, -TAIL:].copy() for a, r in arms.items()}, example_real=fut[0, -TAIL:].copy())
    pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
    log(f"   recipe -> {choice}  (val score2 { {k: round(v, 2) for k, v in vsc.items()} })")
    for a, p in per.items():
        if a == "recipe": continue
        log(f"   {nm:18s} {a:10s} kl {np.mean(p['kl_rg']):6.2f} sigmmd {np.mean(p['sig_mmd']):7.3f} dc {np.nanmean(p['dc_ratio']):6.2f} irr {np.mean(p['irrev']):.3f} sf {np.mean(p['sf_half']):.2f} "
            f"psd {np.mean(p['psd_hel2']):.3f} copy {np.mean(p['copy']):.2f} mse {np.mean(p['mse_all']):.2f}" + (f" lyap {np.nanmean(p['lyap_ratio']):.2f}" if np.isfinite(p['lyap_ratio']).any() else ""))
    return out

KEYS = ("kl_rg", "sig_mmd", "dc_ratio", "dc_abs", "irrev", "sf_half", "psd_hel2", "acf_dist", "w1", "std_ratio", "lyap_ratio", "copy", "mse_all")

def table(res):
    rows, pair = [], []
    for nm, o in res.items():
        for a, p in o["per"].items():
            rows.append(dict(system=nm, arm=a, **{k: (float(np.nanmedian(p[k])) if k in ("std_ratio", "dc_ratio") else float(np.nanmean(p[k]))) if np.isfinite(p[k]).any() else np.nan for k in KEYS}))
        for ref in ("ar", "iaaft_ctx", "knn", "panda"):
            for a in ("v1", "v2", "recipe"):
                if ref not in o["per"] or a == ref: continue
                r = dict(system=nm, pair=f"{a} vs {ref}")
                for k in ("kl_rg", "sig_mmd", "dc_abs", "irrev", "sf_half", "psd_hel2", "w1"):
                    w, d, se = cf.paired_win(o["per"][ref], o["per"][a], k); r[k + "_win"], r[k + "_diff"], r[k + "_z"] = w, d, (d / se if se and se > 0 else np.nan)
                pair.append(r)
    return rows, pair

# ---------------------------------------------------------------- optional: 10,000-step check (chaos) -----------------------------------------------
def run_long(nm, predict, cor, sel, n=4, K_long=78, seed=0, dt=None, lam=None, log=print):
    """Longer rollouts for chaotic systems: panda vs v1 vs v2.  Metrics on the last 4096 steps (burn-in discarded), against the real continuation."""
    traj = cl.simulate(nm, n, cl.CTX_STAT + K_long * L, seed); ctx, fut = cl.make_test_set(traj, K_long, L); tail = 4096; out = {}
    for a, kw in (("panda", {}), ("v1", dict(cor=cor, s0=sel["s_v1"])), ("v2", dict(cor=cor, s0=sel["s_v2"], noise_init=True))):
        roll, _ = c4.run_arm(predict, ctx, K_long, **kw)
        rows = [nl_metrics(roll[i, -tail:], fut[i, -tail:], ctx[i], None, dt, lam) | dg.tail_stats(roll[i, -tail:], fut[i, -tail:]) for i in range(n)]
        out[a] = {k: np.array([r[k] for r in rows]) for k in rows[0]}
        log(f"LONG {nm:12s} {a:6s} kl {np.mean(out[a]['kl_rg']):6.2f} psd {np.mean(out[a]['psd_hel2']):.3f} std {np.mean(out[a]['std_ratio']):.2f} lyap {np.nanmean(out[a]['lyap_ratio']):.2f}")
    return out
