# LS8c operator: metric-aligned proximal restoration PROX (pre-registered 2026-11-28 LS8c). Numpy in/out, torch inside. Deterministic (no RNG).
import numpy as np, torch
torch.set_num_threads(2)
NP, HOP, NSEG = 128, 64, 432; WIN = torch.hann_window(NP, periodic=True, dtype=torch.float64)  # scipy.signal.welch defaults: hann (periodic), detrend constant, density scaling
def welch_t(v):  # v (N,L) -> (N,65) psd, scipy-equivalent (onesided density, detrend='constant')
    fr = v.unfold(1, NP, HOP); fr = fr - fr.mean(2, keepdim=True); F = torch.fft.rfft(fr * WIN, dim=2); P = (F.abs() ** 2) / (WIN.pow(2).sum()); P[..., 1:-1] *= 2.0
    return P.mean(1)
def interp_sorted(S, m):  # S (N,L) numpy sorted rows -> (N,m) by linear interpolation on [0,1] grid
    return np.stack([np.interp(np.linspace(0, S.shape[1] - 1, m), np.arange(S.shape[1]), r) for r in S])
def targets(X):
    """context-derived targets in context-standardised units: q (N,432) sorted values, qd (N,431) sorted increments, psi (N,64) Welch psd bins 1.. ."""
    X = np.asarray(X, np.float64); m = X.mean(1, keepdims=True); s = np.maximum(X.std(1, keepdims=True), 0.1); Z = (X - m) / s
    q = interp_sorted(np.sort(Z, 1), NSEG); qd = interp_sorted(np.sort(np.diff(Z, axis=1), 1), NSEG - 1)
    psi = welch_t(torch.tensor(Z)).numpy()[:, 1:]; return q, qd, psi, m, s
def prox(R_full, X, init_tail=None, l=1.0, mu=0.0, steps=int(__import__("os").environ.get("LS8C_STEPS", "1000")), lr=0.05, diag=False):
    """min_z mean|z-R_tail| + l*(Lm + Lp + mu*Li) on the metric segment steps 336:768 (head 336:384 = R fixed). init_tail None -> R. R_full (N,768)."""
    q, qd, psi, m, s = targets(X); R_full = np.asarray(R_full, np.float64); Rs = torch.tensor((R_full - m) / s); head = Rs[:, 336:384]; Rt = Rs[:, 384:]
    q, qd, psi = map(torch.tensor, (q, qd, psi)); z0 = Rt if init_tail is None else torch.tensor((np.asarray(init_tail, np.float64) - m) / s)
    Z = z0.clone().requires_grad_(True); opt = torch.optim.Adam([Z], lr=lr)
    def parts(Z):
        seg = torch.cat([head, Z], 1); lm = (torch.sort(seg, 1).values - q).abs().mean(1)
        lp = torch.log10((welch_t(seg)[:, 1:] + 1e-6) / (psi + 1e-6)).abs().mean(1)
        li = (torch.sort(seg[:, 1:] - seg[:, :-1], 1).values - qd).abs().mean(1); return lm, lp, li
    for it in range(steps):
        for g in opt.param_groups: g["lr"] = lr * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * it / max(steps - 1, 1))))
        lm, lp, li = parts(Z); loss = ((Z - Rt).abs().mean(1) + l * (lm + lp + mu * li)).sum(); opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad(): lm, lp, li = parts(Z); fin = float(((Z - Rt).abs().mean(1) + l * (lm + lp + mu * li)).mean())
    out = Z.detach().numpy() * s + m
    return (out, dict(lm=float(lm.mean()), lp=float(lp.mean()), li=float(li.mean()), loss=fin)) if diag else out
