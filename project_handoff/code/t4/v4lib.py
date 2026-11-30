"""v4lib.py -- confirm13 model library.  Whole-window, time-domain, forecast-conditioned denoising model (EDM-style), no DCT cutoff, no calibration wrapper.
What is modelled: p(next 128 samples | previous 512 samples [, a forecast of those 128 samples]).  Everything is in context-normalised units, relative to the last context value (a translation-equivariance assumption: dynamics do not depend on the offset).
Pieces and their (stated) basis:
  * conditional denoising score matching with EDM preconditioning (Karras et al. 2022): the denoiser is the score of the noised conditional density (Vincent 2011; Tweedie).  Basis: theory.
  * forecast as LEARNED conditioning, trained against a zoo of imperfect forecasts (hold, ridge-AR, corrupted truth: low-passed / damped / time-shifted / rescaled), so that how far to trust the forecast is learned from forecast-vs-context agreement.  Basis: Bayesian conditioning; the zoo is a modelling choice (heuristic) -- Panda is NEVER in the training zoo.
  * optional spectral pre-whitening (whiten=True): each of context / forecast / target segment is orthonormally Fourier-filtered by 1/sqrt(PSD_ctx + eps) (Welch PSD of the context), a fixed invertible linear map, so that isotropic noise in the whitened space is noise shaped like the signal's own second-order structure.  Basis: exact for stationary Gaussian signals (Wiener); heuristic otherwise (non-stationary windows, segment-wise circular FFT, the eps floor).
"""
import math, time, numpy as np, torch, torch.nn as nn
from scipy.signal import lfilter, welch

C_LEN, H_LEN, PATCH = 512, 128, 16


# ----------------------------------------------------------------------------------------------- synthetic non-chaotic bank
def synth_bank(n, T=4096, seed=0):
    """[n,T,1] float32 mixture of NON-chaotic processes: resonant AR(2), quasi-periodic sums with slow amplitude modulation (+noise), trend+seasonal, persistent AR(1).  Generic stochastic/regular series, not tied to any benchmark."""
    rng = np.random.default_rng(seed); out = np.zeros((n, T, 1), np.float32); t = np.arange(T)
    for i in range(n):
        kind = rng.integers(0, 4)
        if kind == 0:
            r = rng.uniform(0.8, 0.995); th = rng.uniform(0.02, 1.5); x = lfilter([1.0], [1.0, -2 * r * math.cos(th), r * r], rng.standard_normal(T + 500))[500:]
        elif kind == 1:
            x = np.zeros(T)
            for _ in range(rng.integers(1, 5)):
                per = np.exp(rng.uniform(math.log(8), math.log(250))); am = 1 + 0.5 * np.sin(2 * math.pi * t / rng.uniform(500, 3000) + rng.uniform(0, 6.3))
                x += rng.uniform(0.3, 1.0) * am * np.sin(2 * math.pi * t / per + rng.uniform(0, 6.3))
            x += rng.uniform(0.0, 0.3) * x.std() * rng.standard_normal(T)
        elif kind == 2:
            per = rng.choice([12, 24, 48, 96, 168]) * rng.uniform(0.8, 1.2); x = rng.uniform(-1, 1) * t / T * 3 + np.sin(2 * math.pi * t / per + rng.uniform(0, 6.3)) + 0.4 * np.sin(4 * math.pi * t / per) + rng.uniform(0.0, 0.4) * rng.standard_normal(T)
        else:
            ph = rng.uniform(0.9, 0.999); x = lfilter([1.0], [1.0, -ph], rng.standard_normal(T + 500))[500:]
        out[i, :, 0] = x
    return out


# ----------------------------------------------------------------------------------------------- forecast zoo (training-time conditioning signals)
def fc_hold(hist, H=H_LEN): return np.repeat(hist[:, -1:], H, 1)

def fc_ar(hist, H=H_LEN, p=16, lam=1e-2):
    """batched ridge AR(p) fitted on each history window, iterated H steps, per-step clipped to the history range +- 3 sd.  hist [B,T]."""
    B, T = hist.shape; y = hist.astype(np.float64)
    X = np.stack([y[:, p - j - 1:T - j - 1] for j in range(p)] + [np.ones((B, T - p))], 2); t = y[:, p:]
    A = np.einsum("bti,btj->bij", X, X) + lam * (T - p) * np.eye(p + 1)[None]; w = np.linalg.solve(A, np.einsum("bti,bt->bi", X, t)[..., None])[..., 0]
    lo, hi = y.min(1) - 3 * y.std(1), y.max(1) + 3 * y.std(1); buf = np.concatenate([y[:, -p:], np.zeros((B, H))], 1)
    for s in range(H):
        v = (w[:, :p] * buf[:, s:s + p][:, ::-1]).sum(1) + w[:, p]; buf[:, p + s] = np.clip(v, lo, hi)
    return buf[:, p:].astype(np.float32)

