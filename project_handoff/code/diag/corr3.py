"""
corr3.py -- v3 candidate corrector (axis A3 + B1).  Everything else is identical to the v3-lite corrector (EDM, orthonormal DCT, first M=64 coefficients through the
network, relative history H=32, channel-independent, pretrained on pooled systems).

A3  context-adaptive prior.  From the series' OWN 512-sample context (the same information IAAFT/AR use) compute, per channel, the std of each DCT coefficient of
    128-sample windows (stride 16, relative to the sample before the window, exactly how chunks are represented), divide by the pooled prior std, average the log ratio
    in NB=16 bands and clamp to +-1.5.  This vector g is (i) an extra network input and (ii) rescales the Wiener skip prior:  s_eff = s_pool * exp(g_expanded).
    Training uses the same quantity from the stats window of each training sample, so train/test are consistent (chunk k=1..6 in training, any k at test).
B1  annealed sigma0: sigma0(k) = s_lo + (s_hi - s_lo) * min(1, k/ramp)   (small sigma0 early keeps Panda's chunk; large later hands over to the prior).
Controls built in:  g can be replaced (shuffled / zero) at test time -> if the gain survives a wrong g, the context features are not what helps.
"""
import math, time
import numpy as np
import torch, torch.nn as nn
import corrlib as cl

NB = 16
G_CLAMP = 1.5


