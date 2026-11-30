# ======================= CELL V3P (three no-training checks that correct the premises behind V3N and the dc gap; run order c, b, a; ~1 min, ~1-2 min, ~4-6 min per dev system) =======================
# WHY: the literature re-audit found that (i) 'high-band blindness' of the corrector (network sees only DCT coefficients < 64; the rest is Gaussian-skip only) was dismissed on evidence that cannot test it,
# (ii) V3N swept sigma0 >= 0.1 only while PDE-Refiner-style refinement acts at much lower noise, (iii) dc_abs was never checked against samples per Lyapunov time (NG-RC: ~40 needed).
# (c) dc vs sampling density      : Spearman of dc_mean (V3L results) against samples per Lyapunov time 1/(lam*dt) over the 10 dev systems, per arm.  Free.
#     reading: |rho| >= 0.6 for the surrogate arms -> dc_abs mostly reflects sampling density, not method quality; compare arms only within a similar density.
# (b) REAL-DATA SURGERY on the dc judge (why dc is high):  take the REAL last 1792 steps b, split into 14 chunks of 128, DCT per chunk and channel (the corrector's basis), and change ONE band while keeping everything else REAL and time-aligned.
#     Reference = the real FIRST 1792 steps (same rules as V3L floor / iaaft_real).  Variants: identity (control = floor), hi_zero(M) zero coefficients >= M, hi_sign(M) random signs on coefficients >= M (magnitudes kept = an incoherent high band with the right spectrum),
#     hi_shift(M) high band taken from a chunk 5 positions away (realistic structure, wrong coupling), lo_sign(M) random signs on coefficients 1..M-1, lo_shift(M), all_sign, and iaaft_real (contiguous IAAFT of b, anchor ~5.6 from V3L).
#     This is NOT a mixture of a rollout and the truth (that would fail: after a few Lyapunov times a generated low band is unrelated to the real high band, so any mixture is off-manifold for the wrong reason).
#     Pre-stated reading (dev only; metric dc_abs, medians over systems):
#       validity of the surgery: identity <= 0.5 nats (else the chunked DCT itself injects seams and nothing below can be read).
#       hi_sign(64) >= 3                              -> an INCOHERENT high band alone destroys one-step consistency: the 64-coefficient limit (v2 refills coefficients >= 64 with independent noise) is a sufficient explanation candidate for the dc gap.
#       hi_sign(64) < 1 and lo_sign(64) >= 3          -> dc is set by the low band; high-band blindness cannot explain the gap.
#       both >= 3                                     -> dc needs coherence in both bands (nonlinear coupling): no single-band fix.
#       hi_sign(M) as M falls 64 -> 32 -> 16          -> how much of the spectrum has to be coherent.
#       hi_zero dc_signed < 0 (smoother than real) is expected; hi_sign/hi_shift dc_signed > 0 (rougher).
#     Caveats: sign randomisation in a chunk DCT is not phase randomisation; chunk edges can create jumps (identity control and hi_zero calibrate this); 14 chunks per series.
# (a) V3N at LOW noise: surrogate-started corrector with sigma0 in {0.01, 0.02, 0.05} (full view).  Prints, from the trained prior, in how many of the 128 coefficients the pooled prior std s_j exceeds sigma0 (where the net can act instead of the skip path replacing the content with noise).
#     Pre-stated reading (dev only, same 'adds' rule as V3N): dc_abs lower than the surrogate by >= 0.5 nats on >= 7/10 systems AND (sig_mmd or irrev lower by >= 10% on >= 7/10) AND kl_rg <= 1.15x AND xc_err <= 1.5x -> the learned part adds something at low noise (then: retrain with a low-noise-heavy schedule, full-band net).
#       none, and (b) says the high band matters -> the network's band limit is the first thing to change;  none, and (b) says the high band does not matter -> the learned part really has nothing to add at this scale.
import glob, os, pickle, itertools, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
from scipy.stats import spearmanr
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); LL = 128
V3P_RUN = globals().get("V3P_RUN", ("c", "b"))      # set V3P_RUN = ("a",) afterwards (about an hour on 10 systems) or ("c", "b", "a") for everything
DM = cl._dct_matrix(LL).astype(np.float64)
def _kl(real, gen):
    D = real.shape[1]; a, b = c7.lh._sv(real, D), c7.lh._sv(gen, D); return float(c7.lh.kl_gmm(a, b, 0.15 * float(a.std())))
