"""
confirm6.py -- (1) frequency-split correction, (2) failure-mode rule, (3) context-spectrum AR surrogate baseline.
Trusted bands: from validation series, Panda's teacher-forced error/real energy per DCT band (8 bands of 16 coefficients).  band trusted if error/real < THETA (0.3).
Frequency-split correction: during the probability-flow ODE the trusted DCT coefficients are held at Panda's values (plus sigma*eps0 when started from noise, so the
  known part follows the same noise level, as in inpainting-style replacement); only the untrusted bands are generated / denoised by the corrector.  No retraining.
Failure-mode rule (validation only): over untrusted bands that carry real energy (>=1e-4 of total), median Panda/real energy ratio < 0.5 => 'missing' (start from noise: v2s),
  > 2 => 'rough' (start from the Panda chunk: v1s), else 'mixed' (v1s).  'auto' arm = the rule's choice.  Nothing about the test series is used.
AR surrogate: per channel AR(p=24) fitted on the real context (OLS + ridge, roots clipped to <0.999), sampled for the whole rollout ('ar'), and a hybrid
  'ar+panda' = Panda's trusted bands + AR-sample untrusted bands, applied chunk by chunk.
"""
import os, pickle, math
import numpy as np, torch
from scipy.fft import dct, idct
import corrlib as cl
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm2 as c2, confirm5 as c5

L, K, H, NB, THETA = dg.L, dg.K, cf.H, 8, 0.3
P_AR = 24

# ---------------------------------------------------------------- trusted bands and mode ------------------------------------------------------
def trusted_from_val(predict, val_arr, theta=THETA, n=6):
    an, _ = c5.anatomy(predict, val_arr, n)
    trusted_b = an["err"] < theta
    has = an["real_share"] >= 1e-4
    unt = (~trusted_b) & has
    med = float(np.median(an["tf"][unt])) if unt.any() else np.nan
    mode = "none" if not (~trusted_b).any() else ("missing" if med < 0.5 else ("rough" if med > 2.0 else "mixed"))
    return np.repeat(trusted_b, L // NB), trusted_b, mode, med, an

# ---------------------------------------------------------------- split corrector -------------------------------------------------------------
@torch.no_grad()
def correct_split(cor, fl, hist, s0, mask, noise_init=False, seed=0, n_steps=20):
    g = torch.Generator().manual_seed(seed)
    x, hr, hl = cor._prep(fl, hist); net = cor.ema
    c_t = net.to_coef(x); m = torch.from_numpy(mask)
    eps0 = torch.randn(c_t.shape, generator=g)
    def proj(x, s):
        c = net.to_coef(x)
        c[:, :, m] = c_t[:, :, m] + ((float(s) * eps0[:, :, m]) if noise_init else 0.0)
        return net.from_coef(c)
    if noise_init: x = net.from_coef(c_t + s0 * eps0)
    x = proj(x, s0)
    sig = cor._karras(s0, n_steps)
    for i in range(n_steps):
        s, sn = sig[i], sig[i + 1]
        d = (x - cor.D_theta(x, s, hr, hl)) / s
        xn = x + (sn - s) * d
        if sn > 0:
            d2 = (xn - cor.D_theta(xn, sn, hr, hl)) / sn
            xn = x + (sn - s) * 0.5 * (d + d2)
        x = proj(xn, sn) if sn > 0 else proj(xn, 0.0)
    return (x + hl[:, None, :]).numpy()

def split_fn(cor, s0, mask, noise_init):
    return lambda fl, h, k: correct_split(cor, fl, h, s0, mask, noise_init, seed=7 + k)

def select_split(cor, predict, val_arr, mask, g1=(1.0, 2.0, 3.0, 5.0), g2=(1.0, 2.0, 3.0, 5.0, 8.0, 12.0), log=print):
    ctx, fut = cl.make_test_set(val_arr, K, L); sc = {}
    for tag, grid, ni in (("v1s", g1, False), ("v2s", g2, True)):
        t = {}
        for s in grid:
            roll = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=split_fn(cor, s, mask, ni))
            t[s] = c2.score2(cf.per_series_metrics(roll, fut))
        sc[tag] = (min(t, key=t.get), t)
        log(f"   {tag} sigma0 scores { {k: round(v, 2) for k, v in t.items()} } -> {sc[tag][0]}")
    return sc

# ---------------------------------------------------------------- AR surrogate ---------------------------------------------------------------
def fit_ar(x, p=P_AR, ridge=1e-3):
    """x [T] -> (coefs a[p] with x_t = sum a_k x_{t-k} + e, innovation std)."""
    T = len(x); X = np.stack([x[p - k - 1:T - k - 1] for k in range(p)], 1); y = x[p:]
    a = np.linalg.solve(X.T @ X + ridge * len(y) * np.eye(p), X.T @ y)
    comp = np.zeros((p, p)); comp[0] = a; comp[1:, :-1] = np.eye(p - 1)
    rho = np.abs(np.linalg.eigvals(comp)).max()
    if rho > 0.999: a = a * (0.999 / rho) ** (np.arange(p) + 1)
    return a, float(np.std(y - X @ a))

