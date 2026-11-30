"""
confirm_nonchaos.py -- fast confirmation experiments after the non-chaos diagnostic.

E1  teacher-forced vs closed-loop per-chunk std ratio (Panda): is the shrinkage there even with REAL history (=> MSE-optimal mean / model property)
    or does it appear only when the model eats its own output (=> feedback loop)?   Either result is informative; neither is assumed.
E2  Chronos with ONE sampled path (not the median of 8): does a sample path keep variance?
E3  the existing EDM corrector, trained per series type on FRESH series of the same generator family, applied per chunk (ODE, sigma0 chosen on a
    separate validation set with an explicit criterion), reported on distribution metrics AND MSE together.  sine_clean = do-no-harm check.
All series are synthetic and stationary (seasonal_trend excluded: nonstationary).  Test series are never used for sigma0 or training.
"""
import os, time, pickle
import numpy as np
import corrlib as cl, lhlib as lh
import diag_nonchaos as dg

L, K, CTX, TAIL, H = dg.L, dg.K, dg.CTX, dg.TAIL, 32
TYPES = ["sine_clean", "sine_noisy", "ar2_stochastic_cycle", "lorenz_obs_noise"]


# ------------------------------------------------------------------ data -------------------------------------------------------------
def split_data(n_train=24, n_val=6, n_test=8, types=TYPES):
    """Disjoint seeds: train 100, val 200, test 0 (the diagnostic used seed 0 too, with 12 series)."""
    tr = dg.make_suite(n_train, seed=100); va = dg.make_suite(n_val, seed=200); te = dg.make_suite(n_test, seed=0)
    return ({k: tr[k] for k in types}, {k: va[k] for k in types}, {k: te[k] for k in types})


