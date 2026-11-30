# CELL 15 (= cell 14 v2) [REAL-DATA BASELINE HARNESS: ETT (+ Weather if you supply weather.csv)] -- paste AFTER cell 6 (cell 6 loads `cor`; if `cor` is absent the corrector arms are skipped).
# No training. Runs raw Panda closed-loop (6 chunks of 128 -> 768 steps, first 720 used), free baselines, and (optionally) the EXISTING chaotic-trained corrector at its two tested settings.
# QUESTION: on non-chaotic real data, (1) is Panda a strong pointwise base at all, (2) do the free arms / the existing corrector do no harm to it, (3) how do distributional metrics at 720 steps compare?
# Setup (fixed now): context 512, horizons 96/192/336/720; per-window per-channel z-score by the CONTEXT mean/sd (same as the chaotic pipeline); standard ETT 12/4/4-month split (x4 for ETTm) and 70/10/20 for Weather, test segment only;
#   NWIN windows evenly spaced over the test segment (they OVERLAP, so bootstrap CIs over windows are optimistic: treat them as indicative). 'mse_std' = error rescaled to train-standardised units (literature-comparable), 'mse_n' = context-normalised units.
# Pre-stated rules (cells = dataset x horizon, MSE in train-standardised units, mean over windows):
#  R1 Panda is a meaningful base if Panda <= min(hold, snaive_d, snaive_w, ridge_ar, parrot) in >= 50% of cells.  If < 50%: pointwise correction of Panda cannot be judged here; a stronger base is needed first (say so, do not hide it).
#  R2 do-no-harm for any arm that edits Panda's output (cor_tw01, cor_ode05, panda_qmap): ratio of its MSE to Panda's <= 1.05 in >= 70% of cells; if worse than 1.05 in > 30% of cells it FAILS P2.  Gain = ratio < 0.95 in >= 70% of cells.
#     Always also read the per-horizon medians printed under each arm: the pooled 70% rule can hide a systematic failure at h=720.
#  R3 hybrid h4_iaaft = Panda for h <= 512 by construction; its h=720 ratio vs Panda is reported (expected > 1: sampled tail loses pointwise accuracy).
#  R4 distribution at 720 (W1 marginal, ACF error lags 1-48, spectral Hellinger with sigma=2 bins [own implementation, NOT identical to D_H]): count dataset-wins of Panda vs iaaft / parrot / snaive_d.  No prior expectation is fixed beyond: Panda is not expected to dominate (it was trained on chaotic systems).
# v2 changes (from the first run): (a) distribution metrics now computed in TRAIN-STANDARDISED units (the first run's W1 for ETTm2 was ~513 for every arm = a near-constant-context window blowing up x_n; W1/ACF/DH there are invalid),
#   (b) rollouts are saved (results_confirm11/real_roll_<ds>.npz) so nothing needs recomputing, (c) three fixed-weight blends are added, (d) paired block-bootstrap CIs (blocks of 4 consecutive windows) are printed.
#  R5 (pre-stated, weights fixed, NOT tuned): blend_pr = (Panda+ridge_ar)/2, blend_ps = (Panda+snaive_d)/2, blend_prs = (Panda+ridge_ar+snaive_d)/3.  A blend 'adds value beyond selection' only if its MSE is < 0.97 x the best of its members in >= 70% of cells.
#      Otherwise it is no better than picking the best member per dataset (which we cannot do without labels).  Reported against Panda too.
import urllib.request, math
from scipy.ndimage import gaussian_filter1d
DATA_DIR = "realdata"; os.makedirs(DATA_DIR, exist_ok=True)
NWIN = 24; HZS = (96, 192, 336, 720); HMAX = 720; KCH = 6; NSEED_IAAFT = 3; RUN_COR_ARMS = ("cor" in globals())
ETT_URL = "https://raw.githubusercontent.com/zhouhaoyi/ETDataset/main/ETT-small/{}.csv"
DS = {"ETTh1": ("h", 24, 168), "ETTh2": ("h", 24, 168), "ETTm1": ("m", 96, None), "ETTm2": ("m", 96, None), "weather": ("w", 144, None)}
def load_ds(name):
    p = os.path.join(DATA_DIR, name + ".csv")
    if not os.path.exists(p):
        if name.startswith("ETT"):
            try: urllib.request.urlretrieve(ETT_URL.format(name), p)
            except Exception as e: print(f"  cannot download {name}: {e}"); return None
        else: print(f"  {name}.csv not found in {DATA_DIR}/ (supply it to include Weather; skipping)"); return None
    df = pd.read_csv(p); X = df.iloc[:, 1:].to_numpy(np.float32); return X
