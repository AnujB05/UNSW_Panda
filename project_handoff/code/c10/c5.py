# CELL 5 -- shared estimators (one implementation per metric, used for EVERY arm and every control)
# Pre-stated readings are in the notebook's first cell. Nothing here depends on the arm.
from scipy.spatial.distance import pdist
import warnings; warnings.filterwarnings("ignore", message="Sparse invariant checks")
# Note: the authors' histogram code drops points in the lowest bin of every dimension (coordinates > 0); kept unchanged for protocol fidelity, it hits true and generated data alike.
L_, K_, TAIL_, T_ = c9.L, c9.K, c7.TAIL, c9.K * c9.L
def nbins_for(D): return 30 if D <= 3 else (12 if D == 4 else 5)
def _clean(x): return np.clip(np.nan_to_num(np.asarray(x, np.float32), nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)
def corr_dim(x, radii=None, n=1500, seed=0):
    """Grassberger-Procaccia slope on the state vectors of x [T,D] (delay embedding for D=1).  Radii: from the REAL series (passed in for generated ones)."""
    sv = lh._sv(x, x.shape[1]); rng = np.random.default_rng(seed); p = sv[rng.choice(len(sv), min(n, len(sv)), replace=False)]; d = pdist(p)
    if radii is None: radii = np.quantile(d, np.geomspace(0.01, 0.3, 12))
    C = np.array([(d < r).mean() for r in radii]); ok = C > 0
    return (float(np.polyfit(np.log(radii[ok]), np.log(C[ok]), 1)[0]) if ok.sum() >= 4 else float("nan")), radii
def smape(a, b): return float(np.mean(2 * np.abs(a - b) / (np.abs(a) + np.abs(b) + 1e-8)))
def std_metrics(gen, fut, ctx, os_, dt, lam, refcd):
    """gen, fut [T,D] full rollouts (3584 steps, context-normalised).  Returns a dict of floats.  refcd = (radii, cd_real) of the REAL tail."""
    g = _clean(gen); D = fut.shape[1]; o = {}
    try: o["D_stsp"] = float(dmm.geometrical_misalignment(torch.tensor(g), torch.tensor(fut.astype(np.float32)), n_bins=nbins_for(D)))     # authors' code, true||gen
    except Exception: o["D_stsp"] = float("nan")
    o["D_H"] = float(dmm.temporal_misalignment(g, fut, smoothing=20))
    o["MASE10"] = float(dmm.MASE(torch.tensor(g), torch.tensor(fut.astype(np.float32)), steps=10))
    tg, tf = g[-TAIL_:], fut[-TAIL_:]
    m = c7.nl_metrics(tg, tf, ctx, os_, dt, lam); ts = dg.tail_stats(tg, tf)
    for k in ("kl_rg", "sig_mmd", "irrev", "copy"): o[k] = m[k]
    o["dc_abs"] = float(abs(np.log(max(m["dc_ratio"], 1e-9)))) if np.isfinite(m["dc_ratio"]) else float("nan")
    o["lyap_err"] = abs(m["lyap_ratio"] - 1.0) if np.isfinite(m["lyap_ratio"]) else float("nan")
    o["psd_hel2"], o["stdr"] = ts["psd_hel2"], ts["std_ratio"]
    cdg, _ = corr_dim(tg, refcd[0]); o["cd_err"] = abs(cdg - refcd[1]) if np.isfinite(cdg) and np.isfinite(refcd[1]) else float("nan")
    for h in (128, 256, 512): o[f"nrmse{h}"] = float(np.sqrt(np.mean((g[:h] - fut[:h]) ** 2) / (np.mean(fut[:h] ** 2) + 1e-12)))
    o["mae128"] = float(np.mean(np.abs(g[:128] - fut[:128])) / (fut.std() + 1e-9)); o["smape128"] = smape(g[:128], fut[:128])
    e = np.sqrt(np.mean((g[:512] - fut[:512]) ** 2 / (fut.std(0) ** 2 + 1e-12), 1)); o["vpt"] = float(np.argmax(e > 0.5)) if (e > 0.5).any() else 512.0       # steps until RMS error exceeds 0.5 sd (our definition)
    return o
def eval_arm(x, fut, ctx, os_, dt, lam, refs):
    rows = [std_metrics(x[i], fut[i], ctx[i], os_, dt, lam, refs[i]) for i in range(len(fut))]
    return {k: np.array([r[k] for r in rows], float) for k in rows[0]}
def make_controls(test, judge, ctx, fut, seed=0):
    """Reference rollouts that involve no model.  floor: another REAL trajectory of the same system, normalised with this series' context stats (two different ones -> floor noise)."""
    n = len(fut); out = {}; rng = np.random.default_rng(seed)
    mu, sd = test[:, :512].astype(np.float64).mean(1, keepdims=True), test[:, :512].astype(np.float64).std(1, keepdims=True); sd = np.where(sd < 1e-6, 1.0, sd)
    for nm, sh in (("ctl_floorA", 0), ("ctl_floorB", 1)):
        out[nm] = np.stack([((judge[(i + sh) % len(judge), 512:512 + T_] - mu[i]) / sd[i]) for i in range(n)]).astype(np.float32)
    out["ctl_iaaft_real"] = np.stack([c7.iaaft(fut[i], 40, seed + i) for i in range(n)])
    out["ctl_gauss_cov"] = np.stack([rng.multivariate_normal(fut[i].mean(0), np.atleast_2d(np.cov(fut[i].T)), T_) for i in range(n)]).astype(np.float32)
    return out
print("estimators ready | D_stsp bins by D:", {d: nbins_for(d) for d in (1, 2, 3, 4, 6)})