def _klc(real, gen): return float(np.mean([_kl(real[:, c:c + 1], gen[:, c:c + 1]) for c in range(real.shape[1])]))
def _xcs(x, lags=(0, 4, 16)): z = (x - x.mean(0)) / (x.std(0) + 1e-9); T = len(z); return [z[l:].T @ z[:T - l] / (T - l) for l in lags]
def _xc(real, gen):
    D = real.shape[1]
    if D < 2: return np.nan
    off = ~np.eye(D, dtype=bool); return float(np.mean([np.abs(a - b)[off].mean() for a, b in zip(_xcs(real), _xcs(gen))]))
def surgery(b, variant, M, rng):
    """b [T,D] (T multiple of 128) -> same shape; change one DCT band per 128-chunk, k=0 (the chunk mean) is never touched."""
    T, D = b.shape; n = T // LL; C = np.einsum("kl,nld->nkd", DM, b.astype(np.float64).reshape(n, LL, D)); sg = lambda shp: rng.choice([-1.0, 1.0], size=shp)
    if variant == "hi_zero": C[:, M:, :] = 0
    elif variant == "hi_sign": C[:, M:, :] *= sg(C[:, M:, :].shape)
    elif variant == "hi_shift": C[:, M:, :] = np.roll(C[:, M:, :], 5, axis=0)
    elif variant == "lo_sign": C[:, 1:M, :] *= sg(C[:, 1:M, :].shape)
    elif variant == "lo_shift": C[:, 1:M, :] = np.roll(C[:, 1:M, :], 5, axis=0)
    elif variant == "all_sign": C[:, 1:, :] *= sg(C[:, 1:, :].shape)
    elif variant != "identity": raise ValueError(variant)
    return np.einsum("kl,nkd->nld", DM, C).reshape(T, D).astype(np.float32)
def dc_pair(os_, g, a):
    r = float(np.log(os_.err(g) / (os_.err(a) + 1e-12) + 1e-12)); return abs(r), r
