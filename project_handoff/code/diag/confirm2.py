"""
confirm2.py -- three cheap follow-ups to confirm_nonchaos.
F1  causal test of WHY the closed loop collapses: one feedback step only.  Chunk k is predicted from (real history up to chunk k-2) + (Panda's own chunk k-1).
    arm A: own chunk as is.  arm B: own chunk + Gaussian noise with the std of Panda's one-step residual (puts the missing noise back).
    Compare the std ratio of the prediction for chunk k with the teacher-forced one.  A << TF and B ~ TF  => the model reacts to smoother-than-real inputs
    (input shift).  A ~ TF  => the loss is not from the input being model-generated.  Not a proof of mechanism either way.
F2  sigma0 re-selection with a criterion that sees amplitude: PSD Hel^2 + ACF dist + W1 + |log std ratio| on validation tail; wider grid.
F3  lambda dial: chunk = flawed + lam * (corrected - flawed) inside the loop; frontier of distribution metrics vs MSE.
"""
import os, time, pickle
import numpy as np
import corrlib as cl, lhlib as lh
import diag_nonchaos as dg, confirm_nonchaos as cf

L, K, H = dg.L, dg.K, cf.H

def f1_feedback_step(predict, test, n=8, seed=0, systems=None, log=print):
    rng = np.random.default_rng(seed); res = {}
    for nm, arr in test.items():
        if systems and nm not in systems: continue
        ctx, fut = cl.make_test_set(arr[:n], K, L)
        full = np.concatenate([ctx, fut], 1); c = ctx.shape[1]
        tf = cl.oracle_chunks(predict, ctx, fut, K, L)                               # [n, K*L, D] predictions from real history
        resid = (fut - tf).reshape(len(fut), K, L, -1)
        def csr(p, k): return float(np.mean(p.std(1) / (fut[:, k * L:(k + 1) * L].std(1) + 1e-9)))
        st = dict(tf=[], A=[], B=[], gainA=[])
        for k in range(1, K):
            prev = tf[:, (k - 1) * L:k * L]
            sd = resid[:, k - 1].std(1, keepdims=True)                              # [n,1,D] residual scale of the previous chunk
            base = full[:, : c + (k - 1) * L]
            pA = predict(np.concatenate([base, prev], 1))
            pB = predict(np.concatenate([base, prev + sd * rng.normal(size=prev.shape).astype(np.float32)], 1))
            st["tf"].append(csr(tf[:, k * L:(k + 1) * L], k)); st["A"].append(csr(pA, k)); st["B"].append(csr(pB, k))
        res[nm] = {a: np.array(v) for a, v in st.items() if v}
        r = res[nm]
        log(f"F1 {nm:22s} mean std ratio over chunks 1..27: teacher-forced {r['tf'].mean():.2f} | own-chunk (A) {r['A'].mean():.2f} | own-chunk+noise (B) {r['B'].mean():.2f}")
    return res

def score2(p):
    return float(np.mean(p["psd_hel2"] + p["acf_dist"] + p["w1"] + np.abs(np.log(np.maximum(p["std_ratio"], 1e-3)))))

def select_sigma0_v2(cor, predict, val_arr, grid, log=print):
    ctx, fut = cl.make_test_set(val_arr, K, L); tab = {}
    for s0 in grid:
        roll = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=cf.corr_fn(cor, s0))
        p = cf.per_series_metrics(roll, fut)
        tab[s0] = dict(score=score2(p), score_old=float(np.mean(p["psd_hel2"] + p["acf_dist"])), std_ratio=float(np.median(p["std_ratio"])), mse_all=float(np.mean(p["mse_all"])))
        log(f"   sigma0={s0}: score_v2 {tab[s0]['score']:.3f} (old {tab[s0]['score_old']:.3f})  median std ratio {tab[s0]['std_ratio']:.2f}  mse_all {tab[s0]['mse_all']:.2f}")
    return min(tab, key=lambda s: tab[s]["score"]), tab

def lam_corr(cor, s0, lam, seed0=7):
    return lambda fl, h, k: fl + lam * (cor.correct(fl, h, mode="ode", sigma0=s0, seed=seed0 + k) - fl)

def run_f23(predict, train, val, test, steps, ck_dir, out_dir, grid=(0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0), lams=(0.0, 0.25, 0.5, 0.75, 1.0), parrot_E=48, systems=None, log=print):
    os.makedirs(out_dir, exist_ok=True); res = {}
    for nm in test:
        if systems and nm not in systems: continue
        path = os.path.join(out_dir, f"f23_{nm}.pkl")
        if os.path.exists(path): res[nm] = pickle.load(open(path, "rb")); log(f"F23 {nm}: loaded from checkpoint"); continue
        log(f"F23 {nm}")
        cor = cf.train_corrector(train[nm], steps, ck_path=os.path.join(ck_dir, f"edm_{nm}_{steps}.pt"), log=log)
        s0, tab = select_sigma0_v2(cor, predict, val[nm], grid, log)
        log(f"   chosen sigma0 (v2) = {s0}")
        ctx, fut = cl.make_test_set(test[nm], K, L)
        per = {}
        for lam in lams:
            roll = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=None if lam == 0 else lam_corr(cor, s0, lam))
            per[f"lam={lam}"] = cf.per_series_metrics(roll, fut)
        per["parrot"] = cf.per_series_metrics(lh.parrot_batch(ctx, K * L, parrot_E), fut)
        per["zero"] = cf.per_series_metrics(np.zeros_like(fut), fut)
        out = dict(per=per, floor=cf.floor_metrics(fut), sigma0=s0, sigma_table=tab, n=len(fut))
        res[nm] = out; pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
        for a, p in per.items():
            log(f"   {nm:20s} {a:10s} std(med) {np.median(p['std_ratio']):.2f} psd {p['psd_hel2'].mean():.3f} acf {p['acf_dist'].mean():.3f} w1 {p['w1'].mean():.3f} mse_all {p['mse_all'].mean():.2f}")
    return res

def frontier_table(res):
    rows = []
    for nm, o in res.items():
        for a, p in o["per"].items():
            rows.append(dict(system=nm, arm=a, sigma0=o["sigma0"], std_med=float(np.median(p["std_ratio"])), std_mean=float(p["std_ratio"].mean()),
                             psd=float(p["psd_hel2"].mean()), acf=float(p["acf_dist"].mean()), w1=float(p["w1"].mean()),
                             mse_all=float(p["mse_all"].mean()), mse_all_med=float(np.median(p["mse_all"]))))
    return rows
