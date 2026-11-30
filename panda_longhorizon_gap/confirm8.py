"""
confirm8.py -- does the corrector have a niche against the analog (kNN) forecaster?   Panda only.

confirm7 found that a kNN analog forecaster fitted on the SAME train series (no Panda) matches or beats Panda+corrector on every metric that passed the validity
check (chaotic systems, sine_clean, lorenz_obs_noise).  This file tests four things that could explain or reverse that:
  A  data efficiency   corrector (v1, v2) vs kNN when only 1, 3, 6 train series are available (24 = confirm7).
  B  base ablation     corrector on top of Panda vs on top of a dumb base (persistence) vs on top of the kNN forecaster.  Sigma0 is re-selected PER BASE with score3.
  C  fairness          12000-step corrector (confirm7 used 5000) and sigma0 selected with score3 (= score2 + log1p(state-space KL), so it no longer favours linear surrogates).
  D  higher dimension  Lorenz-96 with 10 variables, where analog methods should struggle (curse of dimensionality).  Panda must accept 10 channels.
Judge is always the same as confirm7 (all_metrics; the one-step consistency model is fitted on the FULL 24 train series, independent of the arms' training sets).
"""
import os, pickle, time
import numpy as np
import corrlib as cl, lhlib as lh
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm2 as c2, confirm4 as c4, confirm7 as c7

L, K, H, TAIL = dg.L, dg.K, cf.H, dg.TAIL
GRID1, GRID2 = (1.0, 2.0, 3.0, 5.0), (1.0, 2.0, 3.0, 5.0, 8.0, 12.0)

# ---------------------------------------------------------------- helpers ------------------------------------------------------------------------
def flat_predict(ctx):
    """Persistence: repeat the last context value for L steps (a deliberately uninformative base)."""
    return np.repeat(ctx[:, -1:, :], L, 1).astype(np.float32)

def val_score3(roll, fut):
    """score2 (PSD + ACF + W1 + |log std ratio|) plus log1p of the mean state-space KL(real||generated) of the tail.  Validation series only."""
    per = cf.per_series_metrics(roll, fut); D = fut.shape[-1]; kl = []
    for i in range(len(fut)):
        r, g = lh._sv(fut[i, -TAIL:], D), lh._sv(roll[i, -TAIL:], D); kl.append(lh.kl_gmm(r, g, 0.15 * float(r.std())))
    return c2.score2(per) + float(np.log1p(max(np.mean(kl), 0.0)))

def select_s0(cor, predict, val_arr, grid1=GRID1, grid2=GRID2, log=print, tag=""):
    ctx, fut = cl.make_test_set(val_arr, K, L); t1, t2 = {}, {}
    for s in grid1: t1[s] = val_score3(c4.run_arm(predict, ctx, K, cor, s)[0], fut)
    for s in grid2: t2[s] = val_score3(c4.run_arm(predict, ctx, K, cor, s, True)[0], fut)
    s1, s2 = min(t1, key=t1.get), min(t2, key=t2.get)
    log(f"   {tag} score3 v1 { {k: round(v, 2) for k, v in t1.items()} } -> {s1} | v2 { {k: round(v, 2) for k, v in t2.items()} } -> {s2}")
    return dict(s_v1=s1, s_v2=s2, t1=t1, t2=t2)

def arms_for_base(base_fn, cor, sel, ctx):
    out = {"base": cl.closed_loop(base_fn, ctx, K, L, h_len=H)}
    out["v1"], _ = c4.run_arm(base_fn, ctx, K, cor, sel["s_v1"])
    out["v2"], _ = c4.run_arm(base_fn, ctx, K, cor, sel["s_v2"], True)
    return out

def knn_fit(train_arr):
    return cl.KNNAnalog(train_arr.shape[-1], L).fit(cl.Windows(train_arr, L, H, 128, 6))

def _save(path, obj):
    pickle.dump(obj, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)

def _log_arm(log, nm, tag, p):
    log(f"   {nm:16s} {tag:14s} kl {np.mean(p['kl_rg']):7.2f} (med {np.median(p['kl_rg']):6.2f}) dc_abs {np.mean(p['dc_abs']):5.2f} sigmmd {np.mean(p['sig_mmd']):7.3f} psd {np.mean(p['psd_hel2']):.3f} w1 {np.mean(p['w1']):.3f} mse {np.mean(p['mse_all']):.2f}")

