# LS8b library (pre-registration 2026-11-28 LS8b). Metrics are a vectorised re-implementation of gap_check.metrics + dn_ls2.probes (checked numerically in test_lib.py).
import numpy as np
from scipy.signal import welch
import dn_l1_common as KK
n = 384; NB = n // 2 + 1                      # rfft bins 0..192
Wt = np.full(NB, 2.0); Wt[0] = 0.0; Wt[-1] = 1.0   # Parseval weights, DC excluded
def acf(a, lags):
    a = a - a.mean(1, keepdims=True); v = (a * a).mean(1) + 1e-9; return np.stack([(a[:, l:] * a[:, :-l]).mean(1) / v for l in lags], 1)
def metrics(A, Y):
    A = np.asarray(A, np.float64); Y = np.asarray(Y, np.float64); p, y = A[:, 384:], Y[:, 384:]; lags = range(1, 33)
    R = {"mae720": np.abs(A - Y)[:, :720].mean(1), "spread": A[:, 336:].std(1) / (Y[:, 336:].std(1) + 1e-6)}
    a = welch(A[:, 336:], nperseg=128, noverlap=64, axis=1)[1][:, 1:]; b = welch(Y[:, 336:], nperseg=128, noverlap=64, axis=1)[1][:, 1:]
    R["psd"] = np.abs(np.clip(np.log10((a + 1e-6) / (b + 1e-6)), -4, 4)).mean(1); R["marg"] = np.abs(np.sort(A[:, 336:], 1) - np.sort(Y[:, 336:], 1)).mean(1)
    R["p_inc"] = np.abs(np.sort(np.diff(p, axis=1), 1) - np.sort(np.diff(y, axis=1), 1)).mean(1)
    R["p_ac"] = np.abs(acf(p, lags) - acf(y, lags)).mean(1); return R
def add_rows(rows, dn, ty, arm, A, Y, grp):
    Mt = metrics(A, Y)
    for g in sorted(set(grp)):
        m = grp == g; rows.append(dict(dataset=dn, type=ty, arm=arm, series=g, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in Mt.items()}))
def project3(init, tq, amp, n_iter=40):
    """vectorised project2 with explicit targets: init (N,n), tq (N,n) sorted, amp (N,NB)."""
    amp = amp.copy(); amp[:, 0] = np.abs(tq.sum(1)); ph = np.angle(np.fft.rfft(init, axis=1)); y = np.fft.irfft(amp * np.exp(1j * ph), n=n, axis=1)
    rk = lambda v: np.argsort(np.argsort(v, axis=1), axis=1)
    for _ in range(n_iter): y = np.take_along_axis(tq, rk(y), 1); y = np.fft.irfft(amp * np.exp(1j * np.angle(np.fft.rfft(y, axis=1))), n=n, axis=1)
    return np.take_along_axis(tq, rk(y), 1).astype(np.float32)
def smooth_amp(F, w=9):
    P = F ** 2; k = np.ones(w) / w; pad = w // 2; out = np.empty_like(P)
    for i in range(len(P)): out[i] = np.convolve(np.pad(P[i], pad, mode="reflect"), k, mode="valid")
    out[:, 0] = F[:, 0] ** 2; return np.sqrt(out)
def unit_shape(F, sig):  # F rfft amplitudes (DC ignored), returns amplitude shape with unit non-DC power as F/(n sigma) form
    F = F.copy(); F[:, 0] = 0; tot = np.sqrt((Wt * F ** 2).sum(1, keepdims=True)) + 1e-12; return F / tot
def comps_from_tail(T):
    """true-tail components: mu, sig, u (sorted standardised), shape_exact, shape_smooth, all (N,*)."""
    T = np.asarray(T, np.float64); mu = T.mean(1); sig = T.std(1) + 1e-12; u = np.sort((T - mu[:, None]) / sig[:, None], 1)
    F = np.abs(np.fft.rfft(T - mu[:, None], axis=1)); return dict(mu=mu, sig=sig, u=u, se=unit_shape(F, sig), ss=unit_shape(smooth_amp(F), sig))
def comps_from_ctx(X):
    """context components exactly as project2 builds its targets (tq by interpolation of the sorted context, amp_base)."""
    X = np.asarray(X, np.float64); tq = np.stack([np.interp(np.linspace(0, X.shape[1] - 1, n), np.arange(X.shape[1]), np.sort(r)) for r in X])
    mu = tq.mean(1); sig = tq.std(1) + 1e-12; u = np.sort((tq - mu[:, None]) / sig[:, None], 1); F = KK.amp_base(X, n)
    return dict(mu=mu, sig=sig, u=u, se=unit_shape(F, sig), ss=unit_shape(smooth_amp(F), sig), tq=tq, amp=F)
def build(C, L, S, M, P):
    """C: dict of component dicts {'L':..,'S':..,'M':..,'P':..}; picks mu from C['L'], sig from C['S'], u from C['M'], spectral shape (key) from C['P'] = (dict, 'se'|'ss')."""
    mu = C["L"]["mu"]; sig = C["S"]["sig"]; u = C["M"]["u"]; Pd, key = C["P"]; tq = mu[:, None] + sig[:, None] * u; amp = Pd[key] * n * sig[:, None]; return tq, amp
def arm_projection(R, Cc, Co, code):
    """code = 4 chars: L,S,M in {0,1}; P in {a: ctx exact, b: ctx smooth, c: oracle exact, d: oracle smooth}."""
    pick = lambda b: Co if b == "1" else Cc
    pp = {"a": (Cc, "se"), "b": (Cc, "ss"), "c": (Co, "se"), "d": (Co, "ss")}[code[3]]
    tq, amp = build(dict(L=pick(code[0]), S=pick(code[1]), M=pick(code[2]), P=pp), *code); return project3(R, tq, amp)