def ctx_feats(ctx, dctm, s_pool, L=128, stride=16):
    """ctx [N,T] (normalised by its own stats) -> g [N,NB] (float32)."""
    N, T = ctx.shape
    starts = np.arange(1, T - L + 1, stride)
    idx = starts[:, None] + np.arange(L)[None]
    Wn = ctx[:, idx] - ctx[:, starts - 1][:, :, None]
    C = np.einsum("kl,nwl->nwk", dctm, Wn)
    sc = C.std(1)
    lr = np.log(sc + 1e-6) - np.log(s_pool[None] + 1e-6)
    return np.clip(lr.reshape(N, NB, L // NB).mean(2), -G_CLAMP, G_CLAMP).astype(np.float32)


class EDMNet3(cl.EDMNet):
    """EDMNet with (a) g as extra input and (b) per-sample prior std s_eff = s_pool * exp(g)."""

    def __init__(self, L, h_len, hidden=384, n_blocks=3, M=64, use_feat=True, use_s=True):
        super().__init__(L, 1, h_len, hidden, n_blocks, M)
        self.use_feat, self.use_s = use_feat, use_s
        din = self.M + h_len + 1 + (NB if use_feat else 0)
        self.inp = nn.Linear(din, hidden)

    def denoise3(self, c, sigma, hist_rel, h_last, mask, g):
        B = c.shape[0]
        sg = sigma[:, None, None]
        S = self.s[None].expand(B, -1, -1)
        if self.use_s:
            S = S * torch.exp(g.repeat_interleave(self.L // NB, 1))[:, None, :]
        s2, g2 = S ** 2, sg ** 2
        c_skip = s2 / (g2 + s2)
        c_out = sg * S / torch.sqrt(g2 + s2)
        c_in = 1.0 / torch.sqrt(g2 + s2)
        z = (c_in * c)[:, :, : self.M].reshape(B, -1)
        parts = [z, (hist_rel * mask[:, None, None]).flatten(1), h_last]
        if self.use_feat:
            parts.append(g)
        cond = cl._fourier_emb(torch.log(sigma) / 4.0)
        hdn = self.inp(torch.cat(parts, 1))
        for blk in self.blocks:
            hdn = blk(hdn, cond)
        F = self.out(hdn).view(B, 1, self.M)
        F = nn.functional.pad(F, (0, self.L - self.M))
        return c_skip * c + c_out * F, c_out


class Corrector3:
    def __init__(self, L=128, h_len=32, hidden=384, depth=3, M=64, seed=0, use_feat=True, use_s=True):
        torch.manual_seed(seed)
        self.L, self.h_len = L, h_len
        self.net = EDMNet3(L, h_len, hidden, depth, M, use_feat, use_s)
        self.ema = EDMNet3(L, h_len, hidden, depth, M, use_feat, use_s)
        self.ema.load_state_dict(self.net.state_dict())
        self.sigma_min = 0.005

    def n_params(self):
        return sum(p.numel() for p in self.net.parameters())

    def _g_train(self, w, b):
        s0 = b["s"] - cl.CTX_STAT - (b["k"] - 1) * w.L
        idx = s0[:, None] + np.arange(cl.CTX_STAT)[None]
        ctx = (w.x[b["i"][:, None], idx, 0] - b["mu"][:, :1]) / b["sd"][:, :1]
        return ctx_feats(ctx, self.net.dct.numpy(), self.net.s[0].numpy(), self.L)

    def fit(self, w, steps=12000, bs=256, lr=1e-3, p_drop=0.25, seed=0, ema_decay=0.999, s_floor=1e-3, verbose=True):
        rng = np.random.default_rng(seed)
        b = w.sample(4096, rng)
        rel = torch.from_numpy(b["chunk"] - b["hist"][:, -1:, :])
        s = self.net.to_coef(rel).std(0).clamp_min(s_floor)
        self.net.s.copy_(s); self.ema.s.copy_(s)
        opt = torch.optim.AdamW(self.net.parameters(), lr=lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=0.05)
        t0 = time.time()
        for it in range(steps):
            b = w.sample(bs, rng)
            g = torch.from_numpy(self._g_train(w, b))
            h = torch.from_numpy(b["hist"]); x0 = torch.from_numpy(b["chunk"])
            hl = h[:, -1, :]
            x0 = x0 - hl[:, None, :]; hrel = h - hl[:, None, :]
            sigma = torch.exp(-1.0 + 1.4 * torch.randn(bs))
            c0 = self.net.to_coef(x0)
            cn = c0 + sigma[:, None, None] * torch.randn_like(c0)
            mask = (torch.rand(bs) > p_drop).float()
            den, c_out = self.net.denoise3(cn, sigma, hrel, hl, mask, g)
            loss = (((den - c0) / c_out) ** 2).mean()
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
            opt.step(); sched.step()
            with torch.no_grad():
                d = min(ema_decay, (1 + it) / (10 + it))
                for pe, pn in zip(self.ema.parameters(), self.net.parameters()):
                    pe.mul_(d).add_(pn, alpha=1 - d)
            if verbose and (it % 2000 == 0 or it == steps - 1):
                print(f"  [edm3] it {it:6d} loss {loss.item():8.4f} ({time.time() - t0:.0f}s)")
        return self

    def state(self):
        return dict(net=self.net.state_dict(), ema=self.ema.state_dict())

    def load(self, st):
        self.net.load_state_dict(st["net"]); self.ema.load_state_dict(st["ema"]); return self

    def feats(self, ctx_cw):
        """ctx_cw [N,T,1] normalised by its own stats -> g [N,NB]."""
        return ctx_feats(ctx_cw[:, :, 0].astype(np.float64), self.ema.dct.numpy(), self.ema.s[0].numpy(), self.L)

    @torch.no_grad()
    def correct(self, x_flawed, hist, g, sigma0, noise_init=True, seed=0, n=20):
        gen = torch.Generator().manual_seed(seed)
        x = torch.from_numpy(np.ascontiguousarray(x_flawed, dtype=np.float32))
        h = torch.from_numpy(np.ascontiguousarray(hist[:, -self.h_len:, :], dtype=np.float32))
        hl = h[:, -1, :]
        x = x - hl[:, None, :]; hr = h - hl[:, None, :]
        gt = torch.from_numpy(np.ascontiguousarray(g, dtype=np.float32))
        B = x.shape[0]
        mask = torch.ones(B)

        def D(z, s):
            sg = torch.full((B,), float(s))
            den, _ = self.ema.denoise3(self.ema.to_coef(z), sg, hr, hl, mask, gt)
            return self.ema.from_coef(den)
        if noise_init:
            x = x + sigma0 * torch.randn(x.shape, generator=gen)
        smax, smin, rho = float(sigma0), float(self.sigma_min), 7.0
        smax = max(smax, smin * 1.001)
        i = np.arange(n)
        sig = list((smax ** (1 / rho) + i / max(n - 1, 1) * (smin ** (1 / rho) - smax ** (1 / rho))) ** rho) + [0.0]
        for j in range(n):
            s, sn = sig[j], sig[j + 1]
            d = (x - D(x, s)) / s
            xn = x + (sn - s) * d
            if sn > 0:
                d2 = (xn - D(xn, sn)) / sn
                xn = x + (sn - s) * 0.5 * (d + d2)
            x = xn
        return (x + hl[:, None, :]).numpy()


def to_cw(a):
    """[B,T,D] -> [B*D,T,1] (b-major), same ordering as confirm9.cw_correct."""
    B, T, D = a.shape
    return np.ascontiguousarray(a.transpose(0, 2, 1).reshape(B * D, T, 1))


def hook3(cor, ctx0, sched, g_override=None, noise_init=True):
    """closed_loop(correct=...) hook.  sched(k) -> sigma0.  g from ctx0 (the real context) unless g_override [B*D,NB] is given."""
    g = cor.feats(to_cw(ctx0)) if g_override is None else g_override

    def f(fl, hist, k):
        B, Lc, D = fl.shape
        o = cor.correct(to_cw(fl), to_cw(hist), g, sched(k), noise_init=noise_init, seed=7 + k)
        return o.reshape(B, D, Lc).transpose(0, 2, 1)
    return f


def const(s):
    return lambda k: s


def anneal(s_lo, s_hi, ramp):
    return lambda k: s_lo + (s_hi - s_lo) * min(1.0, k / ramp)
