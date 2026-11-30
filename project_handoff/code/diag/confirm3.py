"""
confirm3.py -- G1 multi-step feedback test (Panda only) and G2 ar2 repair diagnostics (corrector variants), validation series only.
G1: start the closed loop from real history at chunk offset k0, roll m own chunks, measure std ratio of chunk k0+m vs the real chunk.
    If the curves for different k0 coincide as a function of m, the loss depends on the NUMBER of feedback steps (compounding), not on the absolute time.
    Also the own-amplitude gain g_m = std(own chunk m) / std(own chunk m-1) along each rollout.
G2: corrector variants on validation series: sigma0 in a wide grid x {default, noise_init, no history}.  Metrics: median std ratio, PSD, ACF, W1, MSE.
"""
import os, pickle, time
import numpy as np
import corrlib as cl
import diag_nonchaos as dg, confirm_nonchaos as cf

L, K, H = dg.L, dg.K, cf.H

def g1_multistep(predict, test, offsets=(0, 6, 12), M=12, n=8, systems=None, log=print):
    res = {}
    for nm, arr in test.items():
        if systems and nm not in systems: continue
        ctx, fut = cl.make_test_set(arr[:n], K, L); full = np.concatenate([ctx, fut], 1); c = ctx.shape[1]
        out = {}
        for k0 in offsets:
            m_use = min(M, K - k0)
            roll = cl.closed_loop(predict, full[:, : c + k0 * L], m_use, L, h_len=H)
            real = [fut[:, (k0 + m) * L:(k0 + m + 1) * L] for m in range(m_use)]
            ratio = np.array([np.mean(roll[:, m * L:(m + 1) * L].std(1) / (real[m].std(1) + 1e-9)) for m in range(m_use)])
            own = np.array([np.mean(roll[:, m * L:(m + 1) * L].std(1)) for m in range(m_use)])
            gain = own[1:] / (own[:-1] + 1e-9)
            out[k0] = dict(ratio=ratio, gain=gain)
        res[nm] = out
        g = np.median(np.concatenate([o["gain"] for o in out.values()]))
        log(f"G1 {nm:22s} median own-amplitude gain per feedback step {g:.3f} -> g^10 = {g ** 10:.2f} | std ratio after m=1,3,5,10 feedback steps "
            + " | ".join(f"k0={k0}: " + ",".join(f"{o['ratio'][m]:.2f}" for m in (0, 2, 4, 9) if m < len(o['ratio'])) for k0, o in out.items()))
    return res

def g2_ar2_variants(cor, predict, val_arr, sigmas=(3.0, 5.0, 8.0, 12.0, 20.0), log=print):
    ctx, fut = cl.make_test_set(val_arr, K, L); rows = []
    variants = {"default": {}, "noise_init": dict(noise_init=True), "no_hist": dict(use_hist=False)}
    for vn, kw in variants.items():
        for s0 in sigmas:
            f = lambda fl, h, k, s0=s0, kw=kw: cor.correct(fl, h, mode="ode", sigma0=s0, seed=7 + k, **kw)
            t0 = time.time(); roll = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=f)
            p = cf.per_series_metrics(roll, fut)
            r = dict(variant=vn, sigma0=s0, std_med=float(np.median(p["std_ratio"])), psd=float(p["psd_hel2"].mean()), acf=float(p["acf_dist"].mean()),
                     w1=float(p["w1"].mean()), mse_all=float(p["mse_all"].mean()))
            rows.append(r)
            log(f"   {vn:10s} sigma0={s0:5.1f}  std(med) {r['std_med']:.2f} psd {r['psd']:.3f} acf {r['acf']:.3f} w1 {r['w1']:.3f} mse {r['mse_all']:.2f}  ({time.time() - t0:.0f}s)")
    return rows
