"""
lhext.py -- second-round experiments: controls that decide whether the gap is real, plus leads for the method.
Re-uses lhlib/corrlib.  Same data seeds as run 1 (lhlib.build_data), so arms are directly comparable with run-1 results.

Questions (pre-registered):
  C1  Protocol artifact?  Does Panda's own native long call (one call, 3584 steps) collapse too?        -> arm panda_native
  P1  Does Panda contribute?  corrector fed (a) persistence, (b) Panda's forecast of ANOTHER trajectory,
      (c) pure noise ("cor_alone")  vs  Panda + corrector.                                              -> persist+ode, panda_shuf+ode, cor_alone
  C3  Tuning robustness: wider grids for sigma0 / parrot E / DynaBase alpha, all chosen on validation.    -> parrot_w, dynabase_w, handoffs
  C4  Seed robustness (offline, from run 1): does the corrector-vs-baseline result hold for EVERY seed?
  C5  Gate redesign (offline, from run 1): can the denoising residual separate Panda chunks from real chunks?
  C6  Lead: corrector trained on OTHER systems only (zero-shot to the target system).                    -> panda+ode_cross
  C7  Lead: sigma0 sweep (repair <-> regenerate trade-off) and timing of intervention (late1 / late8).
  R5  Equal-data fine-tuning of Panda (GPU).                                                             -> panda_ft2#0, panda_ft2+ode
"""
import os
import json
import time
import math
import numpy as np
import torch
import corrlib as cl
import lhlib as lh

log = lh.log


def _mk(cor, s0, base):
    return lambda fl, h, k: cor.correct(fl, h, mode="ode", sigma0=s0, seed=base + k)


def _persist(L):
    return lambda traj: np.repeat(traj[:, -1:, :], L, axis=1).astype(np.float32)


def load_corrector(name, D, W, cfg, ckpt_dir, seed=0):
    K, L, H = cfg["K_LONG"], cfg["L"], cfg["H"]
    ck = os.path.join(ckpt_dir, f"edm_{name}_{cfg['EDM_STEPS']}_K{K}_s{seed}.pt")
    cor = cl.EDMCorrector(L, D, H, hidden=384, depth=3, M=64, seed=seed)
    if os.path.exists(ck):
        st = torch.load(ck)
        cor.net.load_state_dict(st["net"]); cor.ema.load_state_dict(st["ema"])
        log(f"  loaded corrector {ck}")
    else:
        log(f"  corrector checkpoint {ck} not found -> training (this is the slow part; copy run-1 ckpt folder to avoid it)")
        t0 = time.time()
        cor.fit(W, steps=cfg["EDM_STEPS"], bs=256, seed=seed, verbose=False)
        torch.save(dict(net=cor.net.state_dict(), ema=cor.ema.state_dict()), ck)
        log(f"  trained in {time.time() - t0:.0f}s")
    return cor


def cross_corrector(name, D, cfg, ckpt_dir):
    """Corrector trained on windows of the OTHER systems only (pooled, no system id)."""
    K, L, H = cfg["K_LONG"], cfg["L"], cfg["H"]
    ck = os.path.join(ckpt_dir, f"edm_cross_{name}_{cfg['CROSS_STEPS']}_K{K}.pt")
    cor = cl.EDMCorrector(L, D, H, hidden=384, depth=3, M=64, seed=0)
    if os.path.exists(ck):
        st = torch.load(ck)
        cor.net.load_state_dict(st["net"]); cor.ema.load_state_dict(st["ema"])
        return cor
    others = [o for o in cfg["CROSS_POOL"] if o != name]
    if not others:
        return None
    Ws = []
    for o in others:
        d = lh.build_data(o, cfg)
        Ws.append(cl.Windows(d["tr"], L, H, 128, K))
    t0 = time.time()
    cor.fit(Ws, steps=cfg["CROSS_STEPS"], bs=256, seed=0)
    torch.save(dict(net=cor.net.state_dict(), ema=cor.ema.state_dict()), ck)
    log(f"  cross corrector for {name} (trained on {others}) in {time.time() - t0:.0f}s")
    return cor