SURG = [("identity", 0), ("hi_zero", 64), ("hi_sign", 64), ("hi_sign", 32), ("hi_sign", 16), ("hi_shift", 64), ("lo_sign", 16), ("lo_sign", 64), ("lo_shift", 64), ("all_sign", 0)]
def surgery_system(r):
    path = os.path.join(DEV_OUT, f"surg_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); res = {}
    for i in range(len(fut)):
        a_, b_ = fut[i, :1792], fut[i, -1792:]; rng = np.random.default_rng(1000 + i)
        arms = {f"{v}{M}" if M else v: surgery(b_, v, M, rng) for v, M in SURG}; arms["iaaft_real"] = c7.iaaft(b_, seed=i)
        for nm, g in arms.items():
            d, s = dc_pair(os_, g, a_); res.setdefault(nm, []).append((d, s, _kl(a_, g)))
    row = dict(system=r["name"]); [row.update({f"{nm}:dc": float(np.median([x[0] for x in v])), f"{nm}:dcs": float(np.median([x[1] for x in v])), f"{nm}:kl": float(np.median([x[2] for x in v]))}) for nm, v in res.items()]
    pickle.dump(row, open(path, "wb")); print("surgery", row["system"], {k[:-3]: round(v, 2) for k, v in row.items() if k.endswith(":dc") and k[:-3] in ("identity", "hi_sign64", "lo_sign64", "iaaft_real")}, flush=True); return row
def ppl_of(r): return float(1.0 / (r["lam"] * r["dt"])) if (r.get("lam") and r.get("dt") and r["lam"] > 0) else np.nan
if "c" in V3P_RUN:
    rows = []
    for r in dev:
        p = os.path.join(DEV_OUT, f"dcres_{r['stratum']}_{r['name']}.pkl")
        if os.path.exists(p): d = pickle.load(open(p, "rb")); d["ppl"] = ppl_of(r); rows.append(d)
    dC = pd.DataFrame(rows); print("\n(c) samples per Lyapunov time per dev system:", {s[:10]: (round(p) if np.isfinite(p) else None) for s, p in zip(dC["system"], dC["ppl"])})
    ok = dC["ppl"].notna()
    for a in ("floor", "iaaft_real", "ar_real", "iaaft_ctx", "acal", "proj20", "v2", "panda", "parrot"):
        if f"{a}:dc_mean" in dC and ok.sum() >= 5: rho, pv = spearmanr(dC.loc[ok, "ppl"], dC.loc[ok, f"{a}:dc_mean"]); print(f"   Spearman(ppl, dc_mean) {a:10s} rho {rho:+.2f} (p {pv:.2f}, n={int(ok.sum())})")
if "b" in V3P_RUN:
    dB = pd.DataFrame([surgery_system(r) for r in dev]); names = [f"{v}{M}" if M else v for v, M in SURG] + ["iaaft_real"]
    print("\n(b) real-data surgery, medians over systems (dc = |log one-step error ratio| vs real first half; dcs signed, + = rougher than real; kl = joint state KL):")
    print(pd.DataFrame({m: {n: dB[f"{n}:{m}"].median() for n in names} for m in ("dc", "dcs", "kl")}).round(3).to_string())
    print("validity: identity dc median %.2f (needs <= 0.5)" % dB["identity:dc"].median())
    print("per system dc  hi_sign64 / lo_sign64 / iaaft_real:", {s[:10]: (round(a, 2), round(b, 2), round(c, 2)) for s, a, b, c in zip(dB["system"], dB["hi_sign64:dc"], dB["lo_sign64:dc"], dB["iaaft_real:dc"])})
if "a" in V3P_RUN:
    S0 = (0.01, 0.02, 0.05); s_ = cor.ema.s.detach().cpu().numpy().reshape(-1, LL)[0]
    print("\n(a) pooled prior std s_j: median by band 0-3 / 4-15 / 16-63 / 64-127:", [float(np.median(s_[a:b])) for a, b in ((0, 4), (4, 16), (16, 64), (64, 128))], "| fraction of the 128 coefficients with s_j > sigma0:", {s0: round(float((s_ > s0).mean()), 2) for s0 in (0.01, 0.02, 0.05, 0.1, 0.25)})
    def _sp(sur, n_ctx):
        def f(traj): k = (traj.shape[1] - n_ctx) // LL; return sur[:, k * LL:(k + 1) * LL].astype(np.float32)
        return f
    def low_view(r):
        path = os.path.join(DEV_OUT, f"surlow_{r['stratum']}_{r['name']}.pkl")
        if os.path.exists(path): return pickle.load(open(path, "rb"))
        test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); T = c9.K * c9.L; TL = c7.TAIL; os_ = c7.OneStep(judge); sur = c7.iaaft_ctx_rollout(ctx, T); arms = {"iaaft": sur}
        for s0 in S0: arms[f"s{s0}"] = cl.closed_loop(_sp(sur, ctx.shape[1]), ctx, c9.K, c9.L, h_len=c9.H, correct=c9.cw_correct(cor, s0, True))
        row = dict(system=r["name"], D=int(ctx.shape[-1]))
        for nm, x in arms.items():
            m = c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"])
            for k in ("kl_rg", "dc_abs", "irrev", "sig_mmd", "copy"): row[f"{nm}:{k}"] = float(np.median(m[k]))
            xs = [_xc(fut[i, -TL:], x[i, -TL:]) for i in range(len(fut))]; row[f"{nm}:xc_err"] = float(np.nanmedian(xs))
        pickle.dump(row, open(path, "wb")); print("low", row["system"], {a: round(row[f"{a}:kl_rg"], 2) for a in arms}, flush=True); return row
    dA = pd.DataFrame([low_view(r) for r in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy"))]); AN = ["iaaft"] + [f"s{s}" for s in S0]
    print("\n(a) medians over systems (full view; lower better):"); print(pd.DataFrame({m: {a: dA[f"{a}:{m}"].median() for a in AN} for m in ("kl_rg", "dc_abs", "irrev", "sig_mmd", "xc_err", "copy")}).round(3).to_string())
    for a in AN[1:]:
        n_dc = int(((dA["iaaft:dc_abs"] - dA[f"{a}:dc_abs"]) >= 0.5).sum()); n_sg = int((dA[f"{a}:sig_mmd"] <= 0.9 * dA["iaaft:sig_mmd"]).sum()); n_ir = int((dA[f"{a}:irrev"] <= 0.9 * dA["iaaft:irrev"]).sum())
        print(f"  {a:6s} kl ratio {dA[f'{a}:kl_rg'].median() / dA['iaaft:kl_rg'].median():.2f} | xc ratio {dA[f'{a}:xc_err'].median() / dA['iaaft:xc_err'].median():.2f} | dc lower by >=0.5 on {n_dc}/{len(dA)} | sig_mmd on {n_sg}/{len(dA)} | irrev on {n_ir}/{len(dA)}")