# ------------------------------------------------------------------ metrics ----------------------------------------------------------
def per_series_metrics(roll, fut):
    """roll, fut [n, K*L, D] (context-normalised). Tail metrics per series + MSE. Returns dict of arrays [n]."""
    n, T, D = fut.shape
    ms = [dg.tail_stats(roll[i, -TAIL:], fut[i, -TAIL:]) for i in range(n)]
    out = {k: np.array([m[k] for m in ms]) for k in ms[0]}
    se = ((roll - fut) ** 2).reshape(n, K, L, D).mean((2, 3))               # [n, K]
    out["mse_c1"] = se[:, 0]; out["mse_all"] = se.mean(1); out["mse_tail"] = se[:, K // 2:].mean(1)
    return out

def floor_metrics(fut):
    ms = [dg.tail_stats(fut[i, :TAIL], fut[i, -TAIL:]) for i in range(len(fut))]
    return {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}

def summarise(per, floor):
    """mean and standard error over series; plus the floor for reference."""
    row = {}
    for k, v in per.items():
        row[k] = float(np.mean(v)); row[k + "_se"] = float(np.std(v, ddof=1) / np.sqrt(len(v))) if len(v) > 1 else np.nan
    for k, v in floor.items(): row["floor_" + k] = v
    return row

def paired_win(per_a, per_b, key):
    """fraction of series where arm b has a SMALLER value of `key` than arm a, and mean paired difference (b - a) with s.e."""
    d = per_b[key] - per_a[key]
    return float(np.mean(d < 0)), float(d.mean()), float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else np.nan

def verdict2(rows, std_thr=0.7, hel_abs=0.02, hel_mult=3.0, skip=("seasonal_trend",)):
    """Fixed flags.  collapse: tail std ratio < std_thr.  spectrum: PSD Hellinger^2 > max(hel_mult x floor, hel_abs)  (absolute floor stops 1e-5 floors
    from flagging everything).  Nonstationary types are skipped (their tail-vs-tail floor is not a floor)."""
    floors = {r["system"]: r for r in rows if r["arm"].startswith("real_vs_real")}
    out = []
    for r in rows:
        if r["arm"].startswith("real_vs_real") or r["system"] in skip: continue
        f = floors[r["system"]]
        out.append((r["system"], r["arm"], r["std_ratio"] < std_thr, r["psd_hel2"] > max(hel_mult * f["psd_hel2"], hel_abs)))
    return out


# ------------------------------------------------------------------ E1 ---------------------------------------------------------------
def e1_teacher_vs_closed(predict, test, systems=None, n=8, log=print):
    """Per-chunk std ratio (pred chunk std / real chunk std, mean over series) with real history (teacher-forced) vs own history (closed loop)."""
    res = {}
    for nm, arr in test.items():
        if systems and nm not in systems: continue
        ctx, fut = cl.make_test_set(arr[:n], K, L)
        t0 = time.time()
        tf = cl.oracle_chunks(predict, ctx, fut, K, L)
        cloop = cl.closed_loop(predict, ctx, K, L, h_len=H)
        def csr(r): return np.array([np.mean(r[:, k * L:(k + 1) * L].std(1) / (fut[:, k * L:(k + 1) * L].std(1) + 1e-9)) for k in range(K)])
        def cmse(r): return ((r - fut) ** 2).reshape(len(fut), K, L, -1).mean((0, 2, 3))
        res[nm] = dict(tf_std=csr(tf), cl_std=csr(cloop), tf_mse=cmse(tf), cl_mse=cmse(cloop))
        log(f"E1 {nm:22s} chunk-std-ratio  teacher-forced: c1 {res[nm]['tf_std'][0]:.2f} c8 {res[nm]['tf_std'][7]:.2f} c28 {res[nm]['tf_std'][-1]:.2f} | "
            f"closed-loop: c1 {res[nm]['cl_std'][0]:.2f} c8 {res[nm]['cl_std'][7]:.2f} c28 {res[nm]['cl_std'][-1]:.2f}  ({time.time() - t0:.0f}s)")
    return res


# ------------------------------------------------------------------ E2 ---------------------------------------------------------------
class ChronosSample:
    """Chronos-T5, ONE sampled path (num_samples=1).  Different call index -> different torch seed so paths differ between chunks and series."""
    name = "chronos_sample"

    def __init__(self, pipe, L=128, ctx_len=512, seed=0):
        import torch
        self.torch, self.pipe, self.L, self.c, self.seed, self.calls = torch, pipe, L, ctx_len, seed, 0

    def predict_batch(self, ctx):
        torch = self.torch
        B, T, D = ctx.shape
        x = torch.tensor(np.ascontiguousarray(ctx[:, -self.c:, :].transpose(0, 2, 1).reshape(B * D, -1)), dtype=torch.float32)
        torch.manual_seed(self.seed + self.calls); self.calls += 1
        with torch.no_grad():
            s = self.pipe.predict(x, prediction_length=self.L, num_samples=1)           # [B*D, 1, L]
        out = s[:, 0, :].detach().cpu().numpy().reshape(B, D, self.L).transpose(0, 2, 1)
        return out.astype(np.float32)


# ------------------------------------------------------------------ E3 ---------------------------------------------------------------
def train_corrector(train_arr, steps, ck_path=None, seed=0, log=print):
    """One EDM corrector per series type, trained on real windows of FRESH series of that type.  train_arr [N, T, D] with T >= 1281."""
    import torch
    D = train_arr.shape[-1]
    W = cl.Windows(train_arr, L, H, 128, 6)
    cor = cl.EDMCorrector(L, D, H, hidden=384, depth=3, M=64, seed=seed)
    if ck_path and os.path.exists(ck_path):
        st = torch.load(ck_path); cor.net.load_state_dict(st["net"]); cor.ema.load_state_dict(st["ema"]); log(f"   corrector loaded from {ck_path}")
        return cor
    t0 = time.time(); cor.fit(W, steps=steps, bs=256, seed=seed)
    log(f"   corrector trained {steps} steps in {time.time() - t0:.0f}s")
    if ck_path: torch.save(dict(net=cor.net.state_dict(), ema=cor.ema.state_dict()), ck_path)
    return cor

def corr_fn(cor, s0, seed0=7):
    return lambda fl, h, k: cor.correct(fl, h, mode="ode", sigma0=s0, seed=seed0 + k)

def select_sigma0(cor, predict, val_arr, grid=(1.0, 1.5, 2.0, 3.0), log=print):
    """Criterion (stated up front): minimise  PSD Hellinger^2 + ACF distance  of the closed-loop TAIL vs the real validation tail.  Distribution only; no MSE.
    Validation series are disjoint from training and test.  Returns best sigma0 and the table."""
    ctx, fut = cl.make_test_set(val_arr, K, L)
    tab = {}
    for s0 in grid:
        roll = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=corr_fn(cor, s0))
        p = per_series_metrics(roll, fut)
        tab[s0] = dict(score=float(np.mean(p["psd_hel2"] + p["acf_dist"])), std_ratio=float(np.mean(p["std_ratio"])), mse_all=float(np.mean(p["mse_all"])))
        log(f"   sigma0={s0}: score {tab[s0]['score']:.3f}  std_ratio {tab[s0]['std_ratio']:.2f}  mse_all {tab[s0]['mse_all']:.2f}")
    best = min(tab, key=lambda s: tab[s]["score"])
    return best, tab

