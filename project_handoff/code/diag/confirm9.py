"""
confirm9.py -- ZERO-SHOT corrector pilot.  One channel-independent corrector, pretrained ONCE on a pool of real dynamical systems, applied unchanged to
HELD-OUT systems (never seen in pretraining, including never in its tuning), against context-only / pretrain-library baselines.

Question: does a pretrained, system-agnostic corrector improve long closed-loop rollouts of a frozen forecaster (Panda) on systems it has never seen,
and does that beat what a plain pretrain-library analog (kNN) or a context-only generator (parrot, AR, IAAFT) gets?  Everything else (why, kill criteria) is in
claude/Confirm9-design-and-readout-rules.md; thresholds are fixed in readout9.py BEFORE results are looked at.

Design choices that are confounds and must stay visible in any write-up
  * channel independent: the corrector sees ONE channel at a time (D=1), so it cannot use cross-channel coupling.  It works for any D (3,4,6,1) but this is a
    capability restriction relative to confirm7/8 (D=3 corrector).  Panda still sees all channels.
  * no system embedding, no per-system prior std: prior std s per DCT coefficient is the POOLED one.  Zero-shot means exactly that.
  * corrector size / steps are NOT tuned.  Equal tuning budget is applied only where a method has a free knob: sigma0 grid (10 settings: 4 v1 + 6 v2) vs kNN key_len grid
    (10 settings), both selected on the SAME validation systems with the SAME score3.  parrot (E=48) and AR(24) use fixed defaults, as in confirm7.
  * the judge (one-step kNN model for dc_abs) is fitted on OTHER trajectories of the held-out system; arms never see them.
"""
import os, json, glob, pickle, time, math
import numpy as np
import corrlib as cl, lhlib as lh
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm2 as c2, confirm6 as c6, confirm7 as c7

L, K, H, TAIL, NSTEP = dg.L, dg.K, cf.H, dg.TAIL, 4096
SIG1 = (1.0, 2.0, 3.0, 5.0); SIG2 = (1.0, 2.0, 3.0, 5.0, 8.0, 12.0)
KEYS = (4, 8, 12, 16, 24, 32, 48, 64, 96, 128)             # 10 settings = |SIG1| + |SIG2|
assert len(KEYS) == len(SIG1) + len(SIG2)

# regular (non-chaotic) strata are split BY FAMILY, so a system never straddles pretrain and test
NC_FAMILY = {"vdp_mu1": "vdp", "vdp_mu4": "vdp", "brusselator": "brus", "fhn_osc": "fhn", "lotka_volterra3": "lv", "coupled_osc": "coosc",
             "lorenz_rho100": "lorenz_per", "lorenz_rho160": "lorenz_per", "rossler_a0.1": "ross_per", "rossler_a0.15": "ross_per"}
NC_SPLIT = {"vdp": "test", "lorenz_per": "test", "coosc": "test", "fhn": "val", "lv": "pretrain", "ross_per": "pretrain", "brus": "excluded"}   # brus: label unresolved


# ------------------------------------------------------------------ data -----------------------------------------------------------------------------
def _split_idx(level):
    """(test_idx, judge_idx) over trajectories.  level 3 has 24 trajectories, levels 1/9 and nc have 12."""
    return (slice(0, 12), slice(12, 24)) if level == 3 else (slice(0, 6), slice(6, 12))