def splits(name, n):
    kind = DS[name][0]
    if kind in ("h", "m"):
        u = 4 if kind == "m" else 1; tr = 12 * 30 * 24 * u; va = 4 * 30 * 24 * u; te = 4 * 30 * 24 * u; return (0, tr), (tr, tr + va), (tr + va, tr + va + te)
    ntr = int(n * 0.7); nte = int(n * 0.2); return (0, ntr), (ntr, n - nte), (n - nte, n)
# ---------------- Panda (reuse notebook's if present) ----------------
if "panda_predict" not in globals():
    if "USE_STUB" in globals() and USE_STUB: panda_predict = lambda c: (0.6 * (c[:, -128:, :] - c.mean(1, keepdims=True)) + c.mean(1, keepdims=True)).astype(np.float32)
    else:
        import corrpanda as cp; sys.path.insert(0, "./panda"); from panda.patchtst.pipeline import PatchTSTPipeline
        _dev = "cuda" if torch.cuda.is_available() else "cpu"
        _pl = PatchTSTPipeline.from_pretrained(mode="predict", pretrain_path="GilpinLab/panda", device_map=_dev)
        _conv, _ok, _, _ = cp.probe_panda(_pl, c9.L, 512); assert _ok, "Panda probe failed"
        _pp = cp.PandaPredictor(_pl, c9.L, 512, convention=_conv); panda_predict = _pp.predict_batch
def _cw(model, mode, s0):
    def f(fl, hist, k):
        B, Lc, D = fl.shape; a = np.ascontiguousarray(fl.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1))
        o = model.correct(a, h, mode=mode, sigma0=s0, seed=7 + k, noise_init=(mode == "ode")) if mode != "tweedie" else model.correct(a, h, mode="tweedie", sigma0=s0, seed=7 + k)
        return o.reshape(B, D, Lc).transpose(0, 2, 1).astype(np.float32)
    return f
# ---------------- free baselines ----------------
def snaive(ctx, p, n):  return np.stack([np.tile(c[-p:], (math.ceil(n / p), 1))[:n] for c in ctx]).astype(np.float32)
def hold(ctx, n):       return np.repeat(ctx[:, -1:, :], n, 1).astype(np.float32)
def ridge_ar(ctx, n, p=64, lam=1e-2):
    out = np.zeros((len(ctx), n, ctx.shape[2]), np.float32)
    for i in range(len(ctx)):
        for d in range(ctx.shape[2]):
            y = ctx[i, :, d].astype(np.float64); X = np.stack([y[p - j - 1:len(y) - j - 1] for j in range(p)] + [np.ones(len(y) - p)], 1); t = y[p:]
            w = np.linalg.solve(X.T @ X + lam * len(t) * np.eye(p + 1), X.T @ t); buf = list(y[-p:])
            for s in range(n):
                v = float(np.dot(w[:p], buf[::-1][:p]) + w[p]); v = float(np.clip(v, y.min() - 3 * y.std(), y.max() + 3 * y.std())); out[i, s, d] = v; buf.append(v)
    return out