# ---------------------------------------------------------------- A: data efficiency -------------------------------------------------------------
def run_efficiency(nm, predict, train, val, test, steps, ck_dir, out_dir, c7_dir, sizes=(1, 3, 6), dt=None, lam=None, log=print):
    path = os.path.join(out_dir, f"c8A_{nm}.pkl")
    if os.path.exists(path): log(f"C8A {nm}: loaded"); return pickle.load(open(path, "rb"))
    base = pickle.load(open(os.path.join(c7_dir, f"c7_{nm}.pkl"), "rb")); sel = base["sel"]
    ctx, fut = cl.make_test_set(test[nm], K, L); os_ = c7.OneStep(train[nm]); per = {("v1", 24): base["per"]["v1"], ("v2", 24): base["per"]["v2"], ("knn", 24): base["per"]["knn"]}
    for n in sizes:
        log(f"C8A {nm}: n_train={n}")
        cor = cf.train_corrector(train[nm][:n], steps, ck_path=os.path.join(ck_dir, f"edm_{nm}_{steps}_n{n}.pt"), log=log)
        for a, kw in (("v1", dict(s0=sel["s_v1"])), ("v2", dict(s0=sel["s_v2"], noise_init=True))):
            roll, _ = c4.run_arm(predict, ctx, K, cor, **kw); per[(a, n)] = c7.all_metrics(roll, fut, ctx, os_, dt, lam)
        kn = knn_fit(train[nm][:n]); per[("knn", n)] = c7.all_metrics(cl.closed_loop(kn.predict_batch, ctx, K, L, h_len=H), fut, ctx, os_, dt, lam)
        for a in ("v1", "v2", "knn"): _log_arm(log, nm, f"{a} n={n}", per[(a, n)])
    out = dict(per=per, sizes=(*sizes, 24), sel=sel); _save(path, out); return out

def eff_table(res):
    rows, pair = [], []
    for nm, o in res.items():
        for (a, n), p in sorted(o["per"].items(), key=lambda kv: (kv[0][1], kv[0][0])):
            rows.append(dict(system=nm, arm=a, n_train=n, kl_med=float(np.median(p["kl_rg"])), kl_mean=float(np.mean(p["kl_rg"])), dc_abs=float(np.mean(p["dc_abs"])),
                             psd=float(np.mean(p["psd_hel2"])), w1=float(np.mean(p["w1"])), sig_mmd=float(np.mean(p["sig_mmd"])), mse_all=float(np.mean(p["mse_all"]))))
        for n in o["sizes"]:
            for a in ("v1", "v2"):
                r = dict(system=nm, n_train=n, pair=f"{a} vs knn")
                for k in ("kl_rg", "dc_abs", "psd_hel2", "w1"):
                    w, d, se = cf.paired_win(o["per"][("knn", n)], o["per"][(a, n)], k); r[k + "_win"], r[k + "_diff"], r[k + "_z"] = w, d, (d / se if se and se > 0 else np.nan)
                pair.append(r)
    return rows, pair

# ---------------------------------------------------------------- B: base ablation ---------------------------------------------------------------
def run_base(nm, predict, train, val, test, steps, ck_dir, out_dir, dt=None, lam=None, log=print):
    path = os.path.join(out_dir, f"c8B_{nm}.pkl")
    if os.path.exists(path): log(f"C8B {nm}: loaded"); return pickle.load(open(path, "rb"))
    cor = cf.train_corrector(train[nm], steps, ck_path=os.path.join(ck_dir, f"edm_{nm}_{steps}.pt"), log=log)
    ctx, fut = cl.make_test_set(test[nm], K, L); os_ = c7.OneStep(train[nm]); kn = knn_fit(train[nm])
    bases = {"panda": predict, "flat": flat_predict, "knn": kn.predict_batch}; per, sels = {}, {}
    for bn, fn in bases.items():
        sels[bn] = select_s0(cor, fn, val[nm], log=log, tag=bn)
        arms = arms_for_base(fn, cor, sels[bn], ctx)
        for a, r in arms.items(): per[(bn, a)] = c7.all_metrics(r, fut, ctx, os_, dt, lam); _log_arm(log, nm, f"{bn}/{a}", per[(bn, a)])
    out = dict(per=per, sel={k: {x: v[x] for x in ("s_v1", "s_v2")} for k, v in sels.items()}); _save(path, out); return out

