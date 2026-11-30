"""
confirm5.py -- failure anatomy of Panda's long rollouts (no corrector training).
A  per-DCT-band energy of Panda chunks vs real chunks (chunk taken relative to its start value, as the corrector does):
   teacher-forced, closed-loop early (chunks 0-3), closed-loop late (chunks 12-27); plus the teacher-forced ERROR spectrum relative to real.
   If the failure were isotropic (what an isotropic-Gaussian denoiser assumes), error and energy ratios would be flat across bands.
B  response curve: shrink the amplitude of the real context by alpha, predict one chunk, measure output std / input std.
   Constant in alpha => scale-equivariant (no amplitude anchor needed to explain a constant gain); varying => state-dependent.
   Also the closed-loop own-amplitude gain per chunk vs the amplitude itself.
C  rescale baseline: after each Panda chunk, rescale its deviations from its mean so its std equals the std of the real context chunks.  Nothing else.
"""
import os, pickle
import numpy as np
from scipy.fft import dct
import corrlib as cl
import diag_nonchaos as dg, confirm_nonchaos as cf

L, K, H, NB = dg.L, dg.K, cf.H, 8

def _band(x):                                   # x [n, L, D] (relative to chunk start) -> [n, NB] mean DCT energy per band
    c = dct(x, axis=1, norm="ortho") ** 2
    return c.mean(2).reshape(len(x), NB, L // NB).sum(2)

def anatomy(predict, arr, n=8):
    ctx, fut = cl.make_test_set(arr[:n], K, L); full = np.concatenate([ctx, fut], 1); c = ctx.shape[1]
    tf = cl.oracle_chunks(predict, ctx, fut, K, L)
    clo = cl.closed_loop(predict, ctx, K, L, h_len=H)
    E = {a: np.zeros((len(fut), K, NB)) for a in ("real", "tf", "err", "cl")}
    for k in range(K):
        s_real = full[:, c + k * L - 1:c + k * L, :]
        s_cl = ctx[:, -1:, :] if k == 0 else clo[:, k * L - 1:k * L, :]
        r = fut[:, k * L:(k + 1) * L] - s_real; t = tf[:, k * L:(k + 1) * L] - s_real; q = clo[:, k * L:(k + 1) * L] - s_cl
        E["real"][:, k], E["tf"][:, k], E["err"][:, k], E["cl"][:, k] = _band(r), _band(t), _band(t - r), _band(q)
    def ratio(a, ks): return E[a][:, ks].mean((0, 1)) / (E["real"][:, ks].mean((0, 1)) + 1e-12)
    early, late, allk = list(range(0, 4)), list(range(12, K)), list(range(K))
    real_share = E["real"].mean((0, 1)) / E["real"].mean((0, 1)).sum()
    out = dict(real_share=real_share, tf=ratio("tf", allk), err=ratio("err", allk), cl_early=ratio("cl", early), cl_late=ratio("cl", late))
    # closed-loop own amplitude per chunk (relative to the real context's chunk std) and per-step gain
    ref = ctx[:, : (c // L) * L].reshape(len(ctx), c // L, L, -1).std(2).mean(1)               # [n, D]
    amp = np.array([(clo[:, k * L:(k + 1) * L].std(1) / (ref + 1e-9)).mean() for k in range(K)])
    amp_i = np.stack([(clo[:, k * L:(k + 1) * L].std(1) / (ref + 1e-9)).mean(1) for k in range(K)], 1)  # [n,K]
    out["amp"] = amp; out["gain_pts"] = (amp_i[:, :-1].ravel(), (amp_i[:, 1:] / (amp_i[:, :-1] + 1e-9)).ravel())
    return out, (ctx, fut, clo)

def response_curve(predict, arr, alphas=(1.0, 0.8, 0.6, 0.4, 0.2), offsets=(0, 8, 16), n=8):
    ctx, fut = cl.make_test_set(arr[:n], K, L); full = np.concatenate([ctx, fut], 1); c = ctx.shape[1]
    res = []
    for a in alphas:
        r = []
        for o in offsets:
            x = full[:, o * L:o * L + c].copy(); m = x.mean(1, keepdims=True); x = m + a * (x - m)
            p = predict(x)
            r.append((p.std(1) / (x[:, -L:].std(1) + 1e-9)).mean())
        res.append(float(np.mean(r)))
    return dict(alphas=list(alphas), ratio=res)

def rescale_fn(ref, cap=5.0):
    def f(fl, hist, k):
        m = fl.mean(1, keepdims=True); d = fl - m
        g = np.minimum(ref[:, None, :] / (d.std(1, keepdims=True) + 1e-9), cap)
        return (m + d * g).astype(np.float32)
    return f

def rescale_baseline(predict, ctx, fut):
    ref = ctx[:, : (ctx.shape[1] // L) * L].reshape(len(ctx), -1, L, ctx.shape[2]).std(2).mean(1)
    roll = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=rescale_fn(ref))
    return cf.per_series_metrics(roll, fut)

def run_system(nm, predict, test_arr, out_dir, c4_dir=None, n=8, log=print):
    path = os.path.join(out_dir, f"c5_{nm}.pkl")
    if os.path.exists(path): log(f"C5 {nm}: loaded"); return pickle.load(open(path, "rb"))
    an, (ctx, fut, clo) = anatomy(predict, test_arr, n)
    rc = response_curve(predict, test_arr, n=n)
    per = {"panda": cf.per_series_metrics(clo, fut), "rescale": rescale_baseline(predict, ctx, fut)}
    if c4_dir and os.path.exists(os.path.join(c4_dir, f"c4_{nm}.pkl")):
        c4 = pickle.load(open(os.path.join(c4_dir, f"c4_{nm}.pkl"), "rb"))
        for a in ("v1", "v2", "v2+gate", "parrot"):
            if a in c4["per"]: per[a] = c4["per"][a]
    out = dict(an=an, rc=rc, per=per)
    pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
    log(f"C5 {nm}: band ratio TF {np.round(an['tf'], 2)} | CL late {np.round(an['cl_late'], 2)} | err/real {np.round(an['err'], 2)}")
    log(f"     response curve out/in std at alpha {rc['alphas']}: {np.round(rc['ratio'], 2)}")
    return out