def fc_corrupt(hist, chunk, rng):
    """imperfect forecasts built from the truth: low-pass (random cutoff), damping towards the last value (random rate), time shift (+-6), amplitude scale, noise.  Emulates smooth/blurred/lagged/shrunk forecasters."""
    B, H = chunk.shape; F = np.fft.rfft(chunk, axis=1); fr = np.linspace(0, 1, F.shape[1])[None]; cut = np.exp(rng.uniform(math.log(0.03), math.log(0.4), (B, 1)))
    y = np.fft.irfft(F * (1.0 / (1.0 + (fr / cut) ** 6)), n=H, axis=1); last = hist[:, -1:]; tt = np.arange(H)[None] / H
    y = last + (y - last) * np.exp(-rng.uniform(0, 3, (B, 1)) * tt) * rng.uniform(0.6, 1.2, (B, 1))
    sh = rng.uniform(-6, 6, (B, 1)); idx = np.clip(np.arange(H)[None] + sh, 0, H - 1); i0 = np.floor(idx).astype(int); i1 = np.minimum(i0 + 1, H - 1); a = idx - i0
    y = np.take_along_axis(y, i0, 1) * (1 - a) + np.take_along_axis(y, i1, 1) * a
    return (y + rng.uniform(0, 0.1, (B, 1)) * chunk.std(1, keepdims=True) * rng.standard_normal((B, H))).astype(np.float32)

ZOO_P = dict(none=0.2, hold=0.15, ar=0.25, corrupt=0.25, shifted=0.15)      # training mixture of forecast sources ("shifted": the forecast of a DIFFERENT window = a wrong-but-plausible forecast, teaches the model to ignore forecasts that disagree with the context)
def make_fc(hist, chunk, rng, probs):
    B = len(hist); src = rng.choice(len(probs), B, p=np.array(list(probs.values())) / sum(probs.values())); names = list(probs); fc = np.zeros((B, chunk.shape[1]), np.float32); has = np.ones(B, np.float32)
    for k, nm in enumerate(names):
        m = src == k
        if not m.any(): continue
        if nm == "none": has[m] = 0.0
        elif nm == "hold": fc[m] = fc_hold(hist[m])
        elif nm == "ar": fc[m] = fc_ar(hist[m])
        elif nm == "corrupt": fc[m] = fc_corrupt(hist[m], chunk[m], rng)
        elif nm == "shifted": fc[m] = np.roll(chunk, 1, 0)[m] - np.roll(hist[:, -1:], 1, 0)[m] + hist[m][:, -1:]            # another window's chunk, re-anchored to this window's last value
    return fc, has