def qmap_tail(roll, ctx, start=256):
    out = roll.copy(); ref = np.sort(ctx, 1)
    for i in range(len(roll)):
        for d in range(roll.shape[2]):
            f = roll[i, start:, d]; r = (np.argsort(np.argsort(f)) + 0.5) / len(f); out[i, start:, d] = np.quantile(ref[i, :, d], r)
    return out.astype(np.float32)
# ---------------- metrics ----------------
def _spec(x): p = np.abs(np.fft.rfft(x - x.mean()))[1:] ** 2; p = gaussian_filter1d(p, 2.0); return p / (p.sum() + 1e-12)
def _acf(x, K=48): x = x - x.mean(); v = (x * x).sum() + 1e-12; return np.array([(x[:-k] * x[k:]).sum() / v for k in range(1, K + 1)])
def metrics(roll, fut, sr):
    n = len(roll); o = {}; e = roll - fut
    for h in HZS:
        o[f"mse_n{h}"] = (e[:, :h] ** 2).mean((1, 2)); o[f"mae_n{h}"] = np.abs(e[:, :h]).mean((1, 2))
        es = e[:, :h] * sr; o[f"mse_std{h}"] = (es ** 2).mean((1, 2)); o[f"mae_std{h}"] = np.abs(es).mean((1, 2))
    w1 = np.zeros(n); ac = np.zeros(n); dh = np.zeros(n)
    for i in range(n):
        a = np.zeros(roll.shape[2]); b = a.copy(); c = a.copy()
        for d in range(roll.shape[2]):
            r, f = roll[i, :HMAX, d] * sr[i, 0, d], fut[i, :HMAX, d] * sr[i, 0, d]; a[d] = np.abs(np.sort(r) - np.sort(f)).mean(); b[d] = np.abs(_acf(r) - _acf(f)).mean()
            pr, pf = _spec(r), _spec(f); c[d] = math.sqrt(0.5 * np.sum((np.sqrt(pr) - np.sqrt(pf)) ** 2))
        w1[i], ac[i], dh[i] = a.mean(), b.mean(), c.mean()
    o["w1_720"], o["acf_720"], o["dh_720"] = w1, ac, dh
    return o
