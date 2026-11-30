"""
corrpanda.py -- Panda vs Panda + corrector experiment logic (uses corrlib.py).
Embedded verbatim into panda_corrector_experiments.ipynb; tested here with a stub predictor.
"""
import os, time, json
import numpy as np
import torch
import corrlib as cl

K, L, H = 6, 128, 32
LATE = slice(2, 6)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------------------------------------
# Predictors
# ------------------------------------------------------------------------------------------------
class PandaPredictor:
    """Adapter: normalised context [B,T,D] -> next L samples [B,L,D].  Loops per trajectory (channel attention couples
    channels of one call, so trajectories must never be batched as channels).  Memoises identical contexts."""
    name = "panda"

    def __init__(self, pipeline, L=128, ctx_len=512, convention="time_first"):
        self.pl, self.L, self.c, self.conv = pipeline, L, ctx_len, convention
        self.memo, self.n_calls, self.t_total = {}, 0, 0.0

    def _call(self, c):  # c [512, D] float32
        D = c.shape[1]
        x = torch.tensor(c if self.conv == "time_first" else c.T, dtype=torch.float32)
        t0 = time.time()
        with torch.no_grad():
            pred = self.pl.predict(x, self.L, limit_prediction_length=False, sliding_context=True)
        self.t_total += time.time() - t0
        self.n_calls += 1
        p = pred.detach().cpu().numpy() if torch.is_tensor(pred) else np.asarray(pred)
        p = np.squeeze(p)
        if p.ndim == 1:
            p = p[:, None]
        if p.shape == (self.L, D):
            out = p
        elif p.shape == (D, self.L):
            out = p.T
        else:
            raise ValueError(f"unexpected Panda output shape {p.shape} for D={D}, L={self.L}")
        return out.astype(np.float32)

    def predict_batch(self, ctx):
        outs = []
        for b in range(len(ctx)):
            c = np.ascontiguousarray(ctx[b, -self.c:, :], dtype=np.float32)
            key = c.tobytes()
            if key not in self.memo:
                self.memo[key] = self._call(c)
            outs.append(self.memo[key])
        return np.stack(outs)

    @property
    def sec_per_call(self):
        return self.t_total / max(self.n_calls, 1)


def probe_panda(pipeline, L=128, ctx_len=512, verbose=True):
    """Decide the input convention empirically (clean sinusoids, known continuation), check determinism and timing."""
    t = np.arange(ctx_len + L) * 0.1
    series = np.stack([np.sin(t), np.sin(1.3 * t + 0.5), np.cos(0.7 * t)], 1).astype(np.float32)
    res = {}
    for D in (1, 3):
        for conv in ("time_first", "channel_first"):
            p = PandaPredictor(pipeline, L, ctx_len, conv)
            try:
                out = p.predict_batch(series[None, :ctx_len, :D])[0]
                err = float(np.abs(out - series[ctx_len:, :D]).mean())
                cont = float(np.abs(out[0] - series[ctx_len - 1, :D]).mean())
            except Exception as e:  # wrong convention may raise
                err, cont = float("inf"), float("inf")
                if verbose:
                    print(f"  D={D} {conv}: error {type(e).__name__}: {str(e)[:100]}")
            res[(D, conv)] = (err, cont)
            if verbose:
                print(f"  D={D} {conv:13s}: MAE vs true continuation {err:.4f}   |first step - last context| {cont:.4f}")
    best = {}
    for D in (1, 3):
        best[D] = min(("time_first", "channel_first"), key=lambda c: res[(D, c)][0])
    conv = best[3]
    ok = res[(3, conv)][0] < 0.3
    p = PandaPredictor(pipeline, L, ctx_len, conv)
    a = p._call(series[:ctx_len, :3].copy())
    b = p._call(series[:ctx_len, :3].copy())
    det = float(np.abs(a - b).max())
    t0 = time.time()
    p._call(series[:ctx_len, :3].copy())
    sec = time.time() - t0
    if verbose:
        print(f"chosen convention: {conv}  (sinusoid MAE {res[(3, conv)][0]:.4f}; threshold 0.3 -> {'OK' if ok else 'FAILED'})")
        print(f"same-input determinism (max abs diff of two calls): {det:.2e}   |  {sec:.2f} s per call (D=3)")
    return conv, ok, det, sec