# ----------------------------------------------------------------------------------------------- spectral whitening (fixed invertible linear map per segment)
def make_filter(hist, lens=(C_LEN, H_LEN), eps_rel=1e-2):
    """hist [B,512] -> dict length -> G [B, L//2+1]  (G = 1/sqrt(PSD + eps*mean PSD); PSD = Welch of the context, linearly interpolated onto each segment's rfft grid)."""
    f, P = welch(hist - hist.mean(1, keepdims=True), nperseg=128, noverlap=64, axis=1); P = P + eps_rel * P.mean(1, keepdims=True) + 1e-12; out = {}
    for L in lens:
        g = np.linspace(0, 0.5, L // 2 + 1); out[L] = np.stack([np.interp(g, f, p) for p in P]) ** -0.5
    return out

def wh(seg, G, inv=False):
    L = seg.shape[1]; Z = np.fft.rfft(seg, axis=1, norm="ortho"); return np.fft.irfft(Z / G[L] if inv else Z * G[L], n=L, axis=1, norm="ortho")


# ----------------------------------------------------------------------------------------------- the network
class V4Net(nn.Module):
    def __init__(s, d=128, layers=4, heads=4, P=PATCH, C=C_LEN, H=H_LEN):
        super().__init__(); s.P, s.nc, s.nh = P, C // P, H // P
        s.ec, s.ex, s.ef = nn.Linear(P, d), nn.Linear(P, d), nn.Linear(P + 1, d); s.pos = nn.Parameter(torch.randn(s.nc + 2 * s.nh, d) * 0.02)
        s.sg = nn.Sequential(nn.Linear(32, d), nn.SiLU(), nn.Linear(d, d)); s.register_buffer("fr", torch.exp(torch.linspace(0, math.log(100.0), 16)))
        s.tf = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, heads, 2 * d, 0.0, "gelu", batch_first=True, norm_first=True), layers, enable_nested_tensor=False)
        s.norm = nn.LayerNorm(d); s.out = nn.Linear(d, P); nn.init.zeros_(s.out.weight); nn.init.zeros_(s.out.bias)
    def forward(s, ctx, xin, fc, has, cn, keep=None):
        B = ctx.shape[0]; P = s.P; c = s.ec(ctx.reshape(B, s.nc, P)); x = s.ex(xin.reshape(B, s.nh, P))
        f = s.ef(torch.cat([fc.reshape(B, s.nh, P) * has[:, None, None], has[:, None, None].expand(B, s.nh, 1)], -1))
        ang = cn[:, None] * s.fr[None]; e = s.sg(torch.cat([torch.sin(ang), torch.cos(ang)], 1))[:, None]
        tok = torch.cat([c, x, f], 1) + s.pos[None] + e; kpm = None
        if keep is not None:
            kpm = torch.zeros(B, s.nc + 2 * s.nh, dtype=torch.bool); nk = int(math.ceil(keep / P)); kpm[:, :s.nc - nk] = True
        h = s.norm(s.tf(tok, src_key_padding_mask=kpm)); return s.out(h[:, s.nc:s.nc + s.nh]).reshape(B, -1)


