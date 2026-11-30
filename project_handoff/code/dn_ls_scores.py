# LS2 score library (torch, CPU). Pre-registered 2026-11-27 (Loss-comparison-LS2-proper-scores-preregistration).
# X: (B,K,T) ensemble of K trajectories, y: (B,T) truth. All scores are "lower is better"; ensemble terms use fair estimators (diagonal excluded).
import numpy as np, torch
EPS = 1e-8
def _dist(a, b):
    d2 = (a * a).sum(-1)[..., :, None] + (b * b).sum(-1)[..., None, :] - 2 * a @ b.transpose(-1, -2)
    return torch.sqrt(d2.clamp_min(0) + EPS)
def _offdiag_mean(M):
    K = M.shape[-1]; return (M.sum((-1, -2)) - M.diagonal(dim1=-2, dim2=-1).sum(-1)) / (K * (K - 1))
def es_fair(X, y):
    """X (...,K,d), y (...,d) -> (...,). Euclidean norm divided by sqrt(d). K>=2."""
    d = X.shape[-1]; s = d ** 0.5
    t1 = (torch.sqrt(((X - y[..., None, :]) ** 2).sum(-1) + EPS) / s).mean(-1)
    t2 = _offdiag_mean(_dist(X, X)) / s
    return t1 - 0.5 * t2
def patch_es(X, y, scales=(1, 16, 64, 256), per_scale=False):
    """multi-scale patch energy score; scale 1 with stride 1 is the per-step CRPS (mean over steps). returns (B,) [or dict]."""
    out = {}
    for w in scales:
        st = max(1, w // 2); Xp = X.unfold(-1, w, st).permute(0, 2, 1, 3); yp = y.unfold(-1, w, st)   # (B,P,K,w), (B,P,w)
        out[w] = es_fair(Xp, yp).mean(-1)
    tot = torch.stack(list(out.values()), 0).mean(0)
    return (tot, out) if per_scale else tot
def crps(X, y): return patch_es(X, y, scales=(1,))
def full_es(X, y): return es_fair(X, y)
def rep(v, name):
    if name == "raw": return v
    if name == "diff": return v[..., 1:] - v[..., :-1]
    if name == "pool8": T = v.shape[-1] // 8 * 8; return v[..., :T].reshape(*v.shape[:-1], T // 8, 8).mean(-1)
    raise ValueError(name)
def median_scale(Y, name, n=512, seed=0):
    """global median pairwise euclidean distance of truth vectors in representation `name` (one number, not per type)."""
    g = np.random.default_rng(seed); idx = g.choice(len(Y), size=min(n, len(Y)), replace=False); v = rep(torch.as_tensor(Y[idx], dtype=torch.float32), name)
    D = torch.cdist(v, v); iu = torch.triu_indices(len(v), len(v), 1); return float(D[iu[0], iu[1]].median())
MULT = (0.25, 0.5, 1.0, 2.0, 4.0)
def _k(d2, s):  # mixture of RBF, averaged over bandwidths; d2 squared distance
    return sum(torch.exp(-d2 / (2 * (m * s) ** 2)) for m in MULT) / len(MULT)
def kernel_score(X, y, s, name="raw"):
    """fair kernel score of the mixture-RBF kernel on representation `name`; = 0.5*MMD^2 in expectation (+const)."""
    Xr, yr = rep(X, name), rep(y, name); d2xx = _dist(Xr, Xr) ** 2 - EPS; d2xy = ((Xr - yr[:, None, :]) ** 2).sum(-1)
    return 0.5 * _offdiag_mean(_k(d2xx.clamp_min(0), s)) - _k(d2xy, s).mean(-1) + 0.5
def kernel_all(X, y, S):
    """full-path kernel + diff + pool8 auxiliaries (equal weights). S: dict of scales."""
    return sum(kernel_score(X, y, S[n], n) for n in ("raw", "diff", "pool8")) / 3
LAGS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
def vario_pairs(T, npl=64, seed=0):
    g = np.random.default_rng(seed); out = []
    for L in LAGS:
        if L < T: i = g.integers(0, T - L, npl); out.append((torch.as_tensor(i), torch.as_tensor(i + L)))
    return out
def vario_score(X, y, pairs, p=0.5):
    """variogram score (Scheuerer & Hamill 2015) on sampled pairs, unbiased for finite K; mean over pairs within a lag, then over lags."""
    K = X.shape[1]; tot = 0.0
    for i, j in pairs:
        a = ((y[:, i] - y[:, j]) ** 2 + 1e-8) ** (p / 2); e = ((X[:, :, i] - X[:, :, j]) ** 2 + 1e-8) ** (p / 2)
        m = e.mean(1); v = e.var(1, unbiased=True); tot = tot + ((a - m) ** 2 - v / K).mean(-1)
    return tot / len(pairs)
def band_edges(T, nb=36): return np.unique(np.round(np.geomspace(1, T // 2, nb + 1)).astype(int))
def log_psd_dist(x, y, edges):
    """x,y (B,T): mean over log-spaced bands of (log band power diff)^2."""
    Px = torch.fft.rfft(x, dim=-1).abs() ** 2; Py = torch.fft.rfft(y, dim=-1).abs() ** 2; d = 0.0; n = 0
    for a, b in zip(edges[:-1], edges[1:]):
        hi = max(b, a + 1); d = d + (torch.log(Px[:, a:hi].mean(-1) + 1e-6) - torch.log(Py[:, a:hi].mean(-1) + 1e-6)) ** 2; n += 1
    return d / n
def w1_marg(x, y): return (torch.sort(x, -1).values - torch.sort(y, -1).values).abs().mean(-1)
def stat_loss(x, y, edges, l1_w=None):
    """hand-set statistics loss (arm D6); x single trajectory (B,T). l1_w: optional (T,) weights for the pointwise L1 term (None: omitted)."""
    L = w1_marg(x, y) + log_psd_dist(x, y, edges)
    if l1_w is not None: L = L + ((x - y).abs() * l1_w).mean(-1)
    return L
def norm_at_B(fn, Bt, y, K=8):
    """normaliser = mean score of K identical copies of B's tail (a point forecast)."""
    X = Bt[:, None, :].expand(-1, K, -1).contiguous(); return float(fn(X, y).mean().clamp_min(1e-6))
# ---- numpy helpers for S0 (surrogates)
def iaaft(x, rng, n_iter=100):
    """IAAFT surrogate per row of x (n,T): exact marginal, approximate amplitude spectrum, random-ish phases."""
    T = x.shape[1]; xs = np.sort(x, axis=1); amp = np.abs(np.fft.rfft(x, axis=1)); y = rng.permuted(x, axis=1)
    for _ in range(n_iter):
        Y = np.fft.rfft(y, axis=1); y = np.fft.irfft(amp * np.exp(1j * np.angle(Y)), n=T, axis=1)
        r = np.argsort(np.argsort(y, axis=1), axis=1); y = np.take_along_axis(xs, r, axis=1)
    return y
