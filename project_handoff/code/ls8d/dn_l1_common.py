# L1 common numpy helpers (pre-registered 2026-11-27: project doc "Learned-target-statistics-L1-preregistration"). No lane imports.
import numpy as np
LEV = np.linspace(0, 1, 33)
def edges(nf, nb=48): return np.unique(np.round(np.geomspace(1, nf, nb + 1)).astype(int))
E_T = edges(192); E_C = edges(256); NBT = len(E_T) - 1; DIM = 33 + NBT
def band_mean(v, e):
    out = []
    for b in range(len(e) - 1):
        lo, hi = e[b], (e[b + 1] if b < len(e) - 2 else e[-1] + 1); out.append(v[:, lo:hi].mean(1))
    return np.stack(out, 1)
def feats(X):
    X = np.asarray(X, np.float64); n = len(X); q = np.quantile(X, LEV, axis=1).T; q2 = np.quantile(X[:, -256:], LEV, axis=1).T
    F = np.abs(np.fft.rfft(X, axis=1)); sb = band_mean(np.log(F + 1e-6), E_C); seg = X.reshape(n, 4, 128); m, s = seg.mean(2), seg.std(2)
    t = np.arange(128) - 63.5; slope = (X[:, -128:] * t).sum(1) / (t ** 2).sum(); l64m, l64s = X[:, -64:].mean(1, keepdims=True), X[:, -64:].std(1, keepdims=True)
    Xc = X - X.mean(1, keepdims=True); den = (Xc ** 2).sum(1) + 1e-9; ac = np.stack([(Xc[:, l:] * Xc[:, :-l]).sum(1) / den for l in (1, 2, 4, 8, 16)], 1)
    P = F[:, 1:] ** 2 + 1e-9; flat = np.exp(np.log(P).mean(1)) / P.mean(1)
    return np.concatenate([q, q2, sb, m, s, slope[:, None], l64m, l64s, ac, flat[:, None]], 1).astype(np.float32)
def amp_base(X, n):
    X = np.asarray(X, np.float64); F = np.abs(np.fft.rfft(X, axis=1)); kk = np.arange(n // 2 + 1) * X.shape[1] / n
    return np.stack([np.interp(kk, np.arange(F.shape[1]), f) for f in F]) * np.sqrt(n / X.shape[1])
def targets(X, Y):
    X = np.asarray(X, np.float64); Y = np.asarray(Y, np.float64); n = Y.shape[1]; dq = np.quantile(Y, LEV, axis=1).T - np.quantile(X, LEV, axis=1).T
    la = np.log(np.abs(np.fft.rfft(Y, axis=1)) + 1e-6) - np.log(amp_base(X, n) + 1e-6); return np.concatenate([dq, band_mean(la, E_T)], 1).astype(np.float32)
CEN = np.sqrt(E_T[:-1] * E_T[1:]).astype(float)
def project2(init, ctx, d, n_iter, rng=None, random_phase=False):
    n = len(init); tq = np.sort(np.interp(np.linspace(0, len(ctx) - 1, n), np.arange(len(ctx)), np.sort(ctx))); F = np.abs(np.fft.rfft(ctx)); kk = np.arange(n // 2 + 1) * len(ctx) / n
    amp = np.interp(kk, np.arange(len(F)), F) * np.sqrt(n / len(ctx))
    if d is not None:
        tq = np.maximum.accumulate(tq + np.interp(np.linspace(0, 1, n), LEV, d[:33])); amp = amp * np.exp(np.interp(np.arange(len(amp)), CEN, d[33:]))
    amp[0] = abs(tq.sum()); ph = np.angle(np.fft.rfft(init)) if not random_phase else rng.uniform(0, 2 * np.pi, n // 2 + 1)
    if random_phase: ph[0] = 0
    y = np.fft.irfft(amp * np.exp(1j * ph), n=n)
    for _ in range(n_iter): y = tq[np.argsort(np.argsort(y))]; y = np.fft.irfft(amp * np.exp(1j * np.angle(np.fft.rfft(y))), n=n)
    return tq[np.argsort(np.argsort(y))].astype(np.float32)
