"""
diag9.py -- no-training diagnostics on rollouts we already produce (reuse confirm7.arm_rollouts output).

D1  contraction:     per-chunk std ratio of each arm vs truth, compared with the teacher-forced one-step gain rho of the base predictor raised to the chunk index.
                     Question: is the closed-loop collapse explained by a fixed per-chunk gain (rho^k), or faster (exposure bias) or slower?
D2  band energy:     DCT energy per band of late chunks, arm / truth, bands 0..7 of 16 coefficients (bands 4..7 are the ones the corrector's network does NOT model).
D3  memorisation:    nearest-training-chunk distance of generated late chunks relative to the same distance for real held-out chunks.  ratio << 1 means generated chunks
                     sit closer to training chunks than real ones do (copying / analog behaviour); ratio ~ 1 means real-like novelty.

Nothing here trains anything.  All arrays are in the normalised units used by corrlib (context mean/std).
"""
import numpy as np
from scipy.fft import dct
from scipy.spatial import cKDTree

L = 128


def _chunks(x, L=L):
    B, T, D = x.shape
    return x[:, : (T // L) * L].reshape(B, T // L, L, D)


def chunk_std(x):
    c = _chunks(x); return c.std(2).mean(-1)                      # [B, K]


def d1_contraction(roll, fut, rho_tf):
    """Returns dict with measured ratio per chunk (median over series) and the rho^k prediction (k = 1..K)."""
    sr = chunk_std(roll) / (chunk_std(fut) + 1e-12)               # [B,K]
    K = sr.shape[1]
    return dict(measured=np.median(sr, 0), measured_q25=np.percentile(sr, 25, 0), measured_q75=np.percentile(sr, 75, 0), predicted=rho_tf ** np.arange(1, K + 1))


def teacher_forced_gain(predict, series, ctx_len=512, step=L, n_max=400):
    """rho = median over real windows of std(predicted chunk) / std(true chunk), using TRUE contexts.  series [B,T,D] normalised."""
    B, T, D = series.shape; rs = []
    pos = list(range(ctx_len, T - L + 1, step))
    for p in pos:
        ctx = series[:, p - ctx_len: p]; true = series[:, p: p + L]
        pred = predict(ctx)
        rs.append(pred.std(1).mean(-1) / (true.std(1).mean(-1) + 1e-12))
        if len(rs) * B >= n_max:
            break
    return float(np.median(np.concatenate(rs)))


def d2_band_energy(roll, fut, n_bands=8, late_from=0.5):
    """Median over series and late chunks of arm band energy / truth band energy; chunks taken relative to their first sample (as in confirm5)."""
    def en(x):
        c = _chunks(x); K = c.shape[1]; c = c[:, int(late_from * K):]
        c = c - c[:, :, :1]
        co = dct(c, axis=2, norm="ortho")                           # [B,K',L,D]
        e = (co ** 2).sum(-1)                                       # [B,K',L]
        return e.reshape(e.shape[0], e.shape[1], n_bands, -1).sum(-1)   # [B,K',bands]
    er, ef = en(roll), en(fut)
    return np.median(er / (ef + 1e-12), axis=(0, 1)), np.median(ef, axis=(0, 1)) / np.median(ef, axis=(0, 1)).sum()


def _rel_chunks(x, stride_t=4, late_from=0.5):
    c = _chunks(x); K = c.shape[1]; prev_last = x[:, L - 1::L][:, :K - 1]            # sample before each chunk start (k>=1)
    c1 = c[:, 1:] - prev_last[:, :, None, :]
    c1 = c1[:, int(late_from * K) - 1:]
    c1 = c1[:, :, ::stride_t, :]
    return c1.reshape(-1, c1.shape[2] * c1.shape[3])


def d3_memorisation(roll, fut, train_arr, n_lib=30000, seed=0, stride_t=4):
    """Median NN distance (generated late chunk -> training chunk library) / median NN distance (real late chunk -> library).  train_arr [N,T,D] normalised."""
    rng = np.random.default_rng(seed)
    lib = _rel_chunks(train_arr, stride_t, late_from=0.0)
    if len(lib) > n_lib:
        lib = lib[rng.choice(len(lib), n_lib, replace=False)]
    tree = cKDTree(lib)
    dg = tree.query(_rel_chunks(roll, stride_t))[0]; dr = tree.query(_rel_chunks(fut, stride_t))[0]
    return float(np.median(dg) / (np.median(dr) + 1e-12)), float(np.median(dg)), float(np.median(dr))


def run_all(arms, fut, predict, train_arr, series_for_tf):
    """arms: dict name -> rollout [B,T,D] (the dict returned by confirm7.arm_rollouts).  Returns nested dict of results."""
    rho = teacher_forced_gain(predict, series_for_tf)
    out = dict(rho_tf=rho, d1={}, d2={}, d3={})
    for a, r in arms.items():
        T = min(r.shape[1], fut.shape[1]); r = r[:, :T]; f = fut[:, :T]
        out["d1"][a] = d1_contraction(r, f, rho)
        out["d2"][a], out["d2_truth_share"] = d2_band_energy(r, f)
        out["d3"][a] = d3_memorisation(r, f, train_arr)
    return out


def report(res, log=print):
    log(f"teacher-forced one-step std gain rho = {res['rho_tf']:.3f}")
    log("D1 measured std ratio at chunks k=1,2,4,8,16,last  vs  rho^k")
    for a, d in res["d1"].items():
        m, p = d["measured"], d["predicted"]; ks = [0, 1, 3, 7, 15, len(m) - 1]
        log(f"  {a:10s} " + " ".join(f"k{k+1}:{m[k]:.2f}" for k in ks if k < len(m)) + "   | rho^k: " + " ".join(f"{p[k]:.2f}" for k in ks if k < len(m)))
    log("D2 late-chunk band energy ratio arm/truth (bands 0..7; 4..7 = not modelled by the network)   truth share: " + " ".join(f"{x:.4f}" for x in res["d2_truth_share"]))
    for a, e in res["d2"].items():
        log(f"  {a:10s} " + " ".join(f"{x:8.3f}" for x in e))
    log("D3 NN distance to training chunks: generated / real   (<<1 copy-like, ~1 real-like)")
    for a, (r, dg, dr) in res["d3"].items():
        log(f"  {a:10s} ratio {r:.2f}   (gen {dg:.3f}, real {dr:.3f})")