# ---------------- run ----------------
RES = {}; t_all = time.time()
for name in DS:
    X = load_ds(name)
    if X is None: continue
    (a0, a1), (b0, b1), (c0, c1) = splits(name, len(X)); mu_tr = X[a0:a1].mean(0); sd_tr = X[a0:a1].std(0) + 1e-6
    seg = X[c0 - 512:c1]; starts = np.linspace(0, len(seg) - 512 - HMAX, NWIN).astype(int)
    ctx = np.stack([seg[s:s + 512] for s in starts]); fut = np.stack([seg[s + 512:s + 512 + HMAX] for s in starts])
    mu = ctx.mean(1, keepdims=True); sg = ctx.std(1, keepdims=True) + 1e-6; ctx_n = ((ctx - mu) / sg).astype(np.float32); fut_n = ((fut - mu) / sg).astype(np.float32); sr = (sg / sd_tr).astype(np.float32)
    kind, pd_, pw_ = DS[name]; t0 = time.time(); R = {}
    R["panda"] = cl.closed_loop(panda_predict, ctx_n, KCH, c9.L, h_len=32)[:, :HMAX]
    t_panda = time.time() - t0
    if RUN_COR_ARMS:
        R["cor_tw01"] = cl.closed_loop(panda_predict, ctx_n, KCH, c9.L, h_len=32, correct=_cw(cor, "tweedie", 0.1))[:, :HMAX]
        R["cor_ode05"] = cl.closed_loop(panda_predict, ctx_n, KCH, c9.L, h_len=32, correct=_cw(cor, "ode", 0.5))[:, :HMAX]
    R["panda_qmap"] = qmap_tail(R["panda"], ctx_n)
    R["hold"] = hold(ctx_n, HMAX); R["snaive_d"] = snaive(ctx_n, pd_, HMAX)
    if pw_ and pw_ <= 512: R["snaive_w"] = snaive(ctx_n, pw_, HMAX)
    R["ridge_ar"] = ridge_ar(ctx_n, HMAX); R["parrot"] = lh.parrot_batch(ctx_n, HMAX, E=5)
    R["blend_pr"] = 0.5 * (R["panda"] + R["ridge_ar"]); R["blend_ps"] = 0.5 * (R["panda"] + R["snaive_d"]); R["blend_prs"] = (R["panda"] + R["ridge_ar"] + R["snaive_d"]) / 3
    ia = [c7.iaaft_ctx_rollout(ctx_n, HMAX, seed=1000 * s) for s in range(NSEED_IAAFT)]
    tails = [c7.iaaft_ctx_rollout(ctx_n, HMAX - 4 * c9.L, seed=2000 * s) for s in range(NSEED_IAAFT)]
    M = {a: metrics(np.clip(np.nan_to_num(v, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3), fut_n, sr) for a, v in R.items()}
    MI = [metrics(np.clip(v, -1e3, 1e3), fut_n, sr) for v in ia]; M["iaaft"] = {k: np.mean([m[k] for m in MI], 0) for k in MI[0]}
    MH = [metrics(np.concatenate([R["panda"][:, :4 * c9.L], t], 1), fut_n, sr) for t in tails]; M["h4_iaaft"] = {k: np.mean([m[k] for m in MH], 0) for k in MH[0]}
    np.savez_compressed(os.path.join(OUT, f'real_roll_{name}.npz'), fut=fut_n, sr=sr, ctx=ctx_n, iaaft0=ia[0], tail0=tails[0], **R); WIN_IDX = starts
    RES[name] = M; print(f"{name:8s} n_win {NWIN} D={X.shape[1]} | Panda {t_panda:.0f}s total ({t_panda / (NWIN * KCH):.2f}s/call) | all arms {time.time() - t0:.0f}s", flush=True)
assert RES, "no dataset available"
arms_all = ["panda", "hold", "snaive_d", "snaive_w", "ridge_ar", "parrot", "iaaft", "h4_iaaft", "panda_qmap", "cor_tw01", "cor_ode05", "blend_pr", "blend_ps", "blend_prs"]
def tab(name, key):
    rows = {a: [float(np.mean(RES[name][a][f"{key}{h}"])) for h in HZS] for a in arms_all if a in RES[name]}; return pd.DataFrame(rows, index=[f"h{h}" for h in HZS]).T
for name in RES:
    print(f"\n===== {name}: MSE (train-standardised units), mean over {NWIN} windows =====\n{tab(name, 'mse_std').round(3).to_string()}")
    print(f"----- {name}: MAE (train-standardised units) -----\n{tab(name, 'mae_std').round(3).to_string()}")
    print(f"----- {name}: distribution at 720 (lower = closer to truth; own implementations) -----")
    print(pd.DataFrame({a: [float(np.mean(RES[name][a][k])) for k in ("w1_720", "acf_720", "dh_720")] for a in arms_all if a in RES[name]}, index=["W1", "ACFerr", "DH_s2"]).T.round(3).to_string())
# ---- rules ----
free = ["hold", "snaive_d", "snaive_w", "ridge_ar", "parrot"]; cells = [(n, h) for n in RES for h in HZS]
def m(n, a, h, key="mse_std"): return float(np.mean(RES[n][a][f"{key}{h}"])) if a in RES[n] else np.nan
r1 = [m(n, "panda", h) <= np.nanmin([m(n, a, h) for a in free]) for n, h in cells]
print(f"\nR1: Panda <= best free baseline in {sum(r1)}/{len(r1)} cells ({np.mean(r1):.0%}) =>", "Panda is a meaningful base" if np.mean(r1) >= 0.5 else "Panda is NOT the strongest pointwise forecaster on this data: a stronger base is needed to judge correction")
print("   per-cell winner among Panda+free:", {f"{n}_h{h}": min(["panda"] + [a for a in free if a in RES[n]], key=lambda a: m(n, a, h)) for n, h in cells})
for a in ("panda_qmap", "cor_tw01", "cor_ode05", "h4_iaaft", "blend_pr", "blend_ps", "blend_prs"):
    if not all(a in RES[n] for n in RES): continue
    rat = np.array([m(n, a, h) / m(n, "panda", h) for n, h in cells]); ok = float(np.mean(rat <= 1.05)); gain = float(np.mean(rat < 0.95))
    print(f"R2/R3 {a:11s}: median MSE ratio vs Panda {np.median(rat):.3f} | cells <=1.05: {ok:.0%} | cells <0.95: {gain:.0%} =>", "does no harm" if ok >= 0.7 else "FAILS do-no-harm", "| GAIN" if gain >= 0.7 else "")
    print("   ratios by cell:", {f"{n}_h{h}": round(m(n, a, h) / m(n, "panda", h), 2) for n, h in cells})
    print("   median ratio by horizon (a pooled pass that hides a failure at h=720 is NOT a pass for long-horizon use):", {h: round(float(np.median([m(n, a, h) / m(n, "panda", h) for n in RES])), 3) for h in HZS})
for key, lab in (("w1_720", "W1"), ("acf_720", "ACF"), ("dh_720", "DH")):
    w = {b: int(sum(np.mean(RES[n]["panda"][key]) < np.mean(RES[n][b][key]) for n in RES)) for b in ("iaaft", "parrot", "snaive_d")}
    print(f"R4 {lab}: datasets where Panda is closer than ->", w, "of", len(RES))
for b_, mem in (("blend_pr", ("panda", "ridge_ar")), ("blend_ps", ("panda", "snaive_d")), ("blend_prs", ("panda", "ridge_ar", "snaive_d"))):
    if all(b_ in RES[n] for n in RES):
        rr = np.array([m(n, b_, h) / min(m(n, x, h) for x in mem) for n, h in cells]); print(f"R5 {b_}: MSE / best member: median {np.median(rr):.3f} | cells < 0.97: {np.mean(rr < 0.97):.0%} =>", "ADDS VALUE beyond selection" if np.mean(rr < 0.97) >= 0.7 else "no better than picking the best member")
def _bb(d, B=1000, bl=4, seed=0):
    rng = np.random.default_rng(seed); n = len(d); nb = math.ceil(n / bl); idx = [np.concatenate([np.arange(s_, min(s_ + bl, n)) for s_ in rng.integers(0, n, nb)])[:n] for _ in range(B)]
    mm = np.array([d[i].mean() for i in idx]); return float(d.mean()), float(np.percentile(mm, 2.5)), float(np.percentile(mm, 97.5))
print("\npaired block-bootstrap of (arm MSE - Panda MSE), mean over windows, train-standardised units; * = CI excludes 0 (windows overlap: indicative only)")
rows_bb = []
for n in RES:
    for h in (96, 720):
        for a in ("ridge_ar", "snaive_d", "cor_ode05", "cor_tw01", "h4_iaaft", "panda_qmap", "blend_pr", "blend_ps", "blend_prs"):
            if a not in RES[n]: continue
            mu_, lo_, hi_ = _bb(RES[n][a][f"mse_std{h}"] - RES[n]["panda"][f"mse_std{h}"]); rows_bb.append(dict(ds=n, h=h, arm=a, diff=round(mu_, 3), lo=round(lo_, 3), hi=round(hi_, 3), sig="*" if (lo_ > 0 or hi_ < 0) else ""))
print(pd.DataFrame(rows_bb).to_string(index=False))
rows = [dict(dataset=n, arm=a, **{k: float(np.mean(v)) for k, v in RES[n][a].items()}) for n in RES for a in RES[n]]
pd.DataFrame(rows).to_csv(os.path.join(OUT, "real_harness_summary.csv"), index=False); print("\nsaved", os.path.join(OUT, "real_harness_summary.csv"), "| total", f"{time.time() - t_all:.0f}s")
