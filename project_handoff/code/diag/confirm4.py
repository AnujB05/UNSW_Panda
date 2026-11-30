"""
confirm4.py -- method v2 candidate and a first gate, evaluated on TEST series; plus a chaotic regression check.
Arms per system:  panda | v1 = ODE from the flawed chunk (sigma0 by amplitude-aware validation score) | v2 = noise-initialised start (sigma0 by same score)
                  | v2+gate = v2 applied only when the Panda chunk looks collapsed | parrot | zero (context mean).
Selection (validation series only, disjoint from train and test):
  sigma0:  minimise score2 = PSD Hel^2 + ACF + W1 + |log std ratio| of the closed-loop tail.
  gate tau: the gate fires when  std(Panda chunk) / ref < tau,  ref = mean std of the 4 real 128-chunks of the initial context (fixed, truth-free).
            Candidates tau in {0.5, 0.7, 0.85, 0.95, inf (always)}.  Rule (stated up front, "do no harm"): among taus whose score2 is within
            15% (+0.02) of the best, take the one with the LOWEST validation MSE.
"""
import os, pickle, time
import numpy as np
import corrlib as cl, lhlib as lh
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm2 as c2

L, K, H = dg.L, dg.K, cf.H
CHAOS = ["lorenz63", "rossler", "halvorsen"]

def make_gate(ctx0, tau):
    n, T, D = ctx0.shape
    ref = ctx0[:, : (T // L) * L].reshape(n, T // L, L, D).std(2).mean(1)            # [n, D]
    def gate(fl, h, k):
        if tau == np.inf: return np.ones(len(fl), bool)
        r = (fl.std(1) / (ref + 1e-9)).mean(1)
        return r < tau
    return gate

def run_arm(predict, ctx, K_, cor=None, s0=None, noise_init=False, tau=np.inf):
    if cor is None:
        return cl.closed_loop(predict, ctx, K_, L, h_len=H), np.zeros(K_)
    f = lambda fl, h, k: cor.correct(fl, h, mode="ode", sigma0=s0, seed=7 + k, noise_init=noise_init)
    roll, _, ap = cl.closed_loop(predict, ctx, K_, L, h_len=H, correct=f, gate=make_gate(ctx, tau), return_flawed=True)
    return roll, ap.mean(1)                                                          # firing rate per chunk

def _val(predict, ctx, fut, **kw):
    roll, fire = run_arm(predict, ctx, K, **kw)
    p = cf.per_series_metrics(roll, fut)
    return p, fire

def select(cor, predict, val_arr, s_grid_v1=(1.0, 2.0, 3.0, 5.0), s_grid_v2=(1.0, 2.0, 3.0, 5.0, 8.0, 12.0), taus=(0.5, 0.7, 0.85, 0.95), log=print):
    ctx, fut = cl.make_test_set(val_arr, K, L)
    pb, _ = _val(predict, ctx, fut)
    mse_base = float(pb["mse_all"].mean())
    t1 = {s: c2.score2(_val(predict, ctx, fut, cor=cor, s0=s)[0]) for s in s_grid_v1}; s_v1 = min(t1, key=t1.get)
    log(f"   v1 sigma0 scores { {k: round(v, 2) for k, v in t1.items()} } -> {s_v1}")
    t2 = {}
    for s in s_grid_v2:
        p, _ = _val(predict, ctx, fut, cor=cor, s0=s, noise_init=True); t2[s] = (c2.score2(p), float(p["mse_all"].mean()))
    s_v2 = min(t2, key=lambda s: t2[s][0])
    log(f"   v2 sigma0 scores { {k: round(v[0], 2) for k, v in t2.items()} } -> {s_v2}")
    tg = {np.inf: t2[s_v2]}
    for tau in taus:
        p, fire = _val(predict, ctx, fut, cor=cor, s0=s_v2, noise_init=True, tau=tau); tg[tau] = (c2.score2(p), float(p["mse_all"].mean()), float(fire.mean()))
    best = min(v[0] for v in tg.values()); ok = [t for t, v in tg.items() if v[0] <= 1.15 * best + 0.02]
    tau = min(ok, key=lambda t: tg[t][1])
    log(f"   gate: " + ", ".join(f"tau={t}: score {v[0]:.2f} mse {v[1]:.2f}" for t, v in tg.items()) + f" -> tau {tau}  (base val mse {mse_base:.2f})")
    return dict(s_v1=s_v1, s_v2=s_v2, tau=tau, t1=t1, t2=t2, tg=tg, mse_base=mse_base)

def run_system(nm, predict, train, val, test, steps, ck_dir, out_dir, parrot_E=48, log=print):
    path = os.path.join(out_dir, f"c4_{nm}.pkl")
    if os.path.exists(path): log(f"C4 {nm}: loaded"); return pickle.load(open(path, "rb"))
    log(f"C4 {nm}: train / load corrector")
    cor = cf.train_corrector(train[nm], steps, ck_path=os.path.join(ck_dir, f"edm_{nm}_{steps}.pt"), log=log)
    sel = select(cor, predict, val[nm], log=log)
    ctx, fut = cl.make_test_set(test[nm], K, L)
    arms, fires = {}, {}
    arms["panda"], _ = run_arm(predict, ctx, K)
    arms["v1"], fires["v1"] = run_arm(predict, ctx, K, cor, sel["s_v1"])
    arms["v2"], fires["v2"] = run_arm(predict, ctx, K, cor, sel["s_v2"], True)
    arms["v2+gate"], fires["v2+gate"] = run_arm(predict, ctx, K, cor, sel["s_v2"], True, sel["tau"])
    arms["parrot"] = lh.parrot_batch(ctx, K * L, parrot_E); arms["zero"] = np.zeros_like(fut)
    per = {a: cf.per_series_metrics(r, fut) for a, r in arms.items()}
    out = dict(per=per, floor=cf.floor_metrics(fut), sel=sel, fire={a: f.tolist() for a, f in fires.items()}, n=len(fut))
    pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
    for a, p in per.items():
        log(f"   {nm:20s} {a:8s} std(med) {np.median(p['std_ratio']):.2f} psd {p['psd_hel2'].mean():.3f} acf {p['acf_dist'].mean():.3f} w1 {p['w1'].mean():.3f} mse {p['mse_all'].mean():.2f}"
            + (f"  gate fire rate {np.mean(fires[a]):.2f}" if a in fires else ""))
    return out

def table(res):
    rows, pair = [], []
    for nm, o in res.items():
        for a, p in o["per"].items():
            rows.append(dict(system=nm, arm=a, std_med=float(np.median(p["std_ratio"])), psd=float(p["psd_hel2"].mean()), acf=float(p["acf_dist"].mean()),
                             w1=float(p["w1"].mean()), mse_all=float(p["mse_all"].mean()), mse_all_med=float(np.median(p["mse_all"])),
                             fire=float(np.mean(o["fire"][a])) if a in o["fire"] else np.nan))
        rows.append(dict(system=nm, arm="floor", psd=o["floor"]["psd_hel2"], acf=o["floor"]["acf_dist"], w1=o["floor"]["w1"], std_med=o["floor"]["std_ratio"]))
        for a, b in (("panda", "v2"), ("panda", "v2+gate"), ("v2", "v2+gate")):
            r = dict(system=nm, pair=f"{b} vs {a}", tau=o["sel"]["tau"])
            for k in ("psd_hel2", "acf_dist", "w1", "mse_all"):
                w, d, se = cf.paired_win(o["per"][a], o["per"][b], k); r[k + "_win"], r[k + "_diff"] = w, d
            pair.append(r)
    return rows, pair
