# LS8d operator: PROX with switchable terms (pre-reg LS8d). Same optimiser as LS8c. Deterministic.
import numpy as np, torch
import ls8c_ops as O
torch.set_num_threads(2)
def raw_targets(X):  # raw single-realisation periodogram of the last 432 context steps (standardised), bins 1..215
    X = np.asarray(X, np.float64); m = X.mean(1, keepdims=True); s = np.maximum(X.std(1, keepdims=True), 0.1); Z = torch.tensor(((X - m) / s)[:, -O.NSEG:]); Z = Z - Z.mean(1, keepdim=True)
    return (torch.fft.rfft(Z, dim=1).abs() ** 2 / O.NSEG)[:, 1:-1].numpy()
def prox(R_full, X, l, wm=1.0, wp=1.0, raw=False, steps=2000, lr=0.05, diag=False):
    q, qd, psi, m, s = O.targets(X); R_full = np.asarray(R_full, np.float64); Rs = torch.tensor((R_full - m) / s); head = Rs[:, 336:384]; Rt = Rs[:, 384:]
    q, psi = torch.tensor(q), torch.tensor(psi); rawt = torch.tensor(raw_targets(X)) if raw else None
    Z = Rt.clone().requires_grad_(True); opt = torch.optim.Adam([Z], lr=lr)
    def parts(Z):
        seg = torch.cat([head, Z], 1); lm = (torch.sort(seg, 1).values - q).abs().mean(1)
        if raw:
            sg = seg - seg.mean(1, keepdim=True); I = (torch.fft.rfft(sg, dim=1).abs() ** 2 / O.NSEG)[:, 1:-1]; lp = torch.log10((I + 1e-6) / (rawt + 1e-6)).abs().mean(1)
        else: lp = torch.log10((O.welch_t(seg)[:, 1:] + 1e-6) / (psi + 1e-6)).abs().mean(1)
        return lm, lp
    for it in range(steps):
        for g in opt.param_groups: g["lr"] = lr * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * it / max(steps - 1, 1))))
        lm, lp = parts(Z); loss = ((Z - Rt).abs().mean(1) + l * (wm * lm + wp * lp)).sum(); opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        lm, lp = parts(Z); fin = float(((Z - Rt).abs().mean(1) + l * (wm * lm + wp * lp)).mean())
        # also report the Welch distance regardless of arm so families are comparable
        seg = torch.cat([head, Z], 1); lw = float(torch.log10((O.welch_t(seg)[:, 1:] + 1e-6) / (psi + 1e-6)).abs().mean())
    out = Z.detach().numpy() * s + m
    return (out, dict(lm=float(lm.mean()), lp=float(lp.mean()), lw=lw, loss=fin)) if diag else out