def ar_sample(a, sd, last, n_steps, rng):
    """last [p] most recent values (oldest first) -> n_steps samples."""
    p = len(a); buf = list(last[-p:]); out = np.empty(n_steps)
    for t in range(n_steps):
        v = float(np.dot(a, buf[::-1][:p])) + sd * rng.normal(); out[t] = v; buf.append(v); buf = buf[-p:]
    return out

def ar_rollout(ctx, n_steps, seed=0):
    rng = np.random.default_rng(seed); n, T, D = ctx.shape; out = np.zeros((n, n_steps, D), np.float32)
    for i in range(n):
        for d in range(D):
            a, sd = fit_ar(ctx[i, :, d].astype(np.float64)); out[i, :, d] = ar_sample(a, sd, ctx[i, -P_AR:, d], n_steps, rng)
    return out

def ar_hybrid_fn(ctx0, mask, seed=0):
    n, _, D = ctx0.shape; fits = [[fit_ar(ctx0[i, :, d].astype(np.float64)) for d in range(D)] for i in range(n)]; rng = np.random.default_rng(seed)
    def f(fl, hist, k):
        out = np.empty_like(fl)
        for i in range(n):
            hl = hist[i, -1:, :]
            s = np.stack([ar_sample(fits[i][d][0], fits[i][d][1], hist[i, -P_AR:, d].astype(np.float64), L, rng) for d in range(D)], 1)
            cf_ = dct(fl[i] - hl, axis=0, norm="ortho"); cs = dct(s - hl, axis=0, norm="ortho")
            c = np.where(mask[:, None], cf_, cs); out[i] = idct(c, axis=0, norm="ortho") + hl
        return out.astype(np.float32)
    return f

# ---------------------------------------------------------------- runner ----------------------------------------------------------------------
def run_system(nm, predict, train, val, test, steps, ck_dir, out_dir, c4_dir=None, c5_dir=None, log=print):
    path = os.path.join(out_dir, f"c6_{nm}.pkl")
    if os.path.exists(path): log(f"C6 {nm}: loaded"); return pickle.load(open(path, "rb"))
    log(f"C6 {nm}")
    cor = cf.train_corrector(train[nm], steps, ck_path=os.path.join(ck_dir, f"edm_{nm}_{steps}.pt"), log=log)
    mask, tb, mode, med, an = trusted_from_val(predict, val[nm])
    log(f"   trusted bands {tb.astype(int)}  untrusted median Panda/real energy {med:.2f}  -> mode '{mode}'")
    sc = select_split(cor, predict, val[nm], mask, log=log)
    ctx, fut = cl.make_test_set(test[nm], K, L)
    arms = {}
    arms["v1s"] = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=split_fn(cor, sc["v1s"][0], mask, False))
    arms["v2s"] = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=split_fn(cor, sc["v2s"][0], mask, True))
    arms["ar"] = ar_rollout(ctx, K * L)
    arms["ar+panda"] = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=ar_hybrid_fn(ctx, mask))
    per = {a: cf.per_series_metrics(r, fut) for a, r in arms.items()}
    per["auto"] = per["v2s"] if mode == "missing" else per["v1s"]
    for d_, tags in ((c4_dir, ("panda", "v1", "v2", "parrot")), (c5_dir, ("rescale",))):
        p_ = os.path.join(d_ or "", f"c{4 if tags[0] == 'panda' else 5}_{nm}.pkl")
        if d_ and os.path.exists(p_):
            o = pickle.load(open(p_, "rb"))
            for a in tags:
                if a in o["per"]: per[a] = o["per"][a]
    out = dict(per=per, mode=mode, med=med, trusted=tb, sel={k: v[0] for k, v in sc.items()}, n=len(fut))
    pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
    for a, p in per.items():
        log(f"   {nm:20s} {a:9s} std(med) {np.median(p['std_ratio']):.2f} psd {p['psd_hel2'].mean():.3f} acf {p['acf_dist'].mean():.3f} w1 {p['w1'].mean():.3f} mse {p['mse_all'].mean():.2f}")
    return out

def table(res):
    rows, pair = [], []
    for nm, o in res.items():
        for a, p in o["per"].items():
            rows.append(dict(system=nm, arm=a, mode=o["mode"], std_med=float(np.median(p["std_ratio"])), psd=float(p["psd_hel2"].mean()), acf=float(p["acf_dist"].mean()),
                             w1=float(p["w1"].mean()), mse_all=float(p["mse_all"].mean())))
        for a, b in (("v1", "v1s"), ("v2", "v2s"), ("panda", "ar+panda"), ("panda", "auto")):
            if a in o["per"] and b in o["per"]:
                r = dict(system=nm, pair=f"{b} vs {a}")
                for k in ("psd_hel2", "acf_dist", "w1", "mse_all"):
                    w, d, _ = cf.paired_win(o["per"][a], o["per"][b], k); r[k + "_win"], r[k + "_diff"] = w, d
                pair.append(r)
    return rows, pair