def build_registry(root, include=("chaotic", "regular", "real")):
    """Return list of dicts: name, stratum, split, level, D, test (array), judge (array), dt, lam, chunk_lyap, novelty.  `root` holds pool/, pool_cl1/, pool_cl9/, pool_nc/, real/."""
    fz = json.load(open(os.path.join(root, "pool", "pool_frozen.json")))["systems"]
    meta = {lv: {r["name"]: r for r in json.load(open(os.path.join(root, d, "pool_meta.json")))} for lv, d in ((3, "pool"), (1, "pool_cl1"), (9, "pool_cl9"))}
    reg = []
    for n, f in fz.items():
        for lv in f["levels"]:
            m = meta[lv].get(n)
            if m is None or not m.get("ok"): continue
            path = os.path.join(root, {3: "pool", 1: "pool_cl1", 9: "pool_cl9"}[lv], f"sys_{n}.npz")
            reg.append(dict(name=n, stratum="chaotic" if n != "Torus" else "regular", split=f["split"], level=lv, D=f["D"], path=path, dt=m["dt"], lam=m["lam"] if n != "Torus" else None,
                            chunk_lyap=m["chunk_lyap"], novelty=f["novelty"], family=n))
    if "regular" in include:
        mp = os.path.join(root, "pool_nc", "nc_meta.json")
        if os.path.exists(mp):
            for r in json.load(open(mp)):
                fam = NC_FAMILY.get(r["base"]); sp = NC_SPLIT.get(fam, "excluded")
                if not r["regular"] or sp == "excluded": continue
                reg.append(dict(name=r["name"], stratum="regular", split=sp, level=0, D=r["D"], path=os.path.join(root, "pool_nc", f"ncsys_{r['name']}.npz"), dt=None, lam=None,
                                chunk_lyap=float("nan"), novelty=float("nan"), family=fam, obs_noise=r["obs_noise"]))
    if "real" in include:
        for p in sorted(glob.glob(os.path.join(root, "real", "real_*.npz"))):
            n = os.path.basename(p)[5:-4]
            reg.append(dict(name=n, stratum="real", split="test", level=0, D=int(np.load(p)["X"].shape[-1]), path=p, dt=None, lam=None, chunk_lyap=float("nan"), novelty=float("nan"), family=n[:4] if n.startswith("ETT") else n))
    return reg


def build_dev_registry(root):
    """DEV pool for design iteration: the validation chaotic systems (level 3) plus the 'ambiguous' dysts systems in pool_dev/ (never in pretrain or test; their chaotic-vs-regular label is uncertain, which is irrelevant
    for generator metrics).  Every candidate design choice from now on is made on these; the test split is touched once per frozen candidate."""
    reg = [dict(r, split="dev") for r in build_registry(root, include=("chaotic",)) if r["name"] != "Torus" and r["level"] == 3 and r["stratum"] == "chaotic" and r["split"] == "val"]
    mp = os.path.join(root, "pool_dev", "dev_meta.json")
    if os.path.exists(mp):
        for r in json.load(open(mp)):
            reg.append(dict(name=r["name"], stratum="dev_ambig", split="dev", level=3, D=r["D"], path=os.path.join(root, "pool_dev", f"sys_{r['name']}.npz"), dt=r["dt"], lam=r["lam"],
                            chunk_lyap=r["chunk_lyap"], novelty=r["novelty"], family=r["name"]))
    return reg


def load_arrays(r):
    """Return (test_arr, judge_arr) float32 [n,4096,D] for registry entry r."""
    z = np.load(r["path"]); X = z["X"]
    if r["stratum"] == "real":
        st = z["starts"]; ends = st + NSTEP; test = []
        for i in range(len(st) - 1, -1, -1):                       # greedy from the end, non-overlapping
            if all(st[i] >= e or ends[i] <= s for s, e in [(st[j], ends[j]) for j in test]): test.append(i)
            if len(test) >= 8: break
        judge = [i for i in range(len(st)) if all(ends[i] <= st[j] or st[i] >= ends[j] for j in test)]
        keep = []                                                  # keep judge windows mutually non-overlapping
        for i in judge:
            if all(st[i] >= ends[j] or ends[i] <= st[j] for j in keep): keep.append(i)
        return X[sorted(test)], (X[keep] if keep else None)
    ti, ji = _split_idx(r["level"] if r["level"] else 1)
    return X[ti].astype(np.float32), X[ji].astype(np.float32)