class V4:
    SD = 1.0
    def __init__(s, whiten=False, probs=None, d=128, layers=4, seed=0):
        torch.manual_seed(seed); s.whiten, s.probs, s.seed = whiten, dict(probs if probs is not None else ZOO_P), seed
        s.net = V4Net(d, layers); s.ema = V4Net(d, layers); s.ema.load_state_dict(s.net.state_dict()); s.ema.eval()
        for p in s.ema.parameters(): p.requires_grad_(False)
    def n_params(s): return sum(p.numel() for p in s.net.parameters())
    # ---- batch preparation: shift to the last value, optional whitening; returns torch tensors + the state needed to invert
    def prep(s, hist, fc, chunk=None):
        last = hist[:, -1:]; hu = hist - last; fu = (fc - last) if fc is not None else None; yu = (chunk - last) if chunk is not None else None; st = dict(last=last, G=None, sc=1.0)
        if s.whiten:
            G = make_filter(hist); hu = wh(hu, G); fu = wh(fu, G) if fu is not None else None; yu = wh(yu, G) if yu is not None else None
            sc = hu.std(1, keepdims=True) + 1e-6; hu, fu, yu = hu / sc, (fu / sc if fu is not None else None), (yu / sc if yu is not None else None); st.update(G=G, sc=sc)
        t = lambda a: None if a is None else torch.from_numpy(np.ascontiguousarray(a, dtype=np.float32)); return t(hu), t(fu), t(yu), st
    def unprep(s, y, st):
        y = np.asarray(y, np.float64)
        if s.whiten: y = wh(y * st["sc"], st["G"], inv=True)
        return (y + st["last"]).astype(np.float32)
    def _D(s, net, ctx, xn, fc, has, sig, keep=None):
        sd = s.SD; c_skip = sd ** 2 / (sig ** 2 + sd ** 2); c_out = sig * sd / torch.sqrt(sig ** 2 + sd ** 2); c_in = 1 / torch.sqrt(sig ** 2 + sd ** 2)
        F = net(ctx, c_in[:, None] * xn, fc, has, 0.25 * torch.log(sig), keep); return c_skip[:, None] * xn + c_out[:, None] * F, c_out
    def fit(s, bank, steps=12000, bs=128, lr=1e-3, seed=0, verbose=True, log_every=1000, callback=None, cb_steps=()):
        """bank: object with .sample(B, rng) -> dict(hist [B,512,1], chunk [B,128,1]) (cl.Windows(.., h_len=512), or a mixture)."""
        rng = np.random.default_rng(seed); opt = torch.optim.AdamW(s.net.parameters(), lr=lr, weight_decay=1e-4); t0 = time.time(); run = 0.0
        for it in range(1, steps + 1):
            for g in opt.param_groups: g["lr"] = lr * min(1.0, it / 300) * (0.01 + 0.99 * 0.5 * (1 + math.cos(math.pi * it / steps)))
            b = bank.sample(bs, rng); hist, chunk = b["hist"][..., 0], b["chunk"][..., 0]; fc, has = make_fc(hist, chunk, rng, s.probs)
            ctx, fct, y, st = s.prep(hist, fc, chunk); has_t = torch.from_numpy(has)
            sig = torch.exp(-1.2 + 1.2 * torch.randn(bs)); xn = y + sig[:, None] * torch.randn_like(y)
            den, _ = s._D(s.net, ctx, xn, fct, has_t, sig); w = (sig ** 2 + s.SD ** 2) / (sig * s.SD) ** 2; loss = (w[:, None] * (den - y) ** 2).mean()
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(s.net.parameters(), 1.0); opt.step()
            with torch.no_grad():
                dcy = min(0.999, (1 + it) / (10 + it))
                for pe, pn in zip(s.ema.parameters(), s.net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
            run = 0.98 * run + 0.02 * loss.item() if it > 1 else loss.item()
            if verbose and it % log_every == 0: print(f"    step {it}/{steps} loss {run:.4f} ({time.time() - t0:.0f}s)", flush=True)
            if callback is not None and it in cb_steps: s.ema.eval(); callback(it, run)
        s.ema.eval(); return s
    @torch.no_grad()
    def sample(s, hist, fc=None, n=1, steps=18, smax=20.0, smin=0.01, rho=7.0, seed=0, keep=None, bs=512):
        """hist [B,512] (context-normalised units), fc [B,128] or None -> samples [n,B,128] in the same units (Heun ODE from sigma_max noise; the n samples differ only by the initial noise)."""
        B = len(hist); has = np.zeros(B, np.float32) if fc is None else np.ones(B, np.float32); fc_ = np.zeros((B, H_LEN), np.float32) if fc is None else fc
        ctx, fct, _, st = s.prep(hist.astype(np.float32), fc_.astype(np.float32)); has_t = torch.from_numpy(has); g = torch.Generator().manual_seed(seed)
        sg = (smax ** (1 / rho) + np.arange(steps) / (steps - 1) * (smin ** (1 / rho) - smax ** (1 / rho))) ** rho; sg = np.append(sg, 0.0); out = np.zeros((n, B, H_LEN), np.float32)
        for k in range(n):
            x = torch.randn(B, H_LEN, generator=g) * sg[0]
            for i in range(steps):
                s0, s1 = float(sg[i]), float(sg[i + 1]); d, _ = s._D(s.ema, ctx, x, fct, has_t, torch.full((B,), s0), keep); d0 = (x - d) / s0; xn = x + (s1 - s0) * d0
                if s1 > 0: d2, _ = s._D(s.ema, ctx, xn, fct, has_t, torch.full((B,), s1), keep); xn = x + (s1 - s0) * 0.5 * (d0 + (xn - d2) / s1)
                x = xn
            out[k] = s.unprep(x.numpy(), st)
        return np.clip(np.nan_to_num(out, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)
    def save(s, path): torch.save(dict(net=s.net.state_dict(), ema=s.ema.state_dict(), whiten=s.whiten, probs=s.probs), path)
    def load(s, path):
        st = torch.load(path); s.net.load_state_dict(st["net"]); s.ema.load_state_dict(st["ema"]); s.ema.eval(); return s


# ----------------------------------------------------------------------------------------------- bank mixture
class MixBank:
    """draw each batch element from one of several Windows banks with the given weights."""
    def __init__(s, banks, weights): s.b, s.w = banks, np.array(weights, float) / np.sum(weights)
    def sample(s, B, rng):
        k = rng.choice(len(s.b), B, p=s.w); parts = [(np.where(k == j)[0], s.b[j].sample(int((k == j).sum()), rng)) for j in range(len(s.b)) if (k == j).any()]
        hist = np.zeros((B, C_LEN, 1), np.float32); chunk = np.zeros((B, H_LEN, 1), np.float32)
        for idx, o in parts: hist[idx], chunk[idx] = o["hist"], o["chunk"]
        return dict(hist=hist, chunk=chunk)


# ----------------------------------------------------------------------------------------------- scoring
def crps_fair(S, y):
    """S [n,B,T] samples, y [B,T] -> CRPS per series [B] (fair estimator, mean over T)."""
    n = S.shape[0]; t1 = np.abs(S - y[None]).mean(0); t2 = 0.0
    for i in range(n):
        for j in range(i + 1, n): t2 = t2 + np.abs(S[i] - S[j])
    return (t1 - (t2 / (n * (n - 1) / 2)) * 0.5).mean(1) if n > 1 else t1.mean(1)