def run_e3(predictors, train, val, test, steps, out_dir, grid=(1.0, 1.5, 2.0, 3.0), parrot_E=48, systems=None, corrector_on=("panda",), log=print):
    """predictors: dict name -> predict_batch.  Arms per series type: each predictor; each of corrector_on + corrector; parrot; zero (context mean).
    Returns dict system -> dict(arm -> per-series metrics), floors, chosen sigma0."""
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    for nm in test:
        if systems and nm not in systems: continue
        path = os.path.join(out_dir, f"e3_{nm}.pkl")
        if os.path.exists(path):
            res[nm] = pickle.load(open(path, "rb")); log(f"E3 {nm}: loaded from checkpoint"); continue
        log(f"E3 {nm}: train corrector")
        cor = train_corrector(train[nm], steps, ck_path=os.path.join(out_dir, f"edm_{nm}_{steps}.pt"), log=log)
        first = list(predictors)[0]
        log(f"   select sigma0 on validation ({first} + corrector)")
        s0, tab = select_sigma0(cor, predictors[first], val[nm], grid, log)
        log(f"   chosen sigma0 = {s0}")
        ctx, fut = cl.make_test_set(test[nm], K, L)
        arms = {}
        for pn, fn in predictors.items():
            t0 = time.time(); arms[pn] = cl.closed_loop(fn, ctx, K, L, h_len=H); log(f"   {pn} done {time.time() - t0:.0f}s")
            if pn in corrector_on:
                t0 = time.time(); arms[pn + "+corr"] = cl.closed_loop(fn, ctx, K, L, h_len=H, correct=corr_fn(cor, s0)); log(f"   {pn}+corr done {time.time() - t0:.0f}s")
        arms["parrot"] = lh.parrot_batch(ctx, K * L, parrot_E)
        arms["zero(ctx mean)"] = np.zeros_like(fut)
        per = {a: per_series_metrics(r, fut) for a, r in arms.items()}
        out = dict(per=per, floor=floor_metrics(fut), sigma0=s0, sigma_table=tab, n=len(fut))
        res[nm] = out
        pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
        for a, p in per.items():
            log(f"   {nm:20s} {a:16s} std {p['std_ratio'].mean():.2f} | psd {p['psd_hel2'].mean():.3f} | acf {p['acf_dist'].mean():.3f} | w1 {p['w1'].mean():.3f} | "
                f"mse c1 {p['mse_c1'].mean():.2f} all {p['mse_all'].mean():.2f}")
    return res

def e3_table(res, base="panda", cor="panda+corr"):
    """Flat table + paired comparison (corrector vs its base) per system."""
    rows, pair = [], []
    for nm, o in res.items():
        for a, p in o["per"].items():
            rows.append(dict(system=nm, arm=a, **{k: float(v.mean()) for k, v in p.items()}, **{k + "_se": float(v.std(ddof=1) / np.sqrt(len(v))) for k, v in p.items()}))
        rows.append(dict(system=nm, arm="real_vs_real(floor)", **o["floor"]))
        if cor in o["per"]:
            r = dict(system=nm, sigma0=o["sigma0"], n=o["n"])
            for k in ("psd_hel2", "acf_dist", "w1", "mse_c1", "mse_all"):
                w, d, se = paired_win(o["per"][base], o["per"][cor], k)
                r[k + "_win"], r[k + "_diff"], r[k + "_diff_se"] = w, d, se
            pair.append(r)
    return rows, pair