def pretrain_bank(reg, root, strata=("chaotic",), traj_per_level=None, seed=0):
    """Channel-independent bank [N, 4096, 1] from pretrain systems.  Uses only trajectories OUTSIDE the test/judge slices (so a pretrain system can never leak into a test slice
    even if a system name were reused)."""
    rng = np.random.default_rng(seed); out = []
    for r in reg:
        if r["split"] != "pretrain" or r["stratum"] not in strata: continue
        X = np.load(r["path"])["X"]
        if r["stratum"] == "real": continue
        k = traj_per_level or (12 if r["level"] == 3 else 6)
        for c in range(X.shape[-1]):
            out.append(X[:k, :, c:c + 1])
    return np.concatenate(out, 0).astype(np.float32)


def val_array(reg, root, max_series=2):
    """Validation series: D=3 val systems, level 3, first `max_series` trajectories each (val systems are never test systems)."""
    out = []
    for r in reg:
        if r["split"] == "val" and r["level"] == 3 and r["D"] == 3 and r["stratum"] == "chaotic":
            out.append(np.load(r["path"])["X"][:max_series].astype(np.float32))
    return np.concatenate(out, 0)


# ------------------------------------------------------------------ channel-wise wrappers ------------------------------------------------------------
def cw_predict(pred_d1):
    """Apply a D=1 predictor to every channel independently: ctx [B,T,D] -> [B,L,D]."""
    def f(ctx):
        B, T, D = ctx.shape
        x = np.ascontiguousarray(ctx.transpose(0, 2, 1).reshape(B * D, T, 1))
        y = pred_d1(x)
        return y.reshape(B, D, -1).transpose(0, 2, 1).astype(np.float32)
    return f


def cw_correct(cor, s0, noise_init=False):
    """Channel-independent corrector hook for closed_loop(correct=...)."""
    def f(fl, hist, k):
        B, Lc, D = fl.shape
        a = np.ascontiguousarray(fl.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1))
        o = cor.correct(a, h, mode="ode", sigma0=s0, seed=7 + k, noise_init=noise_init)
        return o.reshape(B, D, Lc).transpose(0, 2, 1)
    return f


def flat_predict(ctx):
    return np.repeat(ctx[:, -1:, :], L, 1).astype(np.float32)


def train_pretrain_corrector(bank, steps, ck_path=None, seed=0, log=print):
    import torch
    W = cl.Windows(bank, L, H, 128, 6)
    cor = cl.EDMCorrector(L, 1, H, hidden=384, depth=3, M=64, seed=seed)
    if ck_path and os.path.exists(ck_path):
        st = torch.load(ck_path); cor.net.load_state_dict(st["net"]); cor.ema.load_state_dict(st["ema"]); log(f"corrector loaded {ck_path}"); return cor
    t0 = time.time(); cor.fit(W, steps=steps, bs=256, seed=seed, verbose=True); log(f"pretrain corrector {steps} steps, bank {bank.shape}, {time.time()-t0:.0f}s, params {cor.n_params()}")
    if ck_path: torch.save(dict(net=cor.net.state_dict(), ema=cor.ema.state_dict()), ck_path)
    return cor


def fit_knn_cw(bank, key_len, n_lib=60000):
    return cl.KNNAnalog(1, L, key_len=key_len, n_lib=n_lib).fit(cl.Windows(bank, L, H, 128, 6))


# ------------------------------------------------------------------ tuning on validation systems (same data, same score, same budget) ---------------
def val_score3(roll, fut):
    per = cf.per_series_metrics(roll, fut); D = fut.shape[-1]; kl = []
    for i in range(len(fut)):
        r, g = lh._sv(fut[i, -TAIL:], D), lh._sv(roll[i, -TAIL:], D); kl.append(lh.kl_gmm(r, g, 0.15 * float(r.std())))
    return c2.score2(per) + float(np.log1p(max(np.mean(kl), 0.0)))


