# ======================= CELL V3M (is the gap to IAAFT-ctx about CROSS-CHANNEL structure?  no training; ~4-6 min per dev system; resumable) =======================
# Hypothesis (from reading the code, NOT yet tested):  confirm7.iaaft rotates the real context's spectrum by a COMMON random phase for all channels, so iaaft_ctx keeps the real inter-channel phase relations;
# the corrector is channel-independent (D=1) and iaaft_project works per channel.  For D>1 systems kl_rg uses the raw multichannel state (corrlib.state_vectors), so cross-channel structure is scored directly.
# New arms:  iaaft_indep = iaaft_ctx with INDEPENDENT phases per channel (same 40 iterations);  proj_comm40 = iaaft_project started from the context spectrum with a common random phase (iaaft-style init).
# Metrics on the last 2048 steps (medians over series, then over systems):  kl_joint (the existing kl_rg),  kl_chan (mean over channels of the SINGLE-channel delay-embedded KL),  xc_err (mean |cross-correlation(real) - cross-correlation(gen)| over channel pairs, lags 0/4/16; D>1 only).
# Pre-stated reading (dev only; D>1 systems for the cross-channel claims):
#   iaaft_indep kl_joint >= 1.3 x iaaft  AND  xc_err(iaaft_indep) >> xc_err(iaaft)   -> cross-channel phase structure is what makes iaaft_ctx good on kl_rg.
#   kl_chan(corrector arms) within 1.3 x kl_chan(iaaft)                              -> the corrector's gap is cross-channel, not per-channel statistics (then the corrector must become multichannel to compete).
#   kl_chan(corrector arms) still >= 1.5 x kl_chan(iaaft)                            -> the per-channel statistics are the problem as well; cross-channel is at most part of it.
#   proj_comm40 / iaaft in 0.85..1.15                                                  -> the V3J machinery mismatch was the initialisation.
import glob, os, pickle, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
lh = c7.lh
DEV_OUT = globals().get("DEV_OUT", "results_v3dev")
def kl_of(real, gen):
    D = real.shape[1]; svr, svg = lh._sv(real, D), lh._sv(gen, D); return float(lh.kl_gmm(svr, svg, 0.15 * float(svr.std())))
def kl_chan(real, gen): return float(np.mean([kl_of(real[:, c:c + 1], gen[:, c:c + 1]) for c in range(real.shape[1])]))
def xcorr(x, lags=(0, 4, 16)):
    z = (x - x.mean(0)) / (x.std(0) + 1e-9); T = len(z); return [z[l:].T @ z[:T - l] / (T - l) for l in lags]
def xc_err(real, gen):
    D = real.shape[1]
    if D < 2: return np.nan
    off = ~np.eye(D, dtype=bool); return float(np.mean([np.abs(a - b)[off].mean() for a, b in zip(xcorr(real), xcorr(gen))]))
def iaaft_indep_rollout(ctx, n_steps, seed=0):
    n, T, D = ctx.shape; nb = int(np.ceil(n_steps / T)); out = np.zeros((n, n_steps, D), np.float32)
    for i in range(n):
        blocks = [np.concatenate([c7.iaaft(ctx[i][:, d:d + 1], 40, seed + 31 * i + b + 1000 * d) for d in range(D)], 1) for b in range(nb)]
        out[i] = np.concatenate(blocks, 0)[:n_steps]
    return out
def comm_start(ref, rng):
    F = np.fft.rfft(ref.astype(np.float64), axis=0); ph = rng.uniform(0, 2 * np.pi, (F.shape[0], 1)); ph[0] = 0
    if len(ref) % 2 == 0: ph[-1] = 0
    return np.fft.irfft(F * np.exp(1j * ph), n=len(ref), axis=0)
def proj_comm(base, ctx, n_iter, T0=512, seed=0):
    out = base.copy(); rng = np.random.default_rng(seed)
    for b in range(base.shape[0]):
        for s in range(T0, base.shape[1] - T0 + 1, T0): out[b, s:s + T0] = iaaft_project(comm_start(ctx[b], rng), ctx[b], n_iter)
    return out
MM = ("kl_joint", "kl_chan", "xc_err")
rowsM = []
for r in [d for d in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{d['name']}.npy"))]:
    path = os.path.join(DEV_OUT, f"chan_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsM.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); P = predictors["panda"]; T = c9.K * c9.L; TL = c7.TAIL
    xa = np.load(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")); rp = os.path.join(DEV_OUT, f"roll_panda_{r['name']}.npy")
    if os.path.exists(rp): xp = np.load(rp)
    else: xp = cl.closed_loop(P, ctx, c9.K, c9.L, h_len=c9.H); np.save(rp, xp)
    arms = {"acal": xa, "proj_corr": project_rollout(xa, ctx, 20), "panda": xp, "proj_panda": project_rollout(xp, ctx, 20), "proj_shuf20": project_src(xa, ctx, 20, "shuffle", seed=1),
            "proj_comm40": proj_comm(xa, ctx, 40, seed=3), "iaaft": c7.iaaft_ctx_rollout(ctx, T), "iaaft_indep": iaaft_indep_rollout(ctx, T), "proj_real20": project_src(fut, ctx, 20)}
    row = dict(system=r["name"], D=int(ctx.shape[-1]))
    for nm, x in arms.items():
        v = [(kl_of(fut[i, -TL:], x[i, -TL:]), kl_chan(fut[i, -TL:], x[i, -TL:]), xc_err(fut[i, -TL:], x[i, -TL:])) for i in range(len(fut))]
        for j, k in enumerate(MM): row[f"{nm}:{k}"] = float(np.nanmedian([a[j] for a in v])) if not np.all(np.isnan([a[j] for a in v])) else np.nan
    pickle.dump(row, open(path, "wb")); rowsM.append(row); print(row["system"], "D=%d" % row["D"], {a: round(row[f"{a}:kl_joint"], 2) for a in arms}, flush=True)
dM = pd.DataFrame(rowsM); AM = ("acal", "proj_corr", "panda", "proj_panda", "proj_shuf20", "proj_comm40", "iaaft", "iaaft_indep", "proj_real20")
print("\ndims of the dev systems:", dict(zip(dM["system"].str[:10], dM["D"])))
for lab, sub in (("ALL systems", dM), ("D>1 systems", dM[dM["D"] > 1])):
    if len(sub) == 0: continue
    print(f"\nmedians over {lab} (n={len(sub)}; lower better):"); print(pd.DataFrame({m: {a: sub[f"{a}:{m}"].median() for a in AM} for m in MM}).round(3).to_string())
S = dM[dM["D"] > 1] if (dM["D"] > 1).any() else dM; md = lambda a, m: S[f"{a}:{m}"].median()
print("\nratios (D>1 systems): iaaft_indep/iaaft kl_joint %.2f | proj_comm40/iaaft kl_joint %.2f | proj_corr/iaaft kl_chan %.2f | acal/iaaft kl_chan %.2f | panda/iaaft kl_chan %.2f" %
      (md("iaaft_indep", "kl_joint") / md("iaaft", "kl_joint"), md("proj_comm40", "kl_joint") / md("iaaft", "kl_joint"), md("proj_corr", "kl_chan") / md("iaaft", "kl_chan"), md("acal", "kl_chan") / md("iaaft", "kl_chan"), md("panda", "kl_chan") / md("iaaft", "kl_chan")))