# ------------------------------------------------------------------------------------------------
# One system
# ------------------------------------------------------------------------------------------------
def run_system(name, make_predictor, cfg, results_dir, ckpt_dir):
    """make_predictor(D, W) -> predictor with predict_batch.  cfg: dict(N_TEST, N_VAL, N_PAIR, N_TRAIN, EDM_STEPS,
    SIGMA_GRID, SIGMA_BIG, LP_GRID)."""
    out_path = os.path.join(results_dir, f"{name.replace('@', '_at_')}.npz")
    if os.path.exists(out_path):
        log(f"{name}: cached -> {out_path}")
        return dict(np.load(out_path)), json.load(open(out_path.replace(".npz", "_meta.json")))
    t_sys = time.time()
    base, dt = cl.parse_system(name)
    D = cl.SYSTEMS[base]["D"]
    r = cl.predictability_ratio(name, L)
    log(f"=== {name}: D={D} dt={dt} r={r}")
    tr = cl.simulate(name, cfg["N_TRAIN"], 2400, 1000)
    va = cl.simulate(name, cfg["N_VAL"], 1400, 2100)
    te = cl.simulate(name, cfg["N_TEST"], 1400, 3000)
    rt = cl.simulate(name, 60, 1400, 4000)
    rc = cl.simulate(name, 60, 1400, 5000)
    W = cl.Windows(tr, L, H, 128, K)
    ref = cl.Reference(rt, rc, L, K)
    ctx_te, fut_te = cl.make_test_set(te, K, L)
    ctx_va, fut_va = cl.make_test_set(va, K, L)

    # corrector (real windows only) -- cached
    os.makedirs(ckpt_dir, exist_ok=True)
    ck = os.path.join(ckpt_dir, f"edm_{name.replace('@', '_at_')}_{cfg['EDM_STEPS']}.pt")
    cor = cl.EDMCorrector(L, D, H, hidden=384, depth=3, M=64)
    if os.path.exists(ck):
        st = torch.load(ck)
        cor.net.load_state_dict(st["net"]); cor.ema.load_state_dict(st["ema"])
        log(f"corrector loaded from {ck}")
    else:
        t0 = time.time()
        cor.fit(W, steps=cfg["EDM_STEPS"], bs=256, verbose=False)
        torch.save(dict(net=cor.net.state_dict(), ema=cor.ema.state_dict()), ck)
        log(f"corrector trained in {time.time() - t0:.0f}s")

    pred = make_predictor(D, W)
    pb = pred.predict_batch
    store, meta = {}, dict(config=name, dt=dt, r=r, D=D, cfg={k: v for k, v in cfg.items()})
    pname = "panda"

    def record(split, arm, m, applied=None):
        for met in ("mae", "nnd", "std"):
            store[f"{split}|{pname}|{arm}|{met}"] = m[met].astype(np.float32)
        store[f"{split}|{pname}|{arm}|mmd"] = np.asarray(m["mmd"], np.float32)
        store[f"{split}|{pname}|{arm}|lsd"] = np.asarray(m["lsd"], np.float32)
        if applied is not None:
            store[f"{split}|{pname}|{arm}|applied"] = np.asarray(applied, np.float32)

    def evaluate(split, arm, correct=None, gate=None, predict=None):
        ctx, fut = (ctx_te, fut_te) if split == "test" else (ctx_va, fut_va)
        roll, flawed, applied = cl.closed_loop(predict or pb, ctx, K, L, correct=correct, gate=gate, h_len=H, return_flawed=True)
        m = cl.chunk_metrics(ref, roll, fut, K, L)
        record(split, arm, m, applied.mean(1) if gate is not None else None)
        log(f"  {split:4s} {arm:18s} MAE c1 {m['mae'][0].mean():.3f} c2 {m['mae'][1].mean():.3f} late {m['mae'][LATE].mean():.3f} | "
            f"NND late {m['nnd'][LATE].mean():.2f} | MMD2 late {m['mmd'][LATE].mean():.4f} | std late {m['std'][LATE].mean():.2f}"
            f"   [{pred.n_calls} Panda calls, {pred.t_total / 60:.1f} min]")
        return m, roll

    seed_of = {"val": 100_000, "test": 200_000}

    def mk(mode, s0, split, noise=False):
        return lambda fl, h, k: cor.correct(fl, h, mode=mode, sigma0=s0, noise_init=noise, seed=seed_of[split] + k)

    # ---- Stage A: diagnosis, no corrector ---------------------------------------------------------
    m_real = cl.chunk_metrics(ref, fut_te, fut_te, K, L)
    for met in ("nnd", "std", "mmd", "lsd"):
        store[f"test|real|real|{met}"] = np.asarray(m_real[met], np.float32)
    evaluate("test", "none")
    orc = cl.oracle_chunks(pb, ctx_te, fut_te, K, L)
    record("test", "oracle_none", cl.chunk_metrics(ref, orc, fut_te, K, L))
    log(f"  test oracle_none (teacher-forced) NND late {store['test|panda|oracle_none|nnd'][LATE].mean():.2f}")
    if D > 1:
        evaluate("test", "proj_nn", lambda fl, h, k: cl.nn_projection(ref, fl), predict=pb)

    # ---- Stage B: choose sigma0 on validation trajectories ----------------------------------------
    evaluate("val", "none")
    for mode in ("tweedie", "ode", "sde"):
        for s0 in cfg["SIGMA_GRID"]:
            evaluate("val", f"{mode}@{s0}", mk(mode, s0, "val"))
    for m_cut in cfg["LP_GRID"]:
        evaluate("val", f"lowpass@{m_cut}", lambda fl, h, k, m_cut=m_cut: cor.lowpass(fl, h, m_cut))

    def vstat(arm, met, sl):
        return float(store[f"val|{pname}|{arm}|{met}"][sl].mean())

    mae12_none = vstat("none", "mae", slice(0, 2))
    sel = {}
    for mode in ("tweedie", "ode", "sde"):
        feas = [(vstat(f"{mode}@{s0}", "nnd", LATE), s0) for s0 in cfg["SIGMA_GRID"]
                if vstat(f"{mode}@{s0}", "mae", slice(0, 2)) <= 1.05 * mae12_none]
        sel[mode] = min(feas)[1] if feas else cfg["SIGMA_GRID"][0]
    feas = [(vstat(f"lowpass@{m}", "nnd", LATE), m) for m in cfg["LP_GRID"]
            if vstat(f"lowpass@{m}", "mae", slice(0, 2)) <= 1.05 * mae12_none]
    sel["lowpass"] = min(feas)[1] if feas else cfg["LP_GRID"][-1]
    meta["selected"] = sel
    log(f"  selected on validation: {sel}")

    # ---- gate calibration on REAL chunks only -------------------------------------------------------
    sc_real, nnd_real = [], []
    for k in range(K):
        ch, hs = ref.real_chunk_with_hist(k, H)
        sc_real.append(cor.gate_score(ch, hs))
        nnd_real.append(ref.nnd(ch))
    sc_real, nnd_real = np.stack(sc_real), np.stack(nnd_real)
    tau_res, tau_nnd = float(np.percentile(sc_real, 95)), float(np.percentile(nnd_real, 95))
    meta.update(tau_res=tau_res, tau_nnd=tau_nnd)
    store["gate|score_real"], store["gate|nnd_real"] = sc_real.astype(np.float32), nnd_real.astype(np.float32)

    # ---- Stage C: test arms ------------------------------------------------------------------------
    for mode in ("tweedie", "ode", "sde"):
        evaluate("test", f"{mode}@{sel[mode]}", mk(mode, sel[mode], "test"))
    s_big = cfg["SIGMA_BIG"]
    for mode in ("tweedie", "ode"):
        evaluate("test", f"{mode}@{s_big}", mk(mode, s_big, "test"))
    evaluate("test", f"lowpass@{sel['lowpass']}", lambda fl, h, k: cor.lowpass(fl, h, sel["lowpass"]))
    evaluate("test", "gated_res_ode", mk("ode", sel["ode"], "test"), gate=lambda fl, h, k: cor.gate_score(fl, h) > tau_res)
    # corrector alone (no Panda in the loop): start the reverse process from pure noise at sigma = 8, conditioned on history
    evaluate("test", "gen_ode", mk("ode", 8.0, "test", True),
             predict=lambda ctx: np.zeros((len(ctx), L, D), np.float32))

    # scores of Panda's own (uncorrected) chunks + benefit labels
    roll0 = cl.closed_loop(pb, ctx_te, K, L, h_len=H)
    sc_fl, nnd_fl, ben = [], [], []
    traj = ctx_te.copy()
    for k in range(K):
        fl = roll0[:, k * L:(k + 1) * L]
        hist = traj[:, -H:]
        sc_fl.append(cor.gate_score(fl, hist))
        nnd_fl.append(ref.nnd(fl))
        cor_k = cor.correct(fl, hist, mode="ode", sigma0=sel["ode"], seed=9 + k)
        tk = fut_te[:, k * L:(k + 1) * L]
        ben.append(np.abs(fl - tk).mean((1, 2)) - np.abs(cor_k - tk).mean((1, 2)))
        traj = np.concatenate([traj, fl], 1)
    store["gate|score_flawed"], store["gate|nnd_flawed"], store["gate|benefit"] = (
        np.stack(sc_fl).astype(np.float32), np.stack(nnd_fl).astype(np.float32), np.stack(ben).astype(np.float32))

    # posterior mean vs sample (teacher-forced histories); unbiased Monte-Carlo estimator as in the toy suite
    full = np.concatenate([ctx_te, fut_te], 1)
    t8 = {k_: [] for k_ in ("mean_raw", "mean_unb", "samp_ode")}
    for k in range(K):
        s = ctx_te.shape[1] + k * L
        hist_k, truth_k = full[:, s - H:s], fut_te[:, k * L:(k + 1) * L]
        S = cor.posterior_samples(hist_k, n_samples=16, sigma_start=8.0, mode="ode", seed=11 + k)
        m_ = S.mean(0); ns = S.shape[0]
        raw = ((m_ - truth_k) ** 2).mean((1, 2))
        spread = ((S - m_[None]) ** 2).mean((2, 3)).sum(0) / (ns * (ns - 1))
        t8["mean_raw"].append(raw); t8["mean_unb"].append(raw - spread)
        t8["samp_ode"].append(((S - truth_k[None]) ** 2).mean((2, 3)).mean(0))
    for nm, arr in t8.items():
        store[f"test|pm|{nm}"] = np.stack(arr).astype(np.float32)
    store["test|pm|mse_panda_tf"] = np.stack([((orc[:, k * L:(k + 1) * L] - fut_te[:, k * L:(k + 1) * L]) ** 2).mean((1, 2))
                                              for k in range(K)]).astype(np.float32)

    # ---- paired-regression baseline trained on Panda's own rollouts ----------------------------------
    rng = np.random.default_rng(77)
    n_roll = cfg["N_PAIR"]
    i = rng.integers(0, tr.shape[0], n_roll)
    s0_ = rng.integers(0, tr.shape[1] - (512 + K * L), n_roll)
    seg = tr[i[:, None], s0_[:, None] + np.arange(512 + K * L)[None, :]]
    c0, f0 = cl.make_test_set(seg, K, L)
    rl = cl.closed_loop(pb, c0, K, L, h_len=H)
    fl_, hs_, tr_ = [], [], []
    traj_ = c0.copy()
    for k in range(K):
        fl_.append(rl[:, k * L:(k + 1) * L]); hs_.append(traj_[:, -H:]); tr_.append(f0[:, k * L:(k + 1) * L])
        traj_ = np.concatenate([traj_, rl[:, k * L:(k + 1) * L]], 1)
    pc = cl.PairedRegressionCorrector(L, D, H).fit(np.concatenate(fl_), np.concatenate(hs_), np.concatenate(tr_), groups=np.tile(np.arange(n_roll), K), steps=1500)
    evaluate("test", "paired", lambda fl, h, k: pc.correct(fl, h))

    meta["wall_s"] = time.time() - t_sys
    meta["panda_calls"] = pred.n_calls
    meta["sec_per_call"] = pred.sec_per_call
    os.makedirs(results_dir, exist_ok=True)
    np.savez_compressed(out_path, **store)
    json.dump(meta, open(out_path.replace(".npz", "_meta.json"), "w"), indent=1)
    log(f"=== {name} done in {meta['wall_s'] / 60:.1f} min ({pred.n_calls} calls) -> {out_path}")
    return store, meta