def select_all(predict, cor, bank, val_arr, log=print):
    """sigma0 for v1 / v2 (10 evaluations), key_len for the kNN (10 evaluations)."""
    ctx, fut = cl.make_test_set(val_arr, K, L); sel = dict(t1={}, t2={}, tk={})
    for s in SIG1: sel["t1"][s] = val_score3(cl.closed_loop(predict, ctx, K, L, h_len=H, correct=cw_correct(cor, s, False)), fut)
    for s in SIG2: sel["t2"][s] = val_score3(cl.closed_loop(predict, ctx, K, L, h_len=H, correct=cw_correct(cor, s, True)), fut)
    for kl_ in KEYS:
        kn = fit_knn_cw(bank, kl_); sel["tk"][kl_] = val_score3(cl.closed_loop(cw_predict(kn.predict_batch), ctx, K, L, h_len=H), fut)
    sel["panda"] = val_score3(cl.closed_loop(predict, ctx, K, L, h_len=H), fut)
    sel["s_v1"], sel["s_v2"], sel["key"] = min(sel["t1"], key=sel["t1"].get), min(sel["t2"], key=sel["t2"].get), min(sel["tk"], key=sel["tk"].get)
    log(f"select: panda {sel['panda']:.2f} | v1 { {k: round(v,2) for k,v in sel['t1'].items()} } -> {sel['s_v1']} | v2 { {k: round(v,2) for k,v in sel['t2'].items()} } -> {sel['s_v2']} | knn { {k: round(v,2) for k,v in sel['tk'].items()} } -> {sel['key']}")
    return sel


# ------------------------------------------------------------------ one test set --------------------------------------------------------------------
def arms_for(predict, cor, sel, bank, knn_cw, knn_md, ctx, parrot_E=48):
    arms = {"panda": cl.closed_loop(predict, ctx, K, L, h_len=H)}
    arms["v1"] = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=cw_correct(cor, sel["s_v1"], False))
    arms["v2"] = cl.closed_loop(predict, ctx, K, L, h_len=H, correct=cw_correct(cor, sel["s_v2"], True))
    arms["flat_v2"] = cl.closed_loop(flat_predict, ctx, K, L, h_len=H, correct=cw_correct(cor, sel["s_v2"], True))      # corrector on an uninformative base
    arms["parrot"] = lh.parrot_batch(ctx, K * L, parrot_E)
    arms["ar"] = c6.ar_rollout(ctx, K * L)
    arms["iaaft_ctx"] = c7.iaaft_ctx_rollout(ctx, K * L)
    arms["knn_cw"] = cl.closed_loop(cw_predict(knn_cw.predict_batch), ctx, K, L, h_len=H)
    if knn_md is not None and ctx.shape[-1] == 3: arms["knn_md"] = cl.closed_loop(knn_md.predict_batch, ctx, K, L, h_len=H)
    return arms


def run_one(r, predict, cor, sel, bank, knn_cw, knn_md, out_dir, log=print, with_validity=True):
    tag = f"{r['stratum']}_{r['name']}_L{r['level']}"; path = os.path.join(out_dir, f"c9_{tag}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = load_arrays(r)
    if test.shape[1] < 512 + K * L: log(f"{tag}: too short"); return None
    ctx, fut = cl.make_test_set(test, K, L); os_ = c7.OneStep(judge) if judge is not None and len(judge) else None
    dt = r["dt"]; lam = r["lam"]
    t0 = time.time(); arms = arms_for(predict, cor, sel, bank, knn_cw, knn_md, ctx)
    per = {a: c7.all_metrics(x, fut, ctx, os_, dt, lam) for a, x in arms.items()}
    out = dict(reg={k: v for k, v in r.items() if k not in ("path",)}, per=per, n=len(test), D=test.shape[-1], secs=time.time() - t0)
    if with_validity and judge is not None and len(judge):
        try: out["valid"] = c7.validity(tag, test, judge, dt, lam, log=lambda *_: None)
        except Exception as e: out["valid_err"] = str(e)[:100]
    tmp = path + ".tmp"; pickle.dump(out, open(tmp, "wb")); os.replace(tmp, path)
    log(f"{tag:42s} D={out['D']} n={out['n']} {out['secs']:.0f}s  " + " ".join(f"{a}:{np.median(p['kl_rg']):.2f}" for a, p in per.items()))
    return out