def base_table(res):
    rows, pair = [], []
    def cmp(o, nm, label, ref, cur):
        r = dict(system=nm, pair=label)
        for k in ("kl_rg", "dc_abs", "psd_hel2", "w1"):
            w, d, se = cf.paired_win(o["per"][ref], o["per"][cur], k); r[k + "_win"], r[k + "_diff"], r[k + "_z"] = w, d, (d / se if se and se > 0 else np.nan)
        pair.append(r)
    for nm, o in res.items():
        for (bn, a), p in o["per"].items():
            rows.append(dict(system=nm, base=bn, arm=a, kl_med=float(np.median(p["kl_rg"])), kl_mean=float(np.mean(p["kl_rg"])), dc_abs=float(np.mean(p["dc_abs"])), psd=float(np.mean(p["psd_hel2"])),
                             w1=float(np.mean(p["w1"])), sig_mmd=float(np.mean(p["sig_mmd"])), mse_all=float(np.mean(p["mse_all"]))))
        for bn in ("panda", "flat", "knn"):
            for a in ("v1", "v2"): cmp(o, nm, f"{bn}+{a} vs {bn} alone", (bn, "base"), (bn, a))
        for a in ("v1", "v2"):
            cmp(o, nm, f"panda+{a} vs flat+{a}", ("flat", a), ("panda", a)); cmp(o, nm, f"panda+{a} vs knn+{a}", ("knn", a), ("panda", a)); cmp(o, nm, f"panda+{a} vs knn alone", ("knn", "base"), ("panda", a))
    return rows, pair

# ---------------------------------------------------------------- C: fairness (12000 steps, score3 selection, seeds) ------------------------------
def run_fair(nm, predict, train, val, test, steps_long, ck_dir, out_dir, c7_dir, seeds=(0,), dt=None, lam=None, log=print):
    path = os.path.join(out_dir, f"c8C_{nm}.pkl")
    if os.path.exists(path): log(f"C8C {nm}: loaded"); return pickle.load(open(path, "rb"))
    base = pickle.load(open(os.path.join(c7_dir, f"c7_{nm}.pkl"), "rb"))
    ctx, fut = cl.make_test_set(test[nm], K, L); os_ = c7.OneStep(train[nm]); per = {("knn", 0): base["per"]["knn"], ("v1_5000", 0): base["per"]["v1"], ("v2_5000", 0): base["per"]["v2"]}; sel = {}
    for sd in seeds:
        cor = cf.train_corrector(train[nm], steps_long, ck_path=os.path.join(ck_dir, f"edm_{nm}_{steps_long}_s{sd}.pt"), seed=sd, log=log)
        sel[sd] = select_s0(cor, predict, val[nm], log=log, tag=f"seed{sd}")
        for a, kw in (("v1", dict(s0=sel[sd]["s_v1"])), ("v2", dict(s0=sel[sd]["s_v2"], noise_init=True))):
            roll, _ = c4.run_arm(predict, ctx, K, cor, **kw); per[(f"{a}_{steps_long}", sd)] = c7.all_metrics(roll, fut, ctx, os_, dt, lam); _log_arm(log, nm, f"{a}_{steps_long} s{sd}", per[(f"{a}_{steps_long}", sd)])
    out = dict(per=per, sel={k: {x: v[x] for x in ("s_v1", "s_v2")} for k, v in sel.items()}, seeds=seeds, steps=steps_long); _save(path, out); return out

def fair_table(res):
    rows, pair = [], []
    for nm, o in res.items():
        for (a, sd), p in o["per"].items():
            rows.append(dict(system=nm, arm=a, seed=sd, kl_med=float(np.median(p["kl_rg"])), kl_mean=float(np.mean(p["kl_rg"])), dc_abs=float(np.mean(p["dc_abs"])), psd=float(np.mean(p["psd_hel2"])),
                             w1=float(np.mean(p["w1"])), mse_all=float(np.mean(p["mse_all"]))))
        for (a, sd), p in o["per"].items():
            if a.endswith(str(o["steps"])):
                r = dict(system=nm, pair=f"{a} s{sd} vs knn")
                for k in ("kl_rg", "dc_abs", "psd_hel2", "w1"):
                    w, d, se = cf.paired_win(o["per"][("knn", 0)], p, k); r[k + "_win"], r[k + "_diff"], r[k + "_z"] = w, d, (d / se if se and se > 0 else np.nan)
                pair.append(r)
    return rows, pair

# ---------------------------------------------------------------- D: Lorenz-96 --------------------------------------------------------------------
def _l96(F=8.0):
    def f(x): return (np.roll(x, -1, 1) - np.roll(x, 2, 1)) * np.roll(x, 1, 1) - x + F
    return f

def register_l96(N=10, F=8.0, dt=0.02):
    name = f"lorenz96_{N}"
    if name not in cl.SYSTEMS:
        cl.SYSTEMS[name] = dict(D=N, dt=dt, lam=1.0, kind="ode", f=_l96(F), max_int_dt=0.01, burn=30.0, ic=lambda rng, B: F + 0.5 * rng.normal(size=(B, N)))
    return name