# ------------------------------------------------------------------------------------------------
# Wrapper for call counting (stub or any predictor)
# ------------------------------------------------------------------------------------------------
class Counting:
    def __init__(self, pred):
        self.pred, self.n_calls, self.t_total = pred, 0, 0.0

    def predict_batch(self, ctx):
        t0 = time.time()
        out = self.pred.predict_batch(ctx)
        self.t_total += time.time() - t0
        self.n_calls += len(ctx)
        return out

    @property
    def sec_per_call(self):
        return self.t_total / max(self.n_calls, 1)


# ------------------------------------------------------------------------------------------------
# Analysis with pre-registered decision rules (PREREG_panda_v3.md)
# ------------------------------------------------------------------------------------------------
def _late(a):
    return a[LATE].mean(0)


def _holm(ps):
    ps = np.asarray(ps, float)
    order = np.argsort(ps)
    m = len(ps)
    adj, run = np.empty(m), 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * ps[i])
        adj[i] = min(1.0, run)
    return adj


def _wil(a, b):
    from scipy.stats import wilcoxon
    try:
        return float(wilcoxon(a, b).pvalue)
    except ValueError:
        return 1.0


def analyze_panda(results_dir, systems, chaotic=("lorenz63", "rossler"), verbose=True):
    from sklearn.metrics import roc_auc_score
    R = {}
    for s in systems:
        f = os.path.join(results_dir, f"{s.replace('@', '_at_')}.npz")
        if os.path.exists(f):
            R[s] = (dict(np.load(f)), json.load(open(f.replace(".npz", "_meta.json"))))
    out, V = [], {}
    P = out.append
    g = lambda z, arm, met, split="test": z[f"{split}|panda|{arm}|{met}"]
    P("# Panda vs Panda + corrector -- results\n")
    P("NND = distance to the real attractor / same for independent real chunks (real = 1.0); std = amplitude ratio (real = 1.0); "
      "MAE in normalised units. Late = chunks 3-6.\n")
    P("| system | arm | MAE c1 | MAE c2 | MAE late | NND late | std late | MMD2 late | LSD late | applied |\n|---|---|---|---|---|---|---|---|---|---|")
    for s, (z, m) in R.items():
        sel = m["selected"]
        arms = ["none", f"tweedie@{sel['tweedie']}", f"ode@{sel['ode']}", f"sde@{sel['sde']}", f"lowpass@{sel['lowpass']}",
                f"tweedie@{m['cfg']['SIGMA_BIG']}", f"ode@{m['cfg']['SIGMA_BIG']}", "gated_res_ode", "paired", "gen_ode", "proj_nn", "oracle_none"]
        for a in arms:
            if f"test|panda|{a}|mae" not in z:
                continue
            ap = z.get(f"test|panda|{a}|applied")
            P(f"| {s} | {a} | {g(z,a,'mae')[0].mean():.3f} | {g(z,a,'mae')[1].mean():.3f} | {_late(g(z,a,'mae')).mean():.3f} | "
              f"{_late(g(z,a,'nnd')).mean():.2f} | {_late(g(z,a,'std')).mean():.2f} | {g(z,a,'mmd')[LATE].mean():.4f} | "
              f"{g(z,a,'lsd')[LATE].mean():.2f} | {'' if ap is None else f'{ap.mean():.2f}'} |")
        P(f"| {s} | real chunks | - | - | - | {z['test|real|real|nnd'][LATE].mean():.2f} | {z['test|real|real|std'][LATE].mean():.2f} | "
          f"{z['test|real|real|mmd'][LATE].mean():.4f} | {z['test|real|real|lsd'][LATE].mean():.2f} | |")
    P("")
    # P0 / P1
    P("## P0/P1. Is there a fidelity problem to fix, and is it feedback or objective?\n")
    P("| system | Panda late NND | oracle late NND | feedback share | Panda late MMD2 | real MMD2 | P0 (NND>1.5 and MMD2>3x real) |\n|---|---|---|---|---|---|---|")
    p0 = {}
    for s, (z, m) in R.items():
        n0, no = _late(g(z, "none", "nnd")).mean(), _late(g(z, "oracle_none", "nnd")).mean()
        mm, mr = g(z, "none", "mmd")[LATE].mean(), z["test|real|real|mmd"][LATE].mean()
        share = (n0 - no) / max(n0 - 1.0, 1e-9)
        p0[s] = (n0 > 1.5) and (mm > 3 * max(mr, 1e-4))
        P(f"| {s} | {n0:.2f} | {no:.2f} | {share:.2f} | {mm:.4f} | {mr:.4f} | {p0[s]} |")
    V["P0"] = {s: bool(v) for s, v in p0.items()}
    P("")
    # P2
    P("## P2. Validation-selected ODE corrector: fidelity gain without harm\n")
    P("| system | sigma0 | NND none | NND ode | reduction | p | p(Holm) | MAE c1-2 ratio | late MAE ratio | pass |\n|---|---|---|---|---|---|---|---|---|---|")
    rows, ps = [], []
    for s, (z, m) in R.items():
        s0 = m["selected"]["ode"]
        a0, a1 = _late(g(z, "none", "nnd")), _late(g(z, f"ode@{s0}", "nnd"))
        ps.append(_wil(a0, a1))
        rows.append((s, s0, a0.mean(), a1.mean(), 1 - a1.mean() / a0.mean(),
                     g(z, f"ode@{s0}", "mae")[:2].mean() / g(z, "none", "mae")[:2].mean(),
                     _late(g(z, f"ode@{s0}", "mae")).mean() / _late(g(z, "none", "mae")).mean()))
    adj = _holm(ps) if ps else []
    V["P2"] = {}
    for (s, s0, n0, n1, red, mr, lr), p, pa in zip(rows, ps, adj):
        ok = (red >= 0.25) and (pa < 0.05) and (mr <= 1.05)
        V["P2"][s] = bool(ok)
        P(f"| {s} | {s0} | {n0:.2f} | {n1:.2f} | {red*100:.0f}% | {p:.1e} | {pa:.1e} | {mr:.2f} | {lr:.2f} | {ok} |")
    P("")
    # P3 synergy
    P("## P3. Synergy: Panda + corrector vs Panda alone vs corrector alone (generator)\n")
    P("| system | MAE c1-2: Panda / +ODE / generator | late NND: Panda / +ODE / generator | synergy (ODE best on both) |\n|---|---|---|---|")
    V["P3"] = {}
    for s, (z, m) in R.items():
        s0 = m["selected"]["ode"]
        mae = [g(z, a, "mae")[:2].mean() for a in ("none", f"ode@{s0}", "gen_ode")]
        nn = [_late(g(z, a, "nnd")).mean() for a in ("none", f"ode@{s0}", "gen_ode")]
        ok = (mae[1] < min(mae[0], mae[2])) and (nn[1] < min(nn[0], nn[2]))
        V["P3"][s] = bool(ok)
        P(f"| {s} | {mae[0]:.3f} / {mae[1]:.3f} / {mae[2]:.3f} | {nn[0]:.2f} / {nn[1]:.2f} / {nn[2]:.2f} | {ok} |")
    P("")
    # P4 paired
    P("## P4. Paired-regression corrector (trained on Panda's own rollouts)\n")
    P("| system | late NND: Panda / ODE / paired | reduction ODE | reduction paired | MAE c1-2: Panda / ODE / paired |\n|---|---|---|---|---|")
    for s, (z, m) in R.items():
        s0 = m["selected"]["ode"]
        n0, n1, n2 = (_late(g(z, a, "nnd")).mean() for a in ("none", f"ode@{s0}", "paired"))
        mae = [g(z, a, "mae")[:2].mean() for a in ("none", f"ode@{s0}", "paired")]
        P(f"| {s} | {n0:.2f} / {n1:.2f} / {n2:.2f} | {(1-n1/n0)*100:.0f}% | {(1-n2/n0)*100:.0f}% | {mae[0]:.3f} / {mae[1]:.3f} / {mae[2]:.3f} |")
    P("")
    # P5 gate
    P("## P5. Gate\n")
    P("| system | AUROC Panda-vs-real (all chunks) | AUROC (late) | fraction corrected | gain kept | MAE ratio (gated/none) |\n|---|---|---|---|---|---|")
    V["P5"] = {}
    for s, (z, m) in R.items():
        s0 = m["selected"]["ode"]
        sf, sr = z["gate|score_flawed"], z["gate|score_real"]
        y = np.r_[np.ones(sf.size), np.zeros(sr.size)]
        a_all = roc_auc_score(y, np.r_[sf.ravel(), sr.ravel()])
        a_late = roc_auc_score(np.r_[np.ones(sf[LATE].size), np.zeros(sr.size)], np.r_[sf[LATE].ravel(), sr.ravel()])
        n0, n1, ng = (_late(g(z, a, "nnd")).mean() for a in ("none", f"ode@{s0}", "gated_res_ode"))
        kept = (n0 - ng) / max(n0 - n1, 1e-9)
        fr = g(z, "gated_res_ode", "applied").mean()
        gm = g(z, "gated_res_ode", "mae").mean() / g(z, "none", "mae").mean()
        V["P5"][s] = dict(auroc=float(a_all), kept=float(kept), frac=float(fr), mae_ratio=float(gm))
        P(f"| {s} | {a_all:.2f} | {a_late:.2f} | {fr:.2f} | {kept*100:.0f}% | {gm:.3f} |")
    P("")
    # P6 Tweedie vs sampling
    P("## P6. One-shot Tweedie vs sampling at large sigma0\n")
    P("| system | late NND tweedie | late NND ode | ratio | late MMD2 tweedie | late MMD2 ode |\n|---|---|---|---|---|---|")
    c6 = 0
    for s, (z, m) in R.items():
        sb = m["cfg"]["SIGMA_BIG"]
        a, b = _late(g(z, f"tweedie@{sb}", "nnd")).mean(), _late(g(z, f"ode@{sb}", "nnd")).mean()
        ma, mb = g(z, f"tweedie@{sb}", "mmd")[LATE].mean(), g(z, f"ode@{sb}", "mmd")[LATE].mean()
        c6 += (a / b >= 1.25)
        P(f"| {s} | {a:.2f} | {b:.2f} | {a/b:.2f} | {ma:.4f} | {mb:.4f} |")
    V["P6"] = f"{c6}/{len(R)} systems with NND ratio >= 1.25"
    P("")
    # P7 2x law
    P("## P7. Distortion-perception check (learned model, teacher-forced histories)\n")
    P("| system | r | ratio MSE(ODE sample)/MSE(posterior mean) by chunk 1..6 | Panda teacher-forced MSE / posterior-mean MSE (chunk 1) |\n|---|---|---|---|")
    for s, (z, m) in R.items():
        rat = [z["test|pm|samp_ode"][k].mean() / z["test|pm|mean_unb"][k].mean() for k in range(K)]
        P(f"| {s} | {m['r']} | " + " ".join(f"{x:.2f}" for x in rat) + f" | {z['test|pm|mse_panda_tf'][0].mean() / z['test|pm|mean_unb'][0].mean():.2f} |")
    P("")
    P("## Mechanical verdicts\n")
    for k, v in V.items():
        P(f"* **{k}**: {v}")
    txt = "\n".join(out)
    open(os.path.join(results_dir, "panda_results_summary.md"), "w").write(txt)
    json.dump(V, open(os.path.join(results_dir, "verdicts.json"), "w"), indent=1)
    if verbose:
        print(txt)
    return R, V


