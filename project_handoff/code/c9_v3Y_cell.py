# ======================= CELL V3Y (closed loop on dev10: does a corrector FINE-TUNED ON THE SERIES' OWN CONTEXT, or the ctxbase model on a ridge base, beat the pooled corrector / IAAFT?  resumable; about 1.5-2 h) =======================
# Why (V3X TT): fine-tuning the pooled network for 300 steps on the series' own 512-sample context raised sigma-12 history use (R2 band 4-15) from 0.026 to 0.104 (8/10 systems; ridge 0.254), the only lever that moved it.  R2 is a proxy.  Here: closed-loop generation, distributional + skill metrics.
# Needs notebook globals: cor (12000-step pretrained), dev, DEV_OUT, and the V3X checkpoints (ck9/x_ctxbase_4000.pt, written by V3X S1).  Panda is not used (flat base).  dev10 clean systems, first NSER series (default 3) per system, one seed.
# Arms (28 chunks, tail metrics on the last 2048 steps; series are processed one by one; the D channels of a series form one batch and are scored jointly):
#   iaaft            context-only surrogate (reference);   v2_cl  stored rollout of the original v2 pipeline (reference, if the file exists)
#   pooled           `cor` as is: flat base + noise start sigma0 = 12 (generation from the pooled prior, history only)
#   ftA / ftB        the same, after fine-tuning the network on this series' OWN context windows (all channels pooled, channel-independent): ftA = 300 steps lr 3e-4 (TT setting), ftB = 1000 steps lr 3e-4
#   ftA_other        CONTROL: ftA fine-tuned on a DIFFERENT trajectory of the same system (context of series (i+1) mod n) and applied to series i -> separates 'series-specific information' from 'any extra steps on this system'
#   b2r0.3/1/3       ctxbase model (denoises chunk minus in-context ridge forecast; teacher-forced training) on the ridge base at sigma0 0.3 / 1 / 3
# Metrics (medians over the series of a system, then over systems): kl_rg, dc_abs, copy, stdr (tail std ratio), nrmse128 (RMSE of the first 128 steps / RMS of the real future; 1 = context-mean predictor; Panda about 0.51).
# Pre-stated readings (dev10; counts are systems out of 10):
#   Y1  ft IMPROVES GENERATION vs pooled: ftA or ftB has median kl <= 0.8 x pooled AND lower kl on >= 7/10 systems AND stdr in [0.7, 1.4].
#   Y2  BEATS-IAAFT: any arm has median kl <= 1.15 x iaaft AND dc <= iaaft - 1 on >= 5/10 systems AND median stdr in [0.7, 1.4] (V3U/V3V arms: 0/10).
#   Y3  SERIES-SPECIFIC: ftA kl <= 0.9 x ftA_other on >= 7/10 systems -> the gain comes from this series' own information;  |median kl ratio ftA / ftA_other - 1| < 0.05 -> generic extra training on the system (no in-context information).
#   Y4  SKILL shows in the rollout: ft nrmse128 <= pooled nrmse128 - 0.1 on >= 7/10 systems (history information reaches the generated chunk).
#   Y5  setting trend: ftB vs ftA on kl and nrmse128 (more steps helps / saturates / overfits).
# Not tested: other seeds, D>1 cross-channel structure (channel-independent), the test split, fine-tune + ridge base combined, fine-tuning hyperparameters beyond A/B, Panda base.  Dev configs used here: 8 arms.
import os, zlib, copy, pickle, time, numpy as np, pandas as pd, torch, corrlib as cl, confirm9 as c9, confirm7 as c7
LL = c9.L; HH = c9.H; CTXS = cl.CTX_STAT; DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); CKD = globals().get("CK", "ck9"); NSER = int(globals().get("V3Y_NSER", 3)); XSTEPS = int(globals().get("V3X_STEPS", 4000))
SETTINGS = globals().get("V3Y_SETTINGS", [("ftA", 300, 3e-4), ("ftB", 1000, 3e-4)]); TL = c7.TAIL
def load_ctxbase():
    p = os.path.join(CKD, f"x_ctxbase_{XSTEPS}.pt")
    if not os.path.exists(p): raise RuntimeError(f"{p} not found: run V3X (S1) first so that the ctxbase checkpoint exists")
    m = cl.EDMCorrector(LL, 1, HH, hidden=384, depth=3, M=64, seed=0); st = torch.load(p); m.net.load_state_dict(st["net"]); m.ema.load_state_dict(st["ema"]); return m
CTXB = load_ctxbase()
def ridge_np(X, Y, lam):
    mu, sd = X.mean(0), X.std(0) + 1e-8; Z = (X - mu) / sd; ym = Y.mean(0); Wt = np.linalg.solve(Z.T @ Z + lam * len(Z) * np.eye(Z.shape[1]), Z.T @ (Y - ym)); return lambda Xn: ((Xn - mu) / sd) @ Wt + ym
