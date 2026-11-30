# ======================= CELL V3Q (E1 + E3: is the problem the ONE-CHUNK generator or the closed loop?  no training; ~3-5 min per dev system; resumable) =======================
# Question: given the REAL history before every chunk (teacher forcing: no accumulated error, no exposure bias), does the corrector produce chunks whose one-step dynamics are consistent with the real series?
# Arms (all tail metrics on the last 2048 steps; every chunk of every arm is conditioned on the REAL last 32 samples, then the 28 chunks are concatenated):
#   gen12_n20 / gen12_n80 / gen4_n20 : start = flat chunk + noise(sigma0), sigma0 = 12 or 4, 20 or 80 Heun steps   (the v2 generator; n80 = the sampler-resolution check E3)
#   den{0.1,0.3,1,3}                 : start = the REAL chunk + noise(sigma),  20 steps   (does the denoiser keep local dynamics when the signal IS there?)
# References (same systems): iaaft = iaaft_ctx, v2cl = stored closed-loop v2 rollout, acal = stored closed-loop calibrated rollout (if their files exist), floor = real tail vs real first half (V3L).
# Metrics: dc_abs, dc_signed (+ = rougher than real), kl_rg, irrev, rmse1 (mean over chunks of RMSE of the generated chunk against the real next chunk, context-normalised units; not a skill measure for gen arms).
# Pre-stated reading (dev only, medians over systems; closed-loop v2 dc about 6.9, iaaft about 5.7, floor about 0.15):
#   R1 gen12_n20 dc_abs <= iaaft - 1 nat on >= 7/10 systems     -> the one-chunk generator is fine; the loss is in the closed loop (exposure bias / accumulation / no memory).
#   R2 gen12_n20 dc_abs within 0.5 of closed-loop v2            -> the closed loop is NOT the cause; the generator itself (32-sample conditioning, pooled prior, training) is.
#   R3 otherwise                                                  -> both contribute.
#   R4 den{sigma}: dc_abs at sigma = 0.3 > 3 -> the network destroys local dynamics even when the true chunk is given plus moderate noise (network / training fault);
#                  dc_abs at sigma = 1 < 1.5 -> the denoiser is fine up to sigma 1 and the loss happens when generating from noise.
#   R5 |dc(gen12_n80) - dc(gen12_n20)| < 0.3 and the same for kl -> the sampler resolution is not the issue (E3).
# Not tested here: closed-loop with real history is not a forecast; an arm that memorises (copy) would look good, so copy is printed (>= 0.5 required to count R1).
import glob, os, pickle, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); L_ = c9.L; H_ = c9.H; CTX = 512
ARMS_TF = [("gen12_n20", "gen", 12.0, 20), ("gen12_n80", "gen", 12.0, 80), ("gen4_n20", "gen", 4.0, 20), ("den0.1", "den", 0.1, 20), ("den0.3", "den", 0.3, 20), ("den1", "den", 1.0, 20), ("den3", "den", 3.0, 20)]
def cw_sample(cor, start, hist, s0, steps, seed):
    B, Lc, D = start.shape
    a = np.ascontiguousarray(start.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1))
    o = cor.correct(a, h, mode="ode", sigma0=s0, n_steps=steps, noise_init=True, seed=seed)
    return o.reshape(B, D, Lc).transpose(0, 2, 1)
