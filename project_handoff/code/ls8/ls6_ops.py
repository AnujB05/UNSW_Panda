# LS6 operators (pure numpy). Pre-registered 2026-11-28 (LS6). B = unprojected tail (n,384), PR = projected tail (n,384), X = context (n,512).
import numpy as np
KMAX = 192  # rfft bins for a 384-step tail
def band_masks(n=384):
    k = np.arange(n // 2 + 1); return dict(low=(k <= 2), mid=((k >= 3) & (k <= 8)), high=(k > 8))   # DC goes with low
def band_op(B, PR, w):
    m = band_masks(B.shape[1]); W = w[0] * m["low"] + w[1] * m["mid"] + w[2] * m["high"]
    D = np.fft.rfft(PR - B, axis=1); return B + np.fft.irfft(D * W[None], n=B.shape[1], axis=1)
def hramp_op(B, PR, a_max):
    a = a_max * np.arange(B.shape[1]) / (B.shape[1] - 1); return (1 - a)[None] * B + a[None] * PR
def qm_op(B, X, a):
    n = B.shape[1]; Z = np.empty_like(B, dtype=np.float64)
    for i in range(len(B)):
        tq = np.interp(np.linspace(0, len(X[i]) - 1, n), np.arange(len(X[i])), np.sort(X[i])); sb = np.sort(B[i]); tgt = (1 - a) * sb + a * tq
        Z[i] = tgt[np.argsort(np.argsort(B[i]))]
    return Z.astype(np.float32)
def ma_trend(v, win=96):
    h = win // 2; p = np.pad(v, (h, h - 1 if win % 2 == 0 else h), mode="reflect"); return np.convolve(p, np.ones(win) / win, mode="valid")[:len(v)]
def resid_proj(B, X, project2, win=96):
    out = np.empty_like(B, dtype=np.float32)
    for i in range(len(B)):
        m = ma_trend(B[i], win); xc = X[i] - ma_trend(X[i], win); out[i] = m + project2(B[i] - m, xc, None, 40)
    return out