def plot_panda(R, results_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(R)
    fig, axes = plt.subplots(2, n, figsize=(5 * n, 8), squeeze=False)
    for j, (s, (z, m)) in enumerate(R.items()):
        sel = m["selected"]
        for met, ax in (("nnd", axes[0, j]), ("mae", axes[1, j])):
            for arm, lab, st in (("none", "Panda", "k-"), (f"ode@{sel['ode']}", f"+ODE s0={sel['ode']}", "b-"),
                                 (f"sde@{sel['sde']}", f"+SDE s0={sel['sde']}", "g-"), (f"tweedie@{sel['tweedie']}", "+Tweedie", "r--"),
                                 ("gen_ode", "generator only", "m:"), ("paired", "paired MSE", "c-."), ("oracle_none", "Panda teacher-forced", "k:")):
                key = f"test|panda|{arm}|{met}"
                if key in z:
                    ax.plot(range(1, K + 1), z[key].mean(1), st, label=lab)
            if met == "nnd":
                ax.axhline(1.0, color="gray", lw=0.8); ax.set_yscale("log")
            ax.set_title(f"{s}: {'distance to attractor (real=1)' if met == 'nnd' else 'MAE'}"); ax.set_xlabel("chunk")
        axes[0, j].legend(fontsize=7)
    plt.tight_layout()
    plt.savefig(os.path.join(results_dir, "fig_panda_by_chunk.png"), dpi=130)
    plt.show()