def tf_arm(cor, ctx, fut, kind, s0, steps):
    full = np.concatenate([ctx, fut], 1); n, _, D = full.shape; out = np.zeros_like(fut)
    for k in range(fut.shape[1] // L_):
        a = CTX + k * L_; hist = full[:, a - H_:a, :]
        start = np.repeat(hist[:, -1:, :], L_, 1) if kind == "gen" else fut[:, k * L_:(k + 1) * L_, :]
        out[:, k * L_:(k + 1) * L_] = cw_sample(cor, start.astype(np.float32), hist.astype(np.float32), s0, steps, 7 + k)
    return np.clip(np.nan_to_num(out, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)
def run_tf(r):
    path = os.path.join(DEV_OUT, f"tf_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); T = c9.K * c9.L; TL = c7.TAIL; os_ = c7.OneStep(judge)
    arms = {"iaaft": c7.iaaft_ctx_rollout(ctx, T)}
    for nm in ("v2", "acal"):
        p = os.path.join(DEV_OUT, f"roll_{nm}_{r['name']}.npy")
        if os.path.exists(p): arms[nm + "_cl"] = np.load(p)
    for nm, kind, s0, steps in ARMS_TF: arms[nm] = tf_arm(cor, ctx, fut, kind, s0, steps)
    row = dict(system=r["name"], D=int(ctx.shape[-1]))
    for nm, x in arms.items():
        m = c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"])
        for k in ("kl_rg", "dc_abs", "irrev", "copy"): row[f"{nm}:{k}"] = float(np.median(m[k]))
        row[f"{nm}:dc_signed"] = float(np.median([np.log(os_.err(x[i, -TL:]) / (os_.err(fut[i, -TL:]) + 1e-12) + 1e-12) for i in range(len(fut))]))
        row[f"{nm}:rmse1"] = float(np.median([np.mean([np.sqrt(np.mean((x[i, k * L_:(k + 1) * L_] - fut[i, k * L_:(k + 1) * L_]) ** 2)) for k in range(T // L_)]) for i in range(len(fut))]))
    pf = os.path.join(DEV_OUT, f"dcres_{r['stratum']}_{r['name']}.pkl")
    row["floor:dc_abs"] = float(pickle.load(open(pf, "rb"))["floor:dc_mean"]) if os.path.exists(pf) else np.nan
    pickle.dump(row, open(path, "wb")); print("tf", row["system"], {a: round(row[f"{a}:dc_abs"], 2) for a in arms}, flush=True); return row
dQ = pd.DataFrame([run_tf(r) for r in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy"))])
AQ = [a for a in ["iaaft", "v2_cl", "acal_cl"] + [x[0] for x in ARMS_TF] if f"{a}:dc_abs" in dQ]
print(f"\n===== V3Q (n={len(dQ)} dev systems; medians; every tf arm conditioned on REAL history; floor dc median {dQ['floor:dc_abs'].median():.2f}) =====")
print(pd.DataFrame({m: {a: dQ[f"{a}:{m}"].median() for a in AQ} for m in ("dc_abs", "dc_signed", "kl_rg", "irrev", "copy", "rmse1")}).round(3).to_string())
n = len(dQ); ia = dQ["iaaft:dc_abs"]
print("\n#systems where dc_abs <= iaaft - 1 nat:", {a: int((dQ[f"{a}:dc_abs"] <= ia - 1).sum()) for a in AQ if a != "iaaft"}, "of", n)
if "v2_cl:dc_abs" in dQ:
    g = dQ["gen12_n20:dc_abs"].median(); v = dQ["v2_cl:dc_abs"].median(); i_ = ia.median()
    print(f"R1/R2 : gen12_n20 {g:.2f} | closed-loop v2 {v:.2f} | iaaft {i_:.2f} | #systems <= iaaft-1: {int((dQ['gen12_n20:dc_abs'] <= ia - 1).sum())}/{n} | |gen12 - v2cl| = {abs(g - v):.2f} (R2 if < 0.5)")
print(f"R4    : dc_abs den0.3 {dQ['den0.3:dc_abs'].median():.2f} (>3 -> network breaks local dynamics) | den1 {dQ['den1:dc_abs'].median():.2f} (<1.5 -> denoiser fine up to sigma 1)")
print(f"R5    : n80 - n20: dc {dQ['gen12_n80:dc_abs'].median() - dQ['gen12_n20:dc_abs'].median():+.2f} | kl {dQ['gen12_n80:kl_rg'].median() - dQ['gen12_n20:kl_rg'].median():+.2f} (|dc|<0.3 and |kl| small -> sampler resolution not the issue)")
