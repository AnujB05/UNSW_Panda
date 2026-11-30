# LS8a operators: constrained proximal restoration around R (pre-registered 2026-11-28, LS8a + A1). Numpy in/out, torch inside.
import numpy as np, torch
import dn_l1_common as KK
torch.set_num_threads(4)
EB = KK.E_T  # 48 geometric bands over bins 1..192 (n = 384 -> rfft has 193 bins)
def band_t(v):  # v (N, nbins) torch -> (N, NB); mirrors KK.band_mean
    out = []
    for b in range(len(EB) - 1):
        lo, hi = EB[b], (EB[b + 1] if b < len(EB) - 2 else EB[-1] + 1); out.append(v[:, lo:hi].mean(1))
    return torch.stack(out, 1)
def targets_ctx(X, n=384, k=None):
    """context statistics exactly as project2 uses them. k = use only last k steps (None = full). returns tq (N,n), logamp band (N,NB)."""
    X = np.asarray(X, np.float64); S = X if k is None else X[:, -k:]
    tq = np.stack([np.interp(np.linspace(0, S.shape[1] - 1, n), np.arange(S.shape[1]), np.sort(s)) for s in S])
    amp = KK.amp_base(S, n)
    return tq, KK.band_mean(np.log(amp + 1e-6), EB)
def targets_oracle(Y):  # Y (N,n) true tail
    Y = np.asarray(Y, np.float64); return np.sort(Y, 1), KK.band_mean(np.log(np.abs(np.fft.rfft(Y, axis=1)) + 1e-6), EB)
def dpopt(R, X, tq, ls, l, steps=1000, lr=0.05, return_diag=False):
    """min_Z mean|Z-R| + l (Lm + Ls), init Z=R, standardised by full-context mean/std. R (N,n), X (N,512), tq (N,n), ls (N,NB)."""
    R = np.asarray(R, np.float64); m = X.mean(1, keepdims=True); s = X.std(1, keepdims=True) + 1e-9
    Rt = torch.tensor((R - m) / s); tqt = torch.tensor((tq - m) / s); lst = torch.tensor(ls - np.log(s))  # log-amplitude shifts by -log s under standardisation
    Z = Rt.clone().requires_grad_(True); opt = torch.optim.Adam([Z], lr=lr)
    def parts(Z):
        lm = (torch.sort(Z, 1).values - tqt).abs().mean(1)
        la = band_t(torch.log(torch.fft.rfft(Z, dim=1).abs() + 1e-6)); ls_ = (la - lst).abs().mean(1); return lm, ls_
    with torch.no_grad(): lm0, ls0 = parts(Rt)
    for it in range(steps):
        for g in opt.param_groups: g["lr"] = lr * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * it / max(steps - 1, 1))))
        lm, ls_ = parts(Z); loss = ((Z - Rt).abs().mean(1) + l * (lm + ls_)).sum(); opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad(): lm1, ls1 = parts(Z)
    out = Z.detach().numpy() * s + m
    if return_diag: return out, dict(lm0=float(lm0.mean()), ls0=float(ls0.mean()), lm1=float(lm1.mean()), ls1=float(ls1.mean()))
    return out
