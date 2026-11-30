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
    store, meta = {}, dict(config=name, dt=dt, r=r, D=D, **{k: v for k, v in cfg.items() if not isinstance(v, (list, tuple)) or k in ("SIGMA_GRID", "LP_GRID")})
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
        if f"{mode}@{s_big}" not in store.get(f"test|{pname}|x", {}):
            evaluate("test", f"{mode}@{s_big}", mk(mode, s_big, "test"))
    evaluate("test", f"lowpass@{sel['lowpass']}", lambda fl, h, k: cor.lowpass(fl, h, sel["lowpass"]))
    evaluate("test", "gated_res_ode", mk("ode", sel["ode"], "test"), gate=lambda fl, h, k: cor.gate_score(fl, h) > tau_res)
    evaluate("test", "gen_ode", mk("ode", 8.0, "test", True), predict=pb)  # corrector alone: Panda output is discarded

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

    # posterior mean vs sample (teacher-forced histories), as in the toy suite
    full = np.concatenate([ctx_te, fut_te], 1)
    pm, ps = [], []
    for k in range(K):
        s = ctx_te.shape[1] + k * L
        hist_k, truth_k = full[:, s - H:s], fut_te[:, k * L:(k + 1) * L]
        pm.append(((cor.posterior_mean(hist_k) - truth_k) ** 2).mean((1, 2)))
        ps.append(((cor.posterior_sample(hist_k, "ode", seed=11 + k) - truth_k) ** 2).mean((1, 2)))
    store["test|pm|mse_mean"], store["test|pm|mse_ode"] = np.stack(pm).astype(np.float32), np.stack(ps).astype(np.float32)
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
    pc = cl.PairedRegressionCorrector(L, D, H).fit(np.concatenate(fl_), np.concatenate(hs_), np.concatenate(tr_), steps=1500)
    evaluate("test", "paired", lambda fl, h, k: pc.correct(fl, h))

    meta["wall_s"] = time.time() - t_sys
    meta["panda_calls"] = pred.n_calls
    meta["sec_per_call"] = pred.sec_per_call
    os.makedirs(results_dir, exist_ok=True)
    np.savez_compressed(out_path, **store)
    json.dump(meta, open(out_path.replace(".npz", "_meta.json"), "w"), indent=1)
    log(f"=== {name} done in {meta['wall_s'] / 60:.1f} min ({pred.n_calls} calls) -> {out_path}")
    return store, meta
