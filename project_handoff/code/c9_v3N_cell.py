# ======================= CELL V3N (surrogate-started corrector: can the learned part add local dynamics ON TOP of an IAAFT skeleton?  ~4-6 min per dev system per view; resumable) =======================
# Idea: the skeleton (common-phase multichannel IAAFT of the real context, = iaaft_ctx) supplies marginal + spectrum + CROSS-CHANNEL phase for free; the corrector (v2, channel-independent, unchanged weights)
# is applied to each surrogate chunk instead of Panda's chunk: x_init = surrogate chunk + noise(sigma0), denoise with history from the corrected trajectory.  sigma0 small -> surrogate; large -> the old corrector (forgets the skeleton).
# NOT touched here: Panda's skill prefix (the hybrid cross-fade can be added afterwards; the tail metrics below cannot see it).  The base is the surrogate, so nothing here depends on Panda.
# Two views of every dev system:  'full' = all channels (D>1: tests whether cross-channel structure survives a channel-independent corrector);  'ch0' = first channel only (D=1: no cross-channel structure exists).
# Arms: iaaft (the skeleton alone) and s{sigma0} for sigma0 in SG.  Metrics (tail, medians over series): kl_rg (joint), dc_abs, dc_signed (log of one-step error ratio, + = rougher than real), irrev, sig_mmd, xc_err (cross-correlation error, D>1), kl_chan, copy.
# Pre-stated reading (dev only; decide per sigma0):
#   sanity     : s0.1 within 5% of iaaft on kl_rg, else the corrector distorts even at tiny noise.
#   survives   : kl_rg <= 1.15 x iaaft AND xc_err <= 1.5 x iaaft (full view) -> the channel-independent corrector does not destroy cross-channel structure at that sigma0.
#   adds       : dc_abs lower than iaaft by >= 0.5 nats on >= 7/10 systems AND (sig_mmd or irrev lower by >= 10% on >= 7/10 systems), while 'survives' holds and copy >= 0.5.
#   some sigma0 'adds'                  -> there is a learned contribution beyond the surrogate; next: multichannel version + Panda prefix + seeds.
#   none 'adds' but 'survives' holds    -> learned part adds nothing at this scale; the chaotic claim becomes the diagnostic one.
#   'survives' fails at every sigma0>0.1 -> channel-independence kills the skeleton: the corrector must become multichannel before this can be tested.
import glob, os, pickle, numpy as np, pandas as pd, corrlib as cl, confirm9 as c9, confirm7 as c7
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); SG = (0.1, 0.25, 0.5, 1.0, 2.0); L_ = c9.L
UNI = globals().get("V3N_UNI", True)
def _kl(real, gen):
    D = real.shape[1]; a, b = c7.lh._sv(real, D), c7.lh._sv(gen, D); return float(c7.lh.kl_gmm(a, b, 0.15 * float(a.std())))
def _klc(real, gen): return float(np.mean([_kl(real[:, c:c + 1], gen[:, c:c + 1]) for c in range(real.shape[1])]))
def _xcs(x, lags=(0, 4, 16)):
    z = (x - x.mean(0)) / (x.std(0) + 1e-9); T = len(z); return [z[l:].T @ z[:T - l] / (T - l) for l in lags]
def _xc(real, gen):
    D = real.shape[1]
    if D < 2: return np.nan
    off = ~np.eye(D, dtype=bool); return float(np.mean([np.abs(a - b)[off].mean() for a, b in zip(_xcs(real), _xcs(gen))]))
def surrogate_predict(sur, n_ctx):
    def f(traj):
        k = (traj.shape[1] - n_ctx) // L_; return sur[:, k * L_:(k + 1) * L_].astype(np.float32)
    return f
def run_view(r, view):
    path = os.path.join(DEV_OUT, f"sur_{view}_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); T = c9.K * c9.L; TL = c7.TAIL
    if view == "ch0": ctx, fut, judge = ctx[:, :, :1], fut[:, :, :1], judge[:, :, :1]
    os_ = c7.OneStep(judge); sur = c7.iaaft_ctx_rollout(ctx, T); arms = {"iaaft": sur}
    for s0 in SG: arms[f"s{s0}"] = cl.closed_loop(surrogate_predict(sur, ctx.shape[1]), ctx, c9.K, c9.L, h_len=c9.H, correct=c9.cw_correct(cor, s0, True))
    row = dict(system=r["name"], view=view, D=int(ctx.shape[-1]))
    for nm, x in arms.items():
        m = c7.all_metrics(x, fut, ctx, os_, r["dt"], None if view == "ch0" else r["lam"])
        for k, kk in (("kl_rg", "kl_rg"), ("dc_abs", "dc_abs"), ("irrev", "irrev"), ("sig_mmd", "sig_mmd"), ("copy", "copy")): row[f"{nm}:{k}"] = float(np.median(m[kk]))
        row[f"{nm}:dc_signed"] = float(np.median([np.log(os_.err(x[i, -TL:]) / (os_.err(fut[i, -TL:]) + 1e-12) + 1e-12) for i in range(len(fut))]))
        row[f"{nm}:kl_chan"] = float(np.median([_klc(fut[i, -TL:], x[i, -TL:]) for i in range(len(fut))]))
        xs = [_xc(fut[i, -TL:], x[i, -TL:]) for i in range(len(fut))]; row[f"{nm}:xc_err"] = float(np.nanmedian(xs)) if not np.all(np.isnan(xs)) else np.nan
    pickle.dump(row, open(path, "wb")); print(view, row["system"], {a: round(row[f"{a}:kl_rg"], 2) for a in arms}, flush=True); return row
AN = ["iaaft"] + [f"s{s}" for s in SG]; MN = ("kl_rg", "dc_abs", "dc_signed", "irrev", "sig_mmd", "xc_err", "kl_chan", "copy")
for view in (("full", "ch0") if UNI else ("full",)):
    dN = pd.DataFrame([run_view(r, view) for r in dev if os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy"))])
    print(f"\n===== view {view} (n={len(dN)} systems; medians; dc_abs lower better, dc_signed + = rougher than real) =====")
    print(pd.DataFrame({m: {a: dN[f"{a}:{m}"].median() for a in AN} for m in MN}).round(3).to_string())
    print("per sigma0 vs iaaft:  kl ratio | xc ratio | #systems dc_abs lower by >=0.5 | #sig_mmd lower by >=10% | #irrev lower by >=10% | copy>=0.5 (median)")
    for a in AN[1:]:
        kr = dN[f"{a}:kl_rg"].median() / dN["iaaft:kl_rg"].median(); xr = dN[f"{a}:xc_err"].median() / dN["iaaft:xc_err"].median() if view == "full" else float("nan")
        n_dc = int(((dN["iaaft:dc_abs"] - dN[f"{a}:dc_abs"]) >= 0.5).sum()); n_sg = int((dN[f"{a}:sig_mmd"] <= 0.9 * dN["iaaft:sig_mmd"]).sum()); n_ir = int((dN[f"{a}:irrev"] <= 0.9 * dN["iaaft:irrev"]).sum())
        print(f"  {a:6s} kl {kr:5.2f} | xc {xr:5.2f} | dc {n_dc:2d}/{len(dN)} | sig {n_sg:2d}/{len(dN)} | irrev {n_ir:2d}/{len(dN)} | copy {dN[f'{a}:copy'].median():.2f}")