def fit_series(z):
    st = list(range(HH, CTXS - LL + 1, 2)); hist = np.stack([z[s - HH:s] for s in st]); hl = hist[:, -1]; X = np.concatenate([hist - hl[:, None], hl[:, None]], 1); Y = np.stack([z[s:s + LL] for s in st]) - hl[:, None]; cut = int(0.75 * len(st)); best = None
    for lam in (1e-3, 1e-2, 1e-1):
        f = ridge_np(X[:cut], Y[:cut], lam); e = float(((f(X[cut:]) - Y[cut:]) ** 2).mean()); best = (e, lam) if best is None or e < best[0] else best
    return ridge_np(X, Y, best[1])
def ridge_predictor(ctx):
    n, _, D = ctx.shape; fits = [[fit_series(ctx[i, :, c].astype(np.float64)) for c in range(D)] for i in range(n)]; lo, hi = ctx.min(1), ctx.max(1); rng_ = hi - lo
    def f(traj):
        out = np.zeros((traj.shape[0], LL, D), np.float32)
        for i in range(traj.shape[0]):
            for c in range(D):
                h = traj[i, -HH:, c].astype(np.float64); hl = h[-1]; p = hl + fits[i][c](np.concatenate([h - hl, [hl]])[None])[0]; out[i, :, c] = np.clip(p, lo[i, c] - 3 * rng_[i, c], hi[i, c] + 3 * rng_[i, c])
        return out
    return f
def cw_correct_b2(model, s0):
    def f(fl, hist, k):
        B, Lc, D = fl.shape; base = np.ascontiguousarray(fl.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1)); hl = h[:, -1:, :]
        o = model.correct(np.repeat(hl, Lc, 1), h, mode="ode", sigma0=s0, seed=7 + k, noise_init=True) - hl + base; return o.reshape(B, D, Lc).transpose(0, 2, 1)
    return f
def finetune(ctx_i, steps, lr, seed=0):
    """ctx_i [512, D] normalised context; returns a copy of `cor` whose EMA network is fine-tuned on windows of this context (all channels pooled)."""
    m = copy.deepcopy(cor); net = m.ema; tr = np.arange(32, CTXS - LL + 1); D = ctx_i.shape[1]
    Hh = np.concatenate([np.stack([ctx_i[t - 32:t, c] for t in tr]) for c in range(D)]); Yc = np.concatenate([np.stack([ctx_i[t:t + LL, c] for t in tr]) for c in range(D)])
    with torch.enable_grad():
        opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=0.0); g = torch.Generator().manual_seed(seed)
        for _ in range(steps):
            j = torch.randint(0, len(Hh), (64,), generator=g).numpy(); h = torch.from_numpy(Hh[j]).float()[:, :, None]; hl = h[:, -1, :]; x0 = torch.from_numpy(Yc[j]).float()[:, :, None] - hl[:, None, :]
            sg = torch.exp(-1.0 + 1.4 * torch.randn(64, generator=g)); c0 = net.to_coef(x0); cn = c0 + sg[:, None, None] * torch.randn(c0.shape, generator=g); mask = (torch.rand(64, generator=g) > 0.25).float()
            den, c_out = net.denoise_coef(cn, sg, h - hl[:, None, :], hl, mask, None); loss = (((den - c0) / c_out) ** 2).mean(); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
    return m
def metrics(x, fut, ctx, os_, r):
    m = c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"]); row = {k: float(np.median(m[k])) for k in ("kl_rg", "dc_abs", "copy")}
    row["stdr"] = float(np.median([np.mean(x[i, -TL:].std(0) / (fut[i, -TL:].std(0) + 1e-9)) for i in range(len(fut))])); row["nrmse128"] = float(np.median([np.sqrt(np.mean((x[i, :128] - fut[i, :128]) ** 2) / (np.mean(fut[i, :128] ** 2) + 1e-12)) for i in range(len(fut))])); return row
