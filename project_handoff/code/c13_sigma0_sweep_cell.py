# CELL 13 [IDENTITY-LIMIT SWEEP] -- paste AFTER cell 6 (needs `cor`, loaded by that cell) and cell 3. ONE chunk only (the first 128 steps), no rollout. Expect a few minutes.
# Question: does the learned denoiser itself bias Panda's first chunk, or is sigma0=0.5 simply too noisy?  (acal_ref has MSE ratio 1.63 vs Panda at h=96, inside chunk 1.)
# Pre-stated readings (ratio = corrected MSE / Panda MSE, normalised by context sd, median over series within a system, then median over systems; 'passes' = ratio <= 1.05 on >= 70% of systems):
#  A  some sigma0 with REL_CHANGE >= 0.10 passes   -> refinement can do no harm while changing the chunk; acal's sigma0=0.5 is just too large (a tuning defect).
#  B  no sigma0 with REL_CHANGE >= 0.10 passes     -> the learned denoiser pulls Panda's chunk away from the truth even at small noise (a design defect; conditioning on 32 samples cannot beat Panda's 512-sample view).
#  C  a sigma0 passes only with REL_CHANGE < 0.02  -> refinement mode is the identity: no harm, but also no gain (does not count as a corrector gain).
#  Gain (separate): ratio < 0.95 on >= 70% of systems at some sigma0 with REL_CHANGE >= 0.10 -> real pointwise improvement.
#  Differences smaller than the seed spread (printed) are not read.  Modes: 'ode' = SDEdit-style (noise to sigma0 then denoise, what acal uses in chunk 1), 'tweedie' = one-shot posterior mean D(chunk; sigma0) (no sampling noise), 'wiener' = linear shrinkage only (no network).
SIG0 = (0.02, 0.05, 0.1, 0.2, 0.5); HS = (32, 64, 96, 128); NSEED = 3
def _chunk1(nm):
    S = R1[nm]; ctx = S["ctx"]; fut = S["fut"][:, :c9.L]; pan = S["arms"]["panda"][:, :c9.L]; sd = ctx.std(1, keepdims=True) + 1e-6
    return ctx, fut, pan, sd, ctx[:, -32:, :]
def _apply(model, pan, hist, mode, s0, seed):
    B, Lc, D = pan.shape
    a = np.ascontiguousarray(pan.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1))
    if mode == "ode": o = model.correct(a, h, mode="ode", sigma0=s0, seed=seed, noise_init=True)
    elif mode == "tweedie": o = model.correct(a, h, mode="tweedie", sigma0=s0, seed=seed)
    else: o = model.correct(a, h, mode="wiener", sigma0=s0)
    return o.reshape(B, D, Lc).transpose(0, 2, 1).astype(np.float32)
def _mse(x, fut, sd, h): return np.mean(((x[:, :h] - fut[:, :h]) / sd) ** 2, (1, 2))
rows = []; t0 = time.time()
for nm in names:
    if "panda" not in R1[nm]["arms"]: continue
    ctx, fut, pan, sd, hist = _chunk1(nm); pm = {h: _mse(pan, fut, sd, h) for h in HS}
    for mode in ("ode", "tweedie", "wiener"):
        for s0 in SIG0:
            for sd_ in range(NSEED if mode == "ode" else 1):
                out = _apply(cor, pan, hist, mode, s0, 100 + sd_)
                rel = float(np.median(np.sqrt(np.mean((out - pan) ** 2, (1, 2))) / (np.sqrt(np.mean(pan ** 2, (1, 2))) + 1e-9)))
                r = dict(system=nm, mode=mode, sigma0=s0, seed=sd_, rel_change=rel)
                for h in HS: r[f"ratio{h}"] = float(np.median(_mse(out, fut, sd, h) / (pm[h] + 1e-12)))
                rows.append(r)
    print(f"{nm:28s} done  {time.time() - t0:5.0f}s", flush=True)
SW = pd.DataFrame(rows)
g = SW.groupby(["mode", "sigma0", "system"]).agg(rel=("rel_change", "mean"), r96=("ratio96", "mean"), r128=("ratio128", "mean"), r32=("ratio32", "mean")).reset_index()
summ = g.groupby(["mode", "sigma0"]).agg(rel_change=("rel", "median"), ratio32=("r32", "median"), ratio96=("r96", "median"), ratio128=("r128", "median"),
                                         frac_pass96=("r96", lambda v: float(np.mean(v <= 1.05))), frac_gain96=("r96", lambda v: float(np.mean(v < 0.95)))).round(3)
print("\n===== medians over systems (ratio = corrected MSE / Panda MSE on chunk 1; rel_change = ||corrected-Panda|| / ||Panda||) =====")
print(summ.to_string())
sp = SW[SW["mode"] == "ode"].groupby(["sigma0", "system"]).ratio96.std().groupby("sigma0").median().round(3)
print("\nseed spread of ratio96 for 'ode' (median over systems of sd over 3 seeds):", sp.to_dict())
for mode in ("ode", "tweedie"):
    s = summ.loc[mode]
    A = ((s.rel_change >= 0.10) & (s.frac_pass96 >= 0.70)).any(); Cc = ((s.rel_change < 0.02) & (s.frac_pass96 >= 0.70)).any(); G = ((s.rel_change >= 0.10) & (s.frac_gain96 >= 0.70)).any()
    print(f"[{mode}] A (harmless while changing chunk): {A} | C (identity only at tiny change): {Cc} | real gain: {G} | => ",
          "A" if A else ("B (denoiser biases Panda even at small sigma0)" if not Cc else "C/B mixed: harmless only where it changes almost nothing"))