def run_extension(name, make_predictor, cfg, results_dir, ckpt_dir, make_native=None, ft_hook=None):
    out_path = os.path.join(results_dir, f"{name}_ext.npz")
    if os.path.exists(out_path):
        log(f"{name}: extension cached -> {out_path}")
        return
    t_sys = time.time()
    L, K, H = cfg["L"], cfg["K_LONG"], cfg["H"]
    base, dt = cl.parse_system(name)
    D, lam = cl.SYSTEMS[base]["D"], cl.SYSTEMS[base]["lam"]
    log(f"=== EXT {name}: D={D} lambda1={lam:.4f}")
    d = lh.build_data(name, cfg)
    W = cl.Windows(d["tr"], L, H, 128, K)
    ref = lh.LongRef(d["rt"], d["rc"], D, L, K, cfg["TAIL_STEPS"], cfg["KL_SIGMA"], dt, lam)
    ctx_te, fut_te = cl.make_test_set(d["te"], K, L)
    ctx_va, fut_va = cl.make_test_set(d["va"], K, L)
    n_tot = K * L
    store, meta = {}, dict(system=name, dt=dt, lam=lam, cfg={k: v for k, v in cfg.items()})

    def score(arm, roll, ctx=ctx_te, fut=fut_te):
        m = ref.metrics(roll, fut, ctx)
        for k, v in m.items():
            store[f"{arm}|{k}"] = np.asarray(v, np.float32)
        log(f"  {arm:20s} KLtail {m['kl_tail'].mean():6.2f} | Heltail {m['hel_tail'].mean():.3f} | NNDtail {m['nnd_tail'].mean():6.2f} | "
            f"stdtail {m['std_tail'].mean():.2f} | copy {m['copy'].mean():.2f} | VPT {m['vpt'].mean():.2f} | MAEc12 {m['mae_c12'].mean():.3f}")
        return m

    cor0 = load_corrector(name, D, W, cfg, ckpt_dir, 0)
    pred = make_predictor(D, W)
    pb = pred.predict_batch
    loop = lambda predict, ctx, correct=None: cl.closed_loop(predict, ctx, K, L, correct=correct, h_len=H)
    persist = _persist(L)

    # ---- validation: wide grids (corrector sigma0 with the same 5% MAE constraint as run 1; baselines on KL) -----------------
    r0 = loop(pb, ctx_va)
    m0 = ref.metrics(r0, fut_va, ctx_va)
    best = None
    for s0 in cfg["WIDE_SIGMA"]:
        mv = ref.metrics(loop(pb, ctx_va, _mk(cor0, s0, 300000)), fut_va, ctx_va)
        ok = mv["mae_c12"].mean() <= 1.05 * m0["mae_c12"].mean()
        log(f"  val ode@{s0}: KLtail {mv['kl_tail'].mean():.2f} MAEc12 {mv['mae_c12'].mean():.3f} (panda {m0['mae_c12'].mean():.3f}) feasible={ok}")
        if ok and (best is None or mv["kl_tail"].mean() < best[0]):
            best = (mv["kl_tail"].mean(), s0)
    sig_w = best[1] if best else cfg["WIDE_SIGMA"][0]
    bp = min((ref.metrics(lh.parrot_batch(ctx_va, n_tot, E), fut_va, ctx_va)["kl_tail"].mean(), E) for E in cfg["PARROT_E_WIDE"])
    bd = min((ref.metrics(lh.dynabase_batch(ctx_va, n_tot, a), fut_va, ctx_va)["kl_tail"].mean(), a) for a in cfg["DYNABASE_WIDE"])
    sel = dict(sigma_w=float(sig_w), parrot_E=int(bp[1]), dynabase_alpha=float(bd[1]))
    meta["selected"] = sel
    log(f"  selected on validation (wide grids): {sel}")

    # ---- C1: Panda's native long call --------------------------------------------------------------------------------------
    if make_native is not None:
        try:
            nat = make_native()
            score("panda_native", nat.predict_batch(ctx_te))
        except Exception as e:
            log(f"  native long call failed ({type(e).__name__}: {str(e)[:160]}) -> C1 not evaluated")

    # ---- baselines with wide grids -------------------------------------------------------------------------------------------
    r_panda = loop(pb, ctx_te)
    score("parrot_w", lh.parrot_batch(ctx_te, n_tot, sel["parrot_E"]))
    score("dynabase_w", lh.dynabase_batch(ctx_te, n_tot, sel["dynabase_alpha"]))
    first = r_panda[:, :cfg["H0"] * L]
    score("panda>parrot_w", lh.handoff(ctx_te, first, n_tot, "parrot", sel["parrot_E"]))
    score("panda>dynabase_w", lh.handoff(ctx_te, first, n_tot, "dynabase", alpha=sel["dynabase_alpha"]))

    # ---- C7: sigma0 sweep (one corrector seed, test set) -------------------------------------------------------------------
    for s0 in cfg["SWEEP"]:
        score(f"sig{s0}", loop(pb, ctx_te, _mk(cor0, s0, 200000)))

    # ---- P1: is Panda contributing? ------------------------------------------------------------------------------------------
    score("persist+ode", loop(persist, ctx_te, _mk(cor0, sig_w, 200000)))
    score("panda_shuf+ode", loop(lambda tr: np.roll(pb(tr), 1, axis=0), ctx_te, _mk(cor0, sig_w, 200000)))
    score("cor_alone", loop(persist, ctx_te,
                            lambda fl, h, k: cor0.correct(fl, h, mode="ode", sigma0=cfg["SIG_ALONE"], noise_init=True, seed=800000 + k)))

    # ---- timing of intervention ----------------------------------------------------------------------------------------------
    for h0 in cfg["LATE_H0S"]:
        score(f"late{h0}", loop(pb, ctx_te, lambda fl, h, k, h0=h0: _mk(cor0, sig_w, 200000)(fl, h, k) if k >= h0 else fl))

    # ---- C6: corrector trained on other systems only --------------------------------------------------------------------------
    if cfg["CROSS"]:
        cc = cross_corrector(name, D, cfg, ckpt_dir)
        if cc is not None:
            score("panda+ode_cross", loop(pb, ctx_te, _mk(cc, sig_w, 200000)))
            score("persist+ode_cross", loop(persist, ctx_te, _mk(cc, sig_w, 200000)))

    # ---- R5: fine-tuned Panda (GPU), with and without the corrector on top ----------------------------------------------------
    if ft_hook is not None:
        n_va = max(5, cfg["N_TRAIN"] // 10)
        W_tr = cl.Windows(d["tr"][:-n_va], L, H, 512, K)
        W_va = cl.Windows(d["tr"][-n_va:], L, H, 512, K)
        for arm, p in ft_hook(name, D, W_tr, W_va, cfg):
            score(arm + "#0", loop(p.predict_batch, ctx_te))
            score(arm + "+ode", loop(p.predict_batch, ctx_te, _mk(cor0, sig_w, 200000)))

    meta["wall_s"] = time.time() - t_sys
    np.savez_compressed(out_path, **store)
    json.dump(meta, open(out_path.replace(".npz", "_meta.json"), "w"), indent=1, default=float)
    log(f"=== EXT {name} done in {meta['wall_s'] / 60:.1f} min")


# ------------------------------------------------------------------------------------------------
# Analysis
# ------------------------------------------------------------------------------------------------
def _load(results_dir, name):
    p1, p2 = os.path.join(results_dir, f"{name}.npz"), os.path.join(results_dir, f"{name}_ext.npz")
    if not (os.path.exists(p1) and os.path.exists(p2)):
        return None
    S = dict(np.load(p1))
    S.update(dict(np.load(p2)))
    M = json.load(open(p1.replace(".npz", "_meta.json")))
    M["ext"] = json.load(open(p2.replace(".npz", "_meta.json")))
    return S, M


def _a(S, arm, metric):
    return lh._arm_mean(S, arm, metric)


def _ode_w(S, M):
    s = M["ext"]["selected"]["sigma_w"]
    key = f"sig{s}"
    return key if f"{key}|kl_tail" in S else "panda+ode#0"


def analyze_ext(results_dir, systems):
    D_ = {s: _load(results_dir, s) for s in systems}
    D_ = {s: v for s, v in D_.items() if v is not None and v[1]["lam"] > 0.02}
    if not D_:
        print("no systems with both run-1 and extension results yet")
        return {}
    cols = [("kl_tail", "KLtail"), ("hel_tail", "Heltail"), ("nnd_tail", "NNDtail"), ("std_tail", "stdTail"), ("copy", "copy"), ("vpt", "VPT"), ("mae_c12", "MAEc12")]
    arms = ["real", "panda", "panda+ode", "panda_native", "sig0.3", "sig0.6", "sig1.0", "sig1.5", "sig2.0", "sig3.0", "persist+ode", "panda_shuf+ode",
            "cor_alone", "late1", "late4", "late8", "panda+ode_cross", "persist+ode_cross", "dynabase", "dynabase_w", "parrot_w", "panda>dynabase_w", "panda>parrot_w",
            "panda_ft2#0", "panda_ft2+ode", "panda_ft2mmd#0", "panda_ft2mmd+ode"]
    for s, (S, M) in D_.items():
        print(f"\n=== {s} (lambda1={M['lam']:.3f}) | selected on validation: {M['ext']['selected']}  | real-data level KLtail {S['calreal|kl_tail'].mean():.2f}")
        print(f"{'arm':20s}" + "".join(f"{c[1]:>10s}" for c in cols))
        for a in arms:
            row = [_a(S, a, m) for m, _ in cols]
            if row[0] is None:
                continue
            print(f"{a:20s}" + "".join(f"{(np.nanmean(v) if v is not None else float('nan')):10.3f}" for v in row))
    V, lines = {}, []
    names = list(D_)

    def boot(S, a, b, m):
        x, y = _a(S, a, m), _a(S, b, m)
        return None if x is None or y is None else lh.paired_boot(x, y)

    # C1
    n_c1 = 0
    for s in names:
        S = D_[s][0]
        if "panda_native|kl_tail" not in S:
            continue
        kl, kr = S["panda_native|kl_tail"].mean(), S["calreal|kl_tail"].mean()
        sd = S["panda_native|std_tail"].mean()
        bad = kl >= 1.5 * max(kr, 1e-3) or sd < 0.7
        n_c1 += bad
        lines.append(f"  C1 {s}: native long call tail KL {kl:.2f} (real {kr:.2f}, chunked-loop Panda {S['panda|kl_tail'].mean():.2f}), std ratio {sd:.2f} -> {'also collapses' if bad else 'does NOT collapse (our chunking may be the cause)'}")
    V["C1_collapse_is_not_protocol_artifact"] = n_c1 >= math.ceil(len(names) / 2) if any("panda_native|kl_tail" in D_[s][0] for s in names) else None
    # P1
    n_p1 = 0
    for s in names:
        S, M = D_[s]
        ow = _ode_w(S, M)
        res = []
        for other in ("persist+ode", "panda_shuf+ode"):
            for m in ("mae_c12", "vpt"):
                c = boot(S, ow, other, m)
                if c:
                    res.append((other, m, c))
        helps = all((c[2] < 0 if m == "mae_c12" else c[1] > 0) for _, m, c in res) if res else False
        n_p1 += helps
        lines.append(f"  P1 {s}: [{ow}] vs persist/shuffled-Panda input: " + "; ".join(f"{o} {m} {c[0]:+.3f} [{c[1]:+.3f},{c[2]:+.3f}]" for o, m, c in res) + f" -> {'Panda carries information' if helps else 'Panda info NOT shown'}")
        ca = boot(S, "cor_alone", ow, "kl_tail")
        ca2 = boot(S, "cor_alone", ow, "mae_c12")
        if ca:
            lines.append(f"     cor_alone (no Panda, pure noise start) minus Panda+ode: dKLtail {ca[0]:+.2f} [{ca[1]:+.2f},{ca[2]:+.2f}], dMAEc12 {ca2[0]:+.3f} [{ca2[1]:+.3f},{ca2[2]:+.3f}]")
    V["P1_panda_carries_information"] = n_p1 >= math.ceil(len(names) / 2)
    n_indep = 0
    for s in names:
        S, M = D_[s]
        ca = boot(S, "cor_alone", _ode_w(S, M), "kl_tail")
        n_indep += bool(ca and ca[1] <= 0)       # cor_alone not significantly worse on KL
    V["P2_fidelity_independent_of_Panda"] = n_indep >= math.ceil(len(names) / 2)
    # C3 wide-grid baselines
    for other in ("dynabase_w", "parrot_w", "panda>dynabase_w", "panda>parrot_w"):
        b = w = t = 0
        for s in names:
            S, M = D_[s]
            c = boot(S, _ode_w(S, M), other, "kl_tail")
            if c is None:
                continue
            b += c[2] < 0; w += c[1] > 0; t += (c[1] <= 0 <= c[2])
        V[f"C3_{other}"] = dict(better=int(b), tie=int(t), worse=int(w), n=len(names))
        lines.append(f"  C3 corrector(sigma0 on wide val grid) vs {other} on tail KL: better {b}, tie {t}, worse {w} of {len(names)}")
    # C4 seeds (run-1 arms; baselines at wide grids)
    for s in names:
        S, M = D_[s]
        n_seed = int(M["cfg"]["N_COR_SEEDS"])
        out = []
        for i in range(n_seed):
            k = f"panda+ode#{i}|kl_tail"
            if k not in S:
                continue
            c = lh.paired_boot(S[k], S["dynabase_w|kl_tail"])
            out.append(f"seed{i}: dKL vs dynabase_w {c[0]:+.2f} [{c[1]:+.2f},{c[2]:+.2f}]")
        lines.append(f"  C4 {s}: " + " | ".join(out))
    # C5 gate redesign
    for s in names:
        S, M = D_[s]
        sf, sr = S["gate|score_flawed"], S["gate|score_real"]
        K_ = sf.shape[0]
        per_k = [lh.auc(np.concatenate([sf[k], sr[k]]), np.concatenate([np.ones(sf.shape[1], bool), np.zeros(sr.shape[1], bool)])) for k in range(K_)]
        lines.append(f"  C5 {s}: gate score separates Panda chunks from REAL chunks, AUC by chunk (first/mid/last) {per_k[0]:.2f}/{per_k[K_ // 2]:.2f}/{per_k[-1]:.2f}; median score Panda {np.median(sf):.3f} vs real {np.median(sr):.4f}")
    V["C5_gate_detects_flawed_vs_real"] = all(np.nanmean([lh.auc(np.concatenate([D_[s][0]['gate|score_flawed'][k], D_[s][0]['gate|score_real'][k]]),
                                                               np.concatenate([np.ones(D_[s][0]['gate|score_flawed'].shape[1], bool), np.zeros(D_[s][0]['gate|score_real'].shape[1], bool)]))
                                               for k in range(D_[s][0]['gate|score_flawed'].shape[0])]) >= 0.9 for s in names)
    # C6 cross-system lead
    for s in names:
        S, M = D_[s]
        if "panda+ode_cross|kl_tail" in S:
            c1 = boot(S, "panda+ode_cross", "panda", "kl_tail")
            c2 = boot(S, "panda+ode_cross", _ode_w(S, M), "kl_tail")
            lines.append(f"  C6 {s}: corrector trained on OTHER systems: dKL vs Panda {c1[0]:+.2f} [{c1[1]:+.2f},{c1[2]:+.2f}] ; vs own-system corrector {c2[0]:+.2f} [{c2[1]:+.2f},{c2[2]:+.2f}]")
    # R5
    for s in names:
        S, M = D_[s]
        for arm in ("panda_ft2#0", "panda_ft2mmd#0"):
            if f"{arm}|kl_tail" in S:
                c = boot(S, _ode_w(S, M), arm.replace("#0", ""), "kl_tail") or lh.paired_boot(_a(S, _ode_w(S, M), "kl_tail"), S[f"{arm}|kl_tail"])
                lines.append(f"  R5 {s}: corrector vs {arm}: dKLtail {c[0]:+.2f} [{c[1]:+.2f},{c[2]:+.2f}]")
    print("\n--- second-round checks ---")
    print("\n".join(lines))
    print("\nSUMMARY:", V)
    print("\nGAP STATUS (what each answer would mean):")
    print("  collapse is a property of Panda, not our chunking:", V["C1_collapse_is_not_protocol_artifact"])
    print("  Panda's forecast carries information the corrector uses (accuracy):", V["P1_panda_carries_information"])
    print("  fidelity gain does not need Panda (cor_alone not worse):", V["P2_fidelity_independent_of_Panda"])
    if V["P2_fidelity_independent_of_Panda"]:
        print("  -> The gain looks like 'a system-specific generative prior', not a repair of Panda. Reframe: the finding is that zero-shot rollouts need an in-system prior; "
              "the method claim must then be about the prior (data efficiency, cross-system transfer), not about Panda.")
    print("  (Not covered: real data, systems outside this list, other backbones, a proper Thermalizer implementation.)")
    return D_, V


def plot_ext(D_, results_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = list(D_)
    if not names:
        return
    fig, axs = plt.subplots(2, len(names), figsize=(4.6 * len(names), 7), squeeze=False)
    for j, s in enumerate(names):
        S, M = D_[s]
        sw = [(float(a[3:]), a) for a in ["sig0.3", "sig0.6", "sig1.0", "sig1.5", "sig2.0", "sig3.0"] if _a(S, a, "kl_tail") is not None]
        if _a(S, "sig1.0", "kl_tail") is None and _a(S, "panda+ode", "kl_tail") is not None:
            sw.append((1.0, "panda+ode"))
        sw = sorted(sw)
        if sw:
            axs[0, j].plot([x for x, _ in sw], [np.nanmean(_a(S, a, "kl_tail")) for _, a in sw], "o-", label="tail KL")
            ax2 = axs[0, j].twinx()
            ax2.plot([x for x, _ in sw], [np.nanmean(_a(S, a, "mae_c12")) for _, a in sw], "s--", color="C3", label="MAE c1-2")
            axs[0, j].set_xscale("log"); axs[0, j].set_xlabel("sigma0"); axs[0, j].set_title(f"{s}: repair vs regenerate")
        vals = [(a, np.nanmean(_a(S, a, "kl_tail"))) for a in ["panda", "panda_native", "panda+ode", "persist+ode", "panda_shuf+ode", "cor_alone", "late1", "late8", "panda+ode_cross",
                                                           "dynabase_w", "panda>dynabase_w", "parrot_w", "real"] if _a(S, a, "kl_tail") is not None]
        axs[1, j].bar([v[0] for v in vals], [v[1] for v in vals]); axs[1, j].tick_params(axis="x", rotation=75); axs[1, j].set_title("tail KL")
    fig.tight_layout()
    p = os.path.join(results_dir, "long_horizon_round2.png")
    fig.savefig(p, dpi=130)
    print("figure ->", p)