def run_series(r, ctx, i):
    path = os.path.join(DEV_OUT, f"y_roll_{r['name']}_{i}_{'_'.join(f'{a}{s}' for a, s, _ in SETTINGS)}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    n = len(ctx); c_i = ctx[i:i + 1]; arms = {}; t0 = time.time()
    arms["pooled"] = cl.closed_loop(c9.flat_predict, c_i, c9.K, c9.L, h_len=HH, correct=c9.cw_correct(cor, 12.0, True))
    for nm, steps, lr in SETTINGS:
        arms[nm] = cl.closed_loop(c9.flat_predict, c_i, c9.K, c9.L, h_len=HH, correct=c9.cw_correct(finetune(ctx[i], steps, lr), 12.0, True))
        if nm == SETTINGS[0][0]: arms[nm + "_other"] = cl.closed_loop(c9.flat_predict, c_i, c9.K, c9.L, h_len=HH, correct=c9.cw_correct(finetune(ctx[(i + 1) % n], steps, lr), 12.0, True))
    pr = ridge_predictor(c_i)
    for s0 in (0.3, 1.0, 3.0): arms[f"b2r{s0:g}"] = cl.closed_loop(pr, c_i, c9.K, c9.L, h_len=HH, correct=cw_correct_b2(CTXB, s0))
    arms["iaaft"] = c7.iaaft_ctx_rollout(c_i, c9.K * c9.L); pickle.dump(arms, open(path, "wb")); print(f"    series {i} done in {time.time() - t0:.0f}s", flush=True); return arms
def run_system(r):
    path = os.path.join(DEV_OUT, f"y_sys_{r['name']}_{NSER}_{'_'.join(f'{a}{s}' for a, s, _ in SETTINGS)}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); ns = min(NSER, len(ctx)); os_ = c7.OneStep(judge); per = [run_series(r, ctx, i) for i in range(ns)]
    arms = {a: np.concatenate([p[a] for p in per], 0) for a in per[0]}; p2 = os.path.join(DEV_OUT, f"roll_v2_{r['name']}.npy")
    if os.path.exists(p2): arms["v2_cl"] = np.load(p2)[:ns]
    row = dict(system=r["name"], D=int(ctx.shape[-1]))
    for nm, x in arms.items():
        for k, v in metrics(x, fut[:ns], ctx[:ns], os_, r).items(): row[f"{nm}:{k}"] = v
    pickle.dump(row, open(path, "wb")); print("Y", r["name"], {a: round(row[f"{a}:kl_rg"], 2) for a in arms}, flush=True); return row
dY = pd.DataFrame([run_system(r) for r in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy"))]); n = len(dY); ia = dY["iaaft:dc_abs"]
AY = [a for a in ["iaaft", "v2_cl", "pooled"] + [s[0] for s in SETTINGS] + [SETTINGS[0][0] + "_other", "b2r0.3", "b2r1", "b2r3"] if f"{a}:kl_rg" in dY]
print(f"\n===== V3Y (n={n} dev10 systems, {NSER} series each; medians over systems; closed loop; flat base unless b2r) =====")
print(pd.DataFrame({m: {a: dY[f"{a}:{m}"].median() for a in AY} for m in ("kl_rg", "dc_abs", "copy", "stdr", "nrmse128")}).round(3).to_string())
pk = dY["pooled:kl_rg"]; ft_names = [s[0] for s in SETTINGS]
print("\nY1 ft vs pooled (kl):")
for a in ft_names: print(f"  {a}: median kl {dY[f'{a}:kl_rg'].median():.2f} vs pooled {pk.median():.2f} (ratio {dY[f'{a}:kl_rg'].median() / pk.median():.2f}); lower on {int((dY[f'{a}:kl_rg'] < pk).sum())}/{n}; stdr {dY[f'{a}:stdr'].median():.2f}")
y1 = [a for a in ft_names if dY[f"{a}:kl_rg"].median() <= 0.8 * pk.median() and (dY[f"{a}:kl_rg"] < pk).sum() >= 7 and 0.7 <= dY[f"{a}:stdr"].median() <= 1.4]; print("  Y1:", "IMPROVES-GENERATION " + str(y1) if y1 else "no")
beat = [a for a in AY if a not in ("iaaft", "v2_cl") and dY[f"{a}:kl_rg"].median() <= 1.15 * dY["iaaft:kl_rg"].median() and (dY[f"{a}:dc_abs"] <= ia - 1).sum() >= 5 and 0.7 <= dY[f"{a}:stdr"].median() <= 1.4]
print("Y2 BEATS-IAAFT:", beat if beat else "none (no arm has kl <= 1.15 x iaaft AND dc <= iaaft - 1 on >= 5/10 AND stdr in range)")
oth = SETTINGS[0][0] + "_other"; ratio = dY[f"{SETTINGS[0][0]}:kl_rg"] / dY[f"{oth}:kl_rg"]; c_ = int((ratio <= 0.9).sum())
print(f"Y3 series-specific: {SETTINGS[0][0]} / {oth} kl ratio median {ratio.median():.2f}; <= 0.9 on {c_}/{n} ->", "SERIES-SPECIFIC" if c_ >= 7 else ("GENERIC (no in-context information)" if abs(ratio.median() - 1) < 0.05 else "mixed"))
for a in ft_names: print(f"Y4 {a}: nrmse128 {dY[f'{a}:nrmse128'].median():.2f} vs pooled {dY['pooled:nrmse128'].median():.2f}; better by >= 0.1 on {int((dY[f'{a}:nrmse128'] <= dY['pooled:nrmse128'] - 0.1).sum())}/{n} (needs >= 7)")
if len(ft_names) > 1: print(f"Y5 {ft_names[1]} vs {ft_names[0]}: kl {dY[f'{ft_names[1]}:kl_rg'].median():.2f} vs {dY[f'{ft_names[0]}:kl_rg'].median():.2f}; nrmse128 {dY[f'{ft_names[1]}:nrmse128'].median():.2f} vs {dY[f'{ft_names[0]}:nrmse128'].median():.2f}")
print("V3V references (different run): ridgeC kl 7.63, rcC0.1 5.56, rcC0.3 3.84, iaaft 0.875; b2r arms are the retrained version of rcC.")
print("per-system kl  iaaft / pooled / " + " / ".join(ft_names) + f" / {oth} / b2r3:", {s[:10]: tuple(round(float(dY.loc[dY.system == s, f"{a}:kl_rg"].iloc[0]), 2) for a in ["iaaft", "pooled"] + ft_names + [oth, "b2r3"]) for s in dY["system"]})
