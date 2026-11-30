"""
corrlib.py -- predictor/corrector experiment library (Panda-free core).

Everything the Panda notebook needs is defined here and tested on a stand-in predictor first.

Design
------
* Systems: batched RK4 generators for Lorenz-63 (rho=28), Rossler, Van der Pol, a quasi-periodic torus,
  and a stochastic double-well Langevin process.  (Lorenz rho=10 is NOT used: it is non-chaotic.)
* Protocol (mirrors the Panda rollout protocol): per-trajectory normalisation with the mean/std of the
  initial 512-sample context, chunks of L=128, closed-loop rollout over K chunks.
* Predictors ("flawed" generators): MSE-trained MLP, ridge-AR, kNN-analog (on-manifold by construction),
  plus an adapter slot for Panda.
* Correctors trained on REAL windows only (unpaired): conditional EDM denoiser D(x; sigma | history).
  Correction modes: tweedie (one-shot posterior mean), ode (probability-flow, Heun),
  sde (reverse SDE, Euler-Maruyama), plus SDEdit-style noised variants.
* Baselines: paired-MSE regression corrector (trained on predictor-error pairs), generator-only
  (sigma0 = sigma_max), idealised nearest-neighbour projection.
* Metrics: MAE, std ratio, nearest-neighbour distance to the attractor, MMD^2, spectral log-distance.
"""
import math
import time
import numpy as np
import torch
import torch.nn as nn
from scipy.spatial import cKDTree

# ------------------------------------------------------------------------------------------------
# 1. Systems
# ------------------------------------------------------------------------------------------------

def _lorenz(x, s=10.0, r=28.0, b=8.0 / 3.0):
    return np.stack([s * (x[:, 1] - x[:, 0]), x[:, 0] * (r - x[:, 2]) - x[:, 1], x[:, 0] * x[:, 1] - b * x[:, 2]], 1)


def _rossler(x, a=0.2, b=0.2, c=5.7):
    return np.stack([-x[:, 1] - x[:, 2], x[:, 0] + a * x[:, 1], b + x[:, 2] * (x[:, 0] - c)], 1)


def _thomas(x, b=0.18):
    return np.stack([np.sin(x[:, 1]) - b * x[:, 0], np.sin(x[:, 2]) - b * x[:, 1], np.sin(x[:, 0]) - b * x[:, 2]], 1)


def _halvorsen(x, a=1.89):
    X, Y, Z = x[:, 0], x[:, 1], x[:, 2]
    return np.stack([-a * X - 4 * Y - 4 * Z - Y ** 2, -a * Y - 4 * Z - 4 * X - Z ** 2, -a * Z - 4 * X - 4 * Y - X ** 2], 1)


def _vdp(x, mu=1.5):
    return np.stack([x[:, 1], mu * (1 - x[:, 0] ** 2) * x[:, 1] - x[:, 0]], 1)


def _rk4(f, x0, dt_sample, n_sample, burn_time, max_int_dt):
    sub = max(1, int(math.ceil(dt_sample / max_int_dt)))
    h = dt_sample / sub
    n_burn = int(math.ceil(burn_time / h))
    x = x0.astype(np.float64).copy()
    out = np.empty((x0.shape[0], n_sample, x0.shape[1]), np.float32)

    def step(x):
        k1 = f(x)
        k2 = f(x + 0.5 * h * k1)
        k3 = f(x + 0.5 * h * k2)
        k4 = f(x + h * k3)
        return x + h / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)

    for _ in range(n_burn):
        x = step(x)
    for t in range(n_sample):
        out[:, t] = x
        for _ in range(sub):
            x = step(x)
    return out


# name -> spec.  lam = largest Lyapunov exponent (per time unit) from the audit (0 / <0 if not chaotic)
SYSTEMS = {
    "lorenz63": dict(D=3, dt=0.01, lam=0.9056, kind="ode", f=_lorenz, max_int_dt=0.01, burn=30.0,
                     ic=lambda rng, B: rng.normal(0, 1, (B, 3)) * np.array([8.0, 8.0, 8.0]) + np.array([0, 0, 25.0])),
    "rossler": dict(D=3, dt=0.05, lam=0.0717, kind="ode", f=_rossler, max_int_dt=0.025, burn=300.0,
                    ic=lambda rng, B: rng.normal(0, 1, (B, 3)) * np.array([1.0, 1.0, 0.5]) + np.array([0, -2.0, 0.5])),
    "lorenz_r40": dict(D=3, dt=0.008, lam=1.143, kind="ode", f=lambda x: _lorenz(x, r=40.0), max_int_dt=0.01, burn=30.0,
                       ic=lambda rng, B: rng.normal(0, 1, (B, 3)) * np.array([10.0, 10.0, 10.0]) + np.array([0, 0, 40.0])),
    "lorenz_r60": dict(D=3, dt=0.0065, lam=1.415, kind="ode", f=lambda x: _lorenz(x, r=60.0), max_int_dt=0.01, burn=30.0,
                       ic=lambda rng, B: rng.normal(0, 1, (B, 3)) * np.array([12.0, 12.0, 12.0]) + np.array([0, 0, 60.0])),
    "thomas": dict(D=3, dt=0.5, lam=None, kind="ode", f=_thomas, max_int_dt=0.1, burn=300.0,
                   ic=lambda rng, B: rng.normal(0, 1, (B, 3)) * 1.0),
    "halvorsen": dict(D=3, dt=0.04, lam=None, kind="ode", f=_halvorsen, max_int_dt=0.01, burn=60.0,
                      ic=lambda rng, B: rng.normal(0, 1, (B, 3)) * 1.0 + np.array([-1.0, 0.0, 0.0])),
    "vdp": dict(D=2, dt=0.07, lam=-0.0, kind="ode", f=_vdp, max_int_dt=0.035, burn=100.0,
                ic=lambda rng, B: rng.normal(0, 1, (B, 2)) * 2.0),
    "torus": dict(D=3, dt=2 * math.pi / 100, lam=-0.0, kind="analytic"),
    "langevin2well": dict(D=1, dt=0.1, lam=None, kind="sde"),
}


def parse_system(name):
    """'lorenz63@0.02' -> ('lorenz63', 0.02)"""
    if "@" in name:
        base, dt = name.split("@")
        return base, float(dt)
    return name, SYSTEMS[name]["dt"]


def predictability_ratio(name, L=128):
    """r = lambda * L * dt : chunk length in Lyapunov times (None for non-chaotic / stochastic)."""
    base, dt = parse_system(name)
    lam = SYSTEMS[base]["lam"]
    if lam is None or lam <= 0:
        return None
    return lam * L * dt


def simulate(name, n_traj, n_steps, seed):
    """Return float32 array [n_traj, n_steps, D] of attractor-resident trajectories."""
    base, dt = parse_system(name)
    spec = SYSTEMS[base]
    rng = np.random.default_rng(seed)
    if spec["kind"] == "ode":
        good = []
        n_have = 0
        while n_have < n_traj:  # discard initial conditions outside the basin of attraction (e.g. Rossler escapes)
            x0 = spec["ic"](rng, max(n_traj - n_have, 8))
            with np.errstate(all="ignore"):
                out = _rk4(spec["f"], x0, dt, n_steps, spec["burn"], spec["max_int_dt"])
            ok = np.isfinite(out).all((1, 2)) & (np.abs(out).max((1, 2)) < 1e3)
            good.append(out[ok])
            n_have += int(ok.sum())
        return np.concatenate(good)[:n_traj]
    if spec["kind"] == "analytic":  # quasi-periodic 2-torus embedded in R^3
        w1, w2 = 1.0, 1.6180339887
        t = np.arange(n_steps)[None, :] * dt
        p1 = rng.uniform(0, 2 * np.pi, (n_traj, 1))
        p2 = rng.uniform(0, 2 * np.pi, (n_traj, 1))
        a, b = w1 * t + p1, w2 * t + p2
        x = np.sin(a) + 0.6 * np.sin(b)
        y = np.cos(a) + 0.6 * np.cos(b)
        z = np.sin(a + b)
        return np.stack([x, y, z], -1).astype(np.float32)
    if spec["kind"] == "sde":  # double-well Langevin dx=(x-x^3)dt+sigma dW, Euler-Maruyama substeps
        sigma = 0.6
        sub = 10
        h = dt / sub
        x = rng.normal(0, 1, (n_traj,)) * 0.8
        out = np.empty((n_traj, n_steps, 1), np.float32)
        for _ in range(int(30.0 / h)):
            x = x + (x - x ** 3) * h + sigma * math.sqrt(h) * rng.normal(size=n_traj)
        for t in range(n_steps):
            out[:, t, 0] = x
            for _ in range(sub):
                x = x + (x - x ** 3) * h + sigma * math.sqrt(h) * rng.normal(size=n_traj)
        return out
    raise ValueError(name)


# ------------------------------------------------------------------------------------------------
# 2. Windowing (protocol-faithful normalisation)
# ------------------------------------------------------------------------------------------------
CTX_STAT = 512  # normalisation statistics are computed on a 512-sample context, as in the Panda protocol


class Windows:
    """Random training windows from a bank of real trajectories.

    A sample at chunk index k (1..K) is: stats window [s0, s0+512), then (k-1) chunks, then the target chunk
    [s, s+L) with s = s0 + 512 + (k-1) L.  Everything is normalised per channel by the stats window.
    """

    def __init__(self, trajs, L=128, h_len=32, c_pred=128, K=6):
        self.x = trajs.astype(np.float64)
        self.N, self.T, self.D = self.x.shape
        self.L, self.h_len, self.c_pred, self.K = L, h_len, c_pred, K
        self.cs1 = np.concatenate([np.zeros((self.N, 1, self.D)), np.cumsum(self.x, 1)], 1)
        self.cs2 = np.concatenate([np.zeros((self.N, 1, self.D)), np.cumsum(self.x ** 2, 1)], 1)
        self.span_max = CTX_STAT + (K - 1) * L + L
        assert self.T >= self.span_max + 1, "trajectories too short"

    def stats(self, i, s0):
        """Vectorised: i, s0 int arrays [B] -> (mean, std) each [B, D] over the 512-sample stats window."""
        n = CTX_STAT
        m = (self.cs1[i, s0 + n] - self.cs1[i, s0]) / n
        v = (self.cs2[i, s0 + n] - self.cs2[i, s0]) / n - m ** 2
        sd = np.sqrt(np.maximum(v, 0.0))
        sd = np.where(sd < 1e-6, 1.0, sd)
        return m, sd

    def sample(self, B, rng, k_fixed=None, want_pred_ctx=False):
        L, h = self.L, self.h_len
        k = np.full(B, k_fixed) if k_fixed else rng.integers(1, self.K + 1, B)
        s0 = (rng.random(B) * (self.T - self.span_max)).astype(int)
        i = rng.integers(0, self.N, B)
        s = s0 + CTX_STAT + (k - 1) * L
        mu, sd = self.stats(i, s0)
        idx_c = s[:, None] + np.arange(L)[None, :]
        idx_h = s[:, None] - h + np.arange(h)[None, :]
        chunk = (self.x[i[:, None], idx_c] - mu[:, None]) / sd[:, None]
        hist = (self.x[i[:, None], idx_h] - mu[:, None]) / sd[:, None]
        out = dict(chunk=chunk.astype(np.float32), hist=hist.astype(np.float32), k=k, i=i, s=s, mu=mu, sd=sd)
        if want_pred_ctx:
            idx_p = s[:, None] - self.c_pred + np.arange(self.c_pred)[None, :]
            out["pctx"] = ((self.x[i[:, None], idx_p] - mu[:, None]) / sd[:, None]).astype(np.float32)
        return out


def make_test_set(trajs, K=6, L=128, ctx=CTX_STAT):
    """First `ctx` samples = real context; next K*L = ground truth.  Normalised by the context stats."""
    x = trajs[:, : ctx + K * L].astype(np.float64)
    mu = x[:, :ctx].mean(1, keepdims=True)
    sd = x[:, :ctx].std(1, keepdims=True)
    sd = np.where(sd < 1e-6, 1.0, sd)
    xn = ((x - mu) / sd).astype(np.float32)
    return xn[:, :ctx], xn[:, ctx:]


# ------------------------------------------------------------------------------------------------
# 3. Predictors (the "flawed" generators the corrector is applied to)
# ------------------------------------------------------------------------------------------------

class _MLP(nn.Module):
    def __init__(self, din, dout, hidden, depth, act=nn.GELU):
        super().__init__()
        layers, d = [], din
        for _ in range(depth):
            layers += [nn.Linear(d, hidden), act()]
            d = hidden
        layers += [nn.Linear(d, dout)]
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x)


class MLPForecaster:
    """MSE-trained chunk forecaster:  last c_pred samples -> next L samples (residual on last value)."""

    name = "mlp"

    def __init__(self, D, L=128, c_pred=128, hidden=512, depth=2, seed=0):
        torch.manual_seed(seed)
        self.D, self.L, self.c = D, L, c_pred
        self.net = _MLP(c_pred * D + D, L * D, hidden, depth)

    def _fwd(self, ctx):  # ctx [B, c, D]
        last = ctx[:, -1:, :]
        z = torch.cat([(ctx - last).flatten(1), last[:, 0, :]], 1)
        return self.net(z).view(-1, self.L, self.D) + last

    def fit(self, windows, steps=5000, bs=256, lr=1e-3, seed=0, verbose=False):
        rng = np.random.default_rng(seed)
        opt = torch.optim.Adam(self.net.parameters(), lr=lr)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=lr * 0.05)
        for it in range(steps):
            b = windows.sample(bs, rng, k_fixed=1, want_pred_ctx=True)
            ctx = torch.from_numpy(b["pctx"])
            y = torch.from_numpy(b["chunk"])
            loss = ((self._fwd(ctx) - y) ** 2).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            if verbose and it % 1000 == 0:
                print(f"  [mlp] it {it} loss {loss.item():.4f}")
        return self

    @torch.no_grad()
    def predict_batch(self, ctx):  # ctx [B, T>=c, D] numpy
        c = torch.from_numpy(np.ascontiguousarray(ctx[:, -self.c:, :], dtype=np.float32))
        return self._fwd(c).numpy()


class RidgeForecaster:
    name = "ridge"

    def __init__(self, D, L=128, c_pred=128, lam=1e-2):
        self.D, self.L, self.c, self.lam = D, L, c_pred, lam

    def _feat(self, ctx):
        last = ctx[:, -1:, :]
        return np.concatenate([(ctx - last).reshape(len(ctx), -1), last[:, 0, :], np.ones((len(ctx), 1))], 1)

    def fit(self, windows, n=40000, seed=0, **kw):
        rng = np.random.default_rng(seed)
        b = windows.sample(n, rng, k_fixed=1, want_pred_ctx=True)
        X = self._feat(b["pctx"].astype(np.float64))
        Y = (b["chunk"] - b["pctx"][:, -1:, :]).reshape(n, -1).astype(np.float64)
        A = X.T @ X + self.lam * n * np.eye(X.shape[1])
        self.W = np.linalg.solve(A, X.T @ Y)
        return self

    def predict_batch(self, ctx):
        ctx = ctx[:, -self.c:, :].astype(np.float64)
        y = (self._feat(ctx) @ self.W).reshape(len(ctx), self.L, self.D) + ctx[:, -1:, :]
        return y.astype(np.float32)


class KNNAnalog:
    """Method of analogues: copy the continuation of the nearest real history (on-manifold by construction)."""
    name = "knn"

    def __init__(self, D, L=128, key_len=32, n_lib=60000):
        self.D, self.L, self.key_len, self.n_lib = D, L, key_len, n_lib

    def fit(self, windows, seed=0, **kw):
        rng = np.random.default_rng(seed)
        b = windows.sample(self.n_lib, rng, k_fixed=1, want_pred_ctx=True)
        keys = b["pctx"][:, -self.key_len:, :].reshape(self.n_lib, -1)
        self.tree = cKDTree(keys)
        self.vals = b["chunk"]
        return self

    def predict_batch(self, ctx):
        q = ctx[:, -self.key_len:, :].reshape(len(ctx), -1)
        _, j = self.tree.query(q, k=1)
        return self.vals[j].copy()


# ------------------------------------------------------------------------------------------------
# 4. Corrector: conditional EDM denoiser trained on real windows only
# ------------------------------------------------------------------------------------------------

def _fourier_emb(c, dim=16):
    freqs = torch.exp(torch.linspace(0, math.log(30.0), dim // 2))
    a = c[:, None] * freqs[None, :] * 2 * math.pi
    return torch.cat([torch.sin(a), torch.cos(a)], 1)


def _dct_matrix(L):
    from scipy.fft import dct
    return dct(np.eye(L), axis=0, norm="ortho").astype(np.float32)  # coeffs = C @ x


class _Block(nn.Module):
    def __init__(self, h, cond_dim):
        super().__init__()
        self.ln = nn.LayerNorm(h)
        self.fc1 = nn.Linear(h, h)
        self.fc2 = nn.Linear(h, h)
        self.film = nn.Linear(cond_dim, 2 * h)

    def forward(self, x, cond):
        g, b = self.film(cond).chunk(2, -1)
        y = self.ln(x) * (1 + g) + b
        return x + self.fc2(nn.functional.silu(self.fc1(y)))


class LoRALinear(nn.Module):
    """Frozen base linear + trainable low-rank update (zero-initialised, so it starts as the identity change)."""

    def __init__(self, base, r=8):
        super().__init__()
        self.base = base
        self.A = nn.Parameter(torch.randn(r, base.in_features) * 0.01)
        self.B = nn.Parameter(torch.zeros(base.out_features, r))

    def forward(self, x):
        return self.base(x) + (x @ self.A.t()) @ self.B.t()


class EDMNet(nn.Module):
    """Diagonal-EDM denoiser in an orthonormal DCT basis.

    * isotropic noise stays isotropic under the orthonormal DCT, so EDM theory is unchanged;
    * per-coefficient prior std s_j (measured on real data) gives a Wiener-like skip path, so the network only has to learn
      the nonlinear part and only for the first M low-frequency coefficients per channel;
    * history / noise level / system id enter through FiLM-modulated residual blocks.
    """

    def __init__(self, L, D, h_len, hidden=384, n_blocks=3, M=64, n_sys=1, sys_dim=8):
        super().__init__()
        self.L, self.D, self.h_len, self.M, self.n_sys = L, D, h_len, min(M, L), n_sys
        self.register_buffer("dct", torch.from_numpy(_dct_matrix(L)))
        self.register_buffer("s", torch.ones(D, L) if n_sys == 1 else torch.ones(n_sys, D, L))
        self.sys_emb = nn.Embedding(n_sys, sys_dim) if n_sys > 1 else None
        cond_dim = 16 + (sys_dim if n_sys > 1 else 0)
        din = D * self.M + h_len * D + D
        self.inp = nn.Linear(din, hidden)
        self.blocks = nn.ModuleList([_Block(hidden, cond_dim) for _ in range(n_blocks)])
        self.out = nn.Linear(hidden, D * self.M)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def s_for(self, sys_id, B):
        """Per-(channel, coefficient) prior std, [B or 1, D, L]; per-system when n_sys > 1."""
        if self.s.dim() == 2:
            return self.s[None]
        if sys_id is None:
            return self.s[0:1]
        return self.s[sys_id]

    def to_coef(self, x):  # [B,L,D] -> [B,D,L]
        return torch.einsum("kl,bld->bdk", self.dct, x)

    def from_coef(self, c):  # [B,D,L] -> [B,L,D]
        return torch.einsum("kl,bdk->bld", self.dct, c)

    def denoise_coef(self, c, sigma, hist_rel, h_last, mask, sys_id=None):
        """c [B,D,L] noisy coefficients -> denoised coefficients [B,D,L]."""
        B = c.shape[0]
        sg = sigma[:, None, None]
        S = self.s_for(sys_id, B)
        s2, g2 = S ** 2, sg ** 2
        c_skip = s2 / (g2 + s2)
        c_out = sg * S / torch.sqrt(g2 + s2)
        c_in = 1.0 / torch.sqrt(g2 + s2)
        z = (c_in * c)[:, :, : self.M].reshape(B, -1)
        feats = torch.cat([z, (hist_rel * mask[:, None, None]).flatten(1), h_last], 1)
        cond = _fourier_emb(torch.log(sigma) / 4.0)
        if self.sys_emb is not None:
            cond = torch.cat([cond, self.sys_emb(sys_id)], 1)
        hdn = self.inp(feats)
        for blk in self.blocks:
            hdn = blk(hdn, cond)
        F = self.out(hdn).view(B, self.D, self.M)
        F = nn.functional.pad(F, (0, self.L - self.M))
        return c_skip * c + c_out * F, c_out

    def forward(self, x, sigma, hist_rel, h_last, mask, sys_id=None):
        c = self.to_coef(x)
        den, _ = self.denoise_coef(c, sigma, hist_rel, h_last, mask, sys_id)
        return self.from_coef(den)


class EDMCorrector:
    """Likelihood-based corrector.  Trained on REAL windows only; never sees a predictor's output."""

    def __init__(self, L, D, h_len=32, hidden=384, depth=3, M=64, n_sys=1, seed=0, cond="full"):
        # cond: 'full' (history + anchor h_last), 'nohist' (anchor only; history never used), 'uncond' (absolute chunk, no
        # conditioning at all: a plain prior over chunks, i.e. pure manifold repair)
        torch.manual_seed(seed)
        self.cond = cond
        self.L, self.D, self.h_len, self.n_sys = L, D, h_len, n_sys
        self.net = EDMNet(L, D, h_len, hidden, depth, M, n_sys)
        self.ema = EDMNet(L, D, h_len, hidden, depth, M, n_sys)
        self.ema.load_state_dict(self.net.state_dict())
        self.sigma_min = 0.005

    def n_params(self):
        return sum(p.numel() for p in self.net.parameters())

    # --- training -------------------------------------------------------------------------------
    def fit(self, windows_by_sys, steps=12000, bs=256, lr=1e-3, p_drop=0.25, seed=0, verbose=False, ema_decay=0.999,
            s_floor=1e-3):
        """windows_by_sys: Windows or list of Windows (one per system id)."""
        if not isinstance(windows_by_sys, (list, tuple)):
            windows_by_sys = [windows_by_sys]
        rng = np.random.default_rng(seed)
        # per-(channel, coefficient) prior std from real chunks (per system when pooled -> use the pooled std)
        cs = []
        for w in windows_by_sys:
            b = w.sample(4096, rng)
            rel = torch.from_numpy(b["chunk"] - (0.0 if self.cond == "uncond" else b["hist"][:, -1:, :]))
            cs.append(self.net.to_coef(rel))
        if self.n_sys > 1:
            s = torch.stack([c.std(0).clamp_min(s_floor) for c in cs])
        else:
            s = torch.cat(cs).std(0).clamp_min(s_floor)
        self.net.s.copy_(s)
        self.ema.s.copy_(s)
        opt = torch.optim.AdamW(self.net.parameters(), lr=lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=0.05)
        t0 = time.time()
        for it in range(steps):
            if len(windows_by_sys) > 1:
                sid = rng.integers(0, len(windows_by_sys), bs)
            else:
                sid = np.zeros(bs, int)
            chunk, hist, sids = [], [], []
            for j, w in enumerate(windows_by_sys):
                m = int((sid == j).sum())
                if m:
                    b = w.sample(m, rng)
                    chunk.append(b["chunk"]); hist.append(b["hist"]); sids.append(np.full(m, j))
            chunk = np.concatenate(chunk); hist = np.concatenate(hist); sids = np.concatenate(sids)
            x0 = torch.from_numpy(chunk)
            h = torch.from_numpy(hist)
            h_last = h[:, -1, :]
            x0 = x0 - h_last[:, None, :]
            hrel = h - h_last[:, None, :]
            if self.cond == "uncond":
                x0 = x0 + h_last[:, None, :]
                hrel = torch.zeros_like(hrel); h_last = torch.zeros_like(h_last)
            sigma = torch.exp(-1.0 + 1.4 * torch.randn(bs))
            c0 = self.net.to_coef(x0)
            cn = c0 + sigma[:, None, None] * torch.randn_like(c0)
            mask = (torch.rand(bs) > p_drop).float()
            if self.cond != "full":
                mask = torch.zeros(bs)
            sys_id = torch.from_numpy(sids).long() if self.n_sys > 1 else None
            den, c_out = self.net.denoise_coef(cn, sigma, hrel, h_last, mask, sys_id)
            loss = (((den - c0) / c_out) ** 2).mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
            opt.step()
            sched.step()
            with torch.no_grad():
                d = min(ema_decay, (1 + it) / (10 + it))
                for pe, pn in zip(self.ema.parameters(), self.net.parameters()):
                    pe.mul_(d).add_(pn, alpha=1 - d)
            if verbose and (it % 2000 == 0 or it == steps - 1):
                print(f"  [edm] it {it:6d} loss {loss.item():8.4f}  ({time.time() - t0:.0f}s)")
        return self

    def extend_with_new_system(self, windows, steps=1500, lr=3e-3, bs=256, seed=0, p_drop=0.25, s_floor=1e-3, train="emb"):
        """Few-shot adaptation: return a NEW corrector with n_sys+1 systems. The backbone is frozen; only the new
        system's embedding row (init = mean of existing rows) is trained; its prior std s is estimated from `windows`.
        steps=0 gives the zero-shot variant (mean embedding, mean s)."""
        import copy
        rng = np.random.default_rng(seed)
        new = copy.deepcopy(self)
        n0 = self.n_sys
        emb = self.ema.sys_emb.weight.detach()
        row = emb.mean(0, keepdim=True)
        for net in (new.net, new.ema):
            net.sys_emb = nn.Embedding(n0 + 1, emb.shape[1])
            net.sys_emb.weight.data = torch.cat([emb, row], 0).clone()
            net.n_sys = n0 + 1
        s_old = self.ema.s
        s_mean = s_old.mean(0, keepdim=True)
        if steps > 0:
            b = windows.sample(4096, rng)
            rel = torch.from_numpy(b["chunk"] - b["hist"][:, -1:, :])
            s_new = new.net.to_coef(rel).std(0).clamp_min(s_floor)[None]
        else:
            s_new = s_mean
        for net in (new.net, new.ema):
            net.s = torch.cat([s_old, s_new], 0).clone()
        new.n_sys = n0 + 1
        if steps == 0:
            return new
        for p in new.net.parameters():
            p.requires_grad_(False)
        W = new.net.sys_emb.weight
        W.requires_grad_(True)
        params = [W]
        if train == "film":      # embedding + all FiLM layers (per-block scale/shift generators)
            for blk in new.net.blocks:
                for p in blk.film.parameters():
                    p.requires_grad_(True); params.append(p)
        elif train == "lora":    # embedding + rank-8 updates on every block's fc1/fc2
            for nt in (new.net, new.ema):
                for blk in nt.blocks:
                    blk.fc1 = LoRALinear(blk.fc1); blk.fc2 = LoRALinear(blk.fc2)
            for blk in new.net.blocks:
                for lin in (blk.fc1, blk.fc2):
                    for p in (lin.A, lin.B):
                        p.requires_grad_(True); params.append(p)
        elif train == "full":
            for p in new.net.parameters():
                p.requires_grad_(True)
            params = list(new.net.parameters())
        opt = torch.optim.Adam(params, lr=lr)
        sid_new = n0
        for it in range(steps):
            b = windows.sample(bs, rng)
            h = torch.from_numpy(b["hist"]); x0 = torch.from_numpy(b["chunk"])
            h_last = h[:, -1, :]
            x0 = x0 - h_last[:, None, :]; hrel = h - h_last[:, None, :]
            sigma = torch.exp(-1.0 + 1.4 * torch.randn(bs))
            c0 = new.net.to_coef(x0)
            cn = c0 + sigma[:, None, None] * torch.randn_like(c0)
            mask = (torch.rand(bs) > p_drop).float()
            sid = torch.full((bs,), sid_new, dtype=torch.long)
            den, c_out = new.net.denoise_coef(cn, sigma, hrel, h_last, mask, sid)
            loss = (((den - c0) / c_out) ** 2).mean()
            opt.zero_grad(); loss.backward()
            W.grad[:sid_new] = 0.0
            if train != "emb":
                torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step()
        if train == "emb":
            new.ema.sys_emb.weight.data = new.net.sys_emb.weight.data.clone()
        else:
            new.ema.load_state_dict(new.net.state_dict())
        return new

    # --- denoiser and samplers ----------------------------------------------------------------
    @torch.no_grad()
    def D_theta(self, x_rel, sigma, hist_rel, h_last, use_hist=True, sys_id=None):
        B = x_rel.shape[0]
        sig = torch.full((B,), float(sigma)) if not torch.is_tensor(sigma) else sigma
        mask = torch.full((B,), 1.0 if (use_hist and self.cond == "full") else 0.0)
        sid = None
        if self.n_sys > 1:
            sid = torch.full((B,), int(sys_id or 0), dtype=torch.long)
        return self.ema(x_rel, sig, hist_rel, h_last, mask, sid)

    def _prep(self, x_flawed, hist):
        x = torch.from_numpy(np.ascontiguousarray(x_flawed, dtype=np.float32))
        h = torch.from_numpy(np.ascontiguousarray(hist[:, -self.h_len:, :], dtype=np.float32))
        h_last = h[:, -1, :]
        if self.cond == "uncond":
            z = torch.zeros_like(h_last)
            return x, torch.zeros_like(h), z
        return x - h_last[:, None, :], h - h_last[:, None, :], h_last

    @torch.no_grad()
    def correct(self, x_flawed, hist, mode="sde", sigma0=0.5, n_steps=None, noise_init=False, use_hist=True,
                sys_id=0, seed=0, sigma_stop=0.05):
        """Return corrected chunk in absolute normalised units.

        mode:  'tweedie' : x <- D(x_flawed; sigma0)                   (one-shot posterior mean)
               'ode'     : probability-flow ODE (Heun) from sigma0 -> sigma_min, started at the flawed chunk
               'sde'     : reverse SDE (Euler-Maruyama) from sigma0 -> sigma_min, started at the flawed chunk
        noise_init=True adds N(0, sigma0^2) to the flawed chunk first (SDEdit-style) for ode / sde.
        """
        g = torch.Generator().manual_seed(seed)
        x, hr, hl = self._prep(x_flawed, hist)
        if mode == "wiener":  # Gaussian-prior shrinkage only (no network): linear baseline
            c = self.ema.to_coef(x)
            s2 = self.ema.s_for(torch.full((len(x),), int(sys_id or 0), dtype=torch.long) if self.n_sys > 1 else None, len(x)) ** 2
            out = self.ema.from_coef(s2 / (sigma0 ** 2 + s2) * c)
            return (out + hl[:, None, :]).numpy()
        if mode == "tweedie":
            out = self.D_theta(x, sigma0, hr, hl, use_hist, sys_id)
            return (out + hl[:, None, :]).numpy()
        if noise_init:
            x = x + sigma0 * torch.randn(x.shape, generator=g)
        n = n_steps or (20 if mode == "ode" else 48)
        sig = self._karras(sigma0, n)
        if mode == "ode":
            for i in range(n):
                s, sn = sig[i], sig[i + 1]
                d = (x - self.D_theta(x, s, hr, hl, use_hist, sys_id)) / s
                xn = x + (sn - s) * d
                if sn > 0:
                    d2 = (xn - self.D_theta(xn, sn, hr, hl, use_hist, sys_id)) / sn
                    xn = x + (sn - s) * 0.5 * (d + d2)
                x = xn
            return (x + hl[:, None, :]).numpy()
        if mode == "sde":
            # reverse SDE (Euler-Maruyama in sigma^2) while sigma > sigma_stop; below it a deterministic Heun step, so that no fresh
            # noise is injected at the finest scales (it cannot be removed again and shows up as roughness).
            for i in range(n):
                s, sn = sig[i], sig[i + 1]
                den = self.D_theta(x, s, hr, hl, use_hist, sys_id)
                if s > sigma_stop and sn > 0:
                    score = (den - x) / (s ** 2)
                    dvar = s ** 2 - sn ** 2
                    x = x + dvar * score + math.sqrt(dvar) * torch.randn(x.shape, generator=g)
                else:
                    d = (x - den) / s
                    xn = x + (sn - s) * d
                    if sn > 0:
                        d2 = (xn - self.D_theta(xn, sn, hr, hl, use_hist, sys_id)) / sn
                        xn = x + (sn - s) * 0.5 * (d + d2)
                    x = xn
            return (x + hl[:, None, :]).numpy()
        raise ValueError(mode)

    def posterior_samples(self, hist, n_samples=24, sigma_start=8.0, mode="ode", sys_id=0, seed=0):
        """n_samples independent draws from the learned p(chunk | history): reverse process from pure noise at sigma_start.
        Returns [N, B, L, D].  (sigma_start must lie inside the trained noise range.)"""
        B = len(hist)
        rep = np.tile(hist, (n_samples, 1, 1))
        x0 = np.zeros((n_samples * B, self.L, self.D), np.float32)
        out = self.correct(x0, rep, mode=mode, sigma0=sigma_start, noise_init=True, sys_id=sys_id, seed=seed)
        return out.reshape(n_samples, B, self.L, self.D)

    def _karras(self, s0, n, rho=7.0):
        smax, smin = float(s0), float(self.sigma_min)
        if smax <= smin:
            smax = smin * 1.001
        i = np.arange(n)
        s = (smax ** (1 / rho) + i / max(n - 1, 1) * (smin ** (1 / rho) - smax ** (1 / rho))) ** rho
        return list(map(float, s)) + [0.0]

    @torch.no_grad()
    def lowpass(self, x_flawed, hist, m):
        """Linear baseline: keep the first m DCT coefficients (per channel) of the chunk relative to its start."""
        x, hr, hl = self._prep(x_flawed, hist)
        c = self.ema.to_coef(x)
        c[:, :, m:] = 0.0
        return (self.ema.from_coef(c) + hl[:, None, :]).numpy()

    @torch.no_grad()
    def gate_score(self, x_flawed, hist, sigma_probe=0.15, use_hist=True, sys_id=0):
        """Denoising residual ||x - D(x; sigma_p)||^2 / (sigma_p^2 * dim): large when x is off the data manifold."""
        x, hr, hl = self._prep(x_flawed, hist)
        den = self.D_theta(x, sigma_probe, hr, hl, use_hist, sys_id)
        return (((x - den) ** 2).mean(dim=(1, 2)) / sigma_probe ** 2).numpy()


class PairedRegressionCorrector:
    """Baseline: learn x_true from (x_flawed, history) by MSE on predictor-error pairs (UEC-STD / delta-adapter style).
    Residual parametrisation with a zero-initialised output layer (starts as the identity), weight decay, and early stopping
    on held-out rollouts, so that it can never be worse than doing nothing by construction of the start point."""

    def __init__(self, L, D, h_len=32, hidden=192, depth=2, seed=0):
        torch.manual_seed(seed)
        self.L, self.D, self.h_len = L, D, h_len
        self.net = _MLP(L * D + h_len * D + D, L * D, hidden, depth, act=nn.SiLU)
        nn.init.zeros_(self.net.net[-1].weight)
        nn.init.zeros_(self.net.net[-1].bias)

    def _prep(self, x_flawed, hist):
        x = torch.from_numpy(np.ascontiguousarray(x_flawed, dtype=np.float32))
        h = torch.from_numpy(np.ascontiguousarray(hist[:, -self.h_len:, :], dtype=np.float32))
        hl = h[:, -1, :]
        return x - hl[:, None, :], h - hl[:, None, :], hl

    def _pred(self, xr, hr, hl):
        z = torch.cat([xr.flatten(1), hr.flatten(1), hl], 1)
        return xr + self.net(z).view(-1, self.L, self.D)

    def fit(self, flawed, hist, true, groups=None, steps=3000, bs=128, lr=1e-3, seed=0, wd=1e-2, holdout=0.2, patience=15):
        rng = np.random.default_rng(seed)
        xr, hr, hl = self._prep(flawed, hist)
        yr = torch.from_numpy(np.ascontiguousarray(true, dtype=np.float32)) - hl[:, None, :]
        n = len(xr)
        groups = np.arange(n) if groups is None else np.asarray(groups)
        ug = np.unique(groups)
        vg = rng.choice(ug, max(1, int(holdout * len(ug))), replace=False)
        va = np.where(np.isin(groups, vg))[0]
        tr = np.where(~np.isin(groups, vg))[0]
        opt = torch.optim.AdamW(self.net.parameters(), lr=lr, weight_decay=wd)
        best, best_state, bad = float("inf"), {k: v.clone() for k, v in self.net.state_dict().items()}, 0
        for it in range(steps):
            idx = torch.from_numpy(rng.choice(tr, min(bs, len(tr))))
            loss = ((self._pred(xr[idx], hr[idx], hl[idx]) - yr[idx]) ** 2).mean()
            opt.zero_grad(); loss.backward(); opt.step()
            if it % 50 == 49:
                with torch.no_grad():
                    vl = float(((self._pred(xr[va], hr[va], hl[va]) - yr[va]) ** 2).mean())
                if vl < best - 1e-6:
                    best, bad = vl, 0
                    best_state = {k: v.clone() for k, v in self.net.state_dict().items()}
                else:
                    bad += 1
                    if bad >= patience:
                        break
        self.net.load_state_dict(best_state)
        self.val_loss = best
        return self

    @torch.no_grad()
    def correct(self, x_flawed, hist, **kw):
        xr, hr, hl = self._prep(x_flawed, hist)
        return (self._pred(xr, hr, hl) + hl[:, None, :]).numpy()


class OraclePredictor:
    """Perfect predictor (the true next chunk) -- for do-no-harm tests.  Valid only inside closed_loop on the test set."""
    name = "truth"

    def __init__(self, fut, L=128, ctx_len=CTX_STAT):
        self.fut, self.L, self.ctx_len = fut, L, ctx_len

    def predict_batch(self, ctx):
        k = (ctx.shape[1] - self.ctx_len) // self.L
        return self.fut[:, k * self.L:(k + 1) * self.L].copy()


# ------------------------------------------------------------------------------------------------
# 5. Reference geometry + metrics
# ------------------------------------------------------------------------------------------------

def state_vectors(x, D, m=3, tau=4):
    """x [N,T,D] -> [N,T',d].  Multichannel systems use the observed state; scalar systems use a delay embedding."""
    if D > 1:
        return x
    T = x.shape[1]
    span = (m - 1) * tau
    return np.concatenate([x[:, i * tau: T - span + i * tau, :] for i in range(m)], -1)


class Reference:
    """Held-out real trajectories -> attractor cloud (kd-tree) + calibration statistics.

    `trajs_tree` builds the attractor sample; `trajs_cal` (disjoint) calibrates what a REAL independent chunk looks
    like (NN distance, std, spectrum), so that ratios are 1.0 for real data.
    """

    def __init__(self, trajs_tree, trajs_cal, L=128, K=6, max_pts=80000, seed=0):
        rng = np.random.default_rng(seed)
        ctx, fut = make_test_set(trajs_tree, K=K, L=L)
        full = np.concatenate([ctx, fut], 1)  # normalised by context stats
        self.D = full.shape[-1]
        sv = state_vectors(full, self.D)
        pts = sv.reshape(-1, sv.shape[-1])
        if len(pts) > max_pts:
            pts = pts[rng.choice(len(pts), max_pts, replace=False)]
        self.pts = pts
        self.tree = cKDTree(pts)
        cctx, cfut = make_test_set(trajs_cal, K=K, L=L)
        ch = cfut.reshape(len(cfut), K, L, self.D)
        self.std_ref = float(np.mean(ch.std(2)))
        d_real = []
        for k in range(K):
            sv_k = state_vectors(ch[:, k], self.D)
            d, _ = self.tree.query(sv_k.reshape(-1, sv_k.shape[-1]), k=1)
            d_real.append(d.reshape(len(ch), -1).mean(1))
        self.nnd_real_per_chunk = np.stack(d_real)           # [K, n_cal]
        self.nnd_ref = float(np.mean(d_real))
        self.logspec_ref = self._logspec(ch.reshape(-1, L, self.D))
        sub = pts[rng.choice(len(pts), min(1500, len(pts)), replace=False)]
        dd = np.sqrt(((sub[:, None, :] - sub[None, :, :]) ** 2).sum(-1))
        self.bw = float(np.median(dd[dd > 0]))
        self.sub_ref = pts[rng.choice(len(pts), min(3000, len(pts)), replace=False)]
        self.cal_chunks = ch  # [n_cal, K, L, D] real chunks (for gate calibration etc.)
        self.cal_full = np.concatenate([cctx, cfut], 1)  # normalised [n_cal, 512+K*L, D]
        self.L, self.K = L, K

    def real_chunk_with_hist(self, k, h_len=32):
        """Real calibration chunk k (0-based) and its REAL preceding history."""
        s = CTX_STAT + k * self.L
        return self.cal_full[:, s:s + self.L], self.cal_full[:, s - h_len:s]

    @staticmethod
    def _logspec(chunks, n_bands=14):
        """Band-averaged log power spectrum (log-spaced bands, per channel) -> [n_bands, D].
        Normalised by total power; floor avoids the numerical noise floor dominating the distance."""
        L = chunks.shape[1]
        w = np.hanning(L)[None, :, None]
        P = (np.abs(np.fft.rfft((chunks - chunks.mean(1, keepdims=True)) * w, axis=1)) ** 2).mean(0)  # [F, D]
        P = P / (P.sum(0, keepdims=True) + 1e-12)
        edges = np.unique(np.round(np.geomspace(1, P.shape[0], n_bands + 1)).astype(int))
        bands = [P[a:b].mean(0) if b > a else P[a:a + 1].mean(0) for a, b in zip(edges[:-1], edges[1:])]
        return np.log(np.stack(bands) + 1e-7)

    def nnd(self, chunk):
        """chunk [B,L,D] -> per-trajectory mean NN distance to the attractor, ratio to real-chunk level."""
        sv = state_vectors(chunk, self.D)
        d, _ = self.tree.query(sv.reshape(-1, sv.shape[-1]), k=1)
        return d.reshape(len(chunk), -1).mean(1) / self.nnd_ref

    def std_ratio(self, chunk):
        return chunk.std(1).mean(-1) / self.std_ref

    def mmd2(self, chunk, n_max=1500, seed=0):
        sv = state_vectors(chunk, self.D)
        X = sv.reshape(-1, sv.shape[-1])
        r = np.random.default_rng(seed)
        if len(X) > n_max:
            X = X[r.choice(len(X), n_max, replace=False)]
        Y = self.sub_ref
        return _mmd2_unbiased(X, Y)

    def spec_lsd(self, chunk):
        ls = self._logspec(chunk)
        return float(np.sqrt(((ls - self.logspec_ref) ** 2).mean()))


def _rbf(A, B, bws):
    d2 = np.maximum((A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None, :] - 2 * A @ B.T, 0)
    return sum(np.exp(-d2 / (2 * b ** 2)) for b in bws) / len(bws)


MMD_BWS = (0.1, 0.3, 1.0)  # absolute bandwidths in normalised units (systems are unit-variance normalised)


def _mmd2_unbiased(X, Y, bws=MMD_BWS):
    n, m = len(X), len(Y)
    Kxx, Kyy, Kxy = _rbf(X, X, bws), _rbf(Y, Y, bws), _rbf(X, Y, bws)
    return float((Kxx.sum() - np.trace(Kxx)) / (n * (n - 1)) + (Kyy.sum() - np.trace(Kyy)) / (m * (m - 1)) - 2 * Kxy.mean())


def chunk_metrics(ref, roll, truth, K, L):
    """roll/truth [B,K*L,D] -> dict of per-chunk arrays.  Per-trajectory metrics have shape [K,B]."""
    B = roll.shape[0]
    out = dict(mae=np.zeros((K, B)), nnd=np.zeros((K, B)), std=np.zeros((K, B)), mmd=np.zeros(K), lsd=np.zeros(K))
    for k in range(K):
        r, t = roll[:, k * L:(k + 1) * L], truth[:, k * L:(k + 1) * L]
        out["mae"][k] = np.abs(r - t).mean((1, 2))
        out["nnd"][k] = ref.nnd(r)
        out["std"][k] = ref.std_ratio(r)
        out["mmd"][k] = ref.mmd2(r, seed=k)
        out["lsd"][k] = ref.spec_lsd(r)
    return out


# ------------------------------------------------------------------------------------------------
# 6. Closed-loop rollout
# ------------------------------------------------------------------------------------------------

def closed_loop(predict_batch, ctx0, K, L, correct=None, h_len=32, return_flawed=False, gate=None):
    """Autoregressive rollout.  predict_batch(ctx[B,T,D]) -> flawed chunk [B,L,D]  (absolute normalised units).
    correct(flawed, hist, k) -> corrected chunk;  gate(flawed, hist, k) -> bool mask [B] (True = apply correction)."""
    traj = ctx0.copy()
    flawed_all, applied = [], []
    for k in range(K):
        fl = predict_batch(traj)
        hist = traj[:, -h_len:, :]
        if correct is None:
            ch = fl
            ap = np.zeros(len(fl), bool)
        else:
            cor = correct(fl, hist, k)
            if gate is None:
                ch, ap = cor, np.ones(len(fl), bool)
            else:
                ap = gate(fl, hist, k)
                ch = np.where(ap[:, None, None], cor, fl)
        flawed_all.append(fl)
        applied.append(ap)
        ch = np.clip(np.nan_to_num(ch.astype(np.float32), nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)
        traj = np.concatenate([traj, ch], 1)
    roll = traj[:, ctx0.shape[1]:]
    if return_flawed:
        return roll, np.concatenate(flawed_all, 1), np.stack(applied, 0)
    return roll


def oracle_chunks(predict_batch, ctx0, truth, K, L):
    """Teacher-forced chunk predictions: context = real history (no self-conditioning)."""
    full = np.concatenate([ctx0, truth], 1)
    outs = []
    c = ctx0.shape[1]
    for k in range(K):
        outs.append(predict_batch(full[:, : c + k * L]))
    return np.concatenate(outs, 1)


def nn_projection(ref, chunk):
    """Idealised likelihood projector: replace each state by its nearest real attractor point (multichannel only)."""
    assert chunk.shape[-1] > 1
    B, L, D = chunk.shape
    _, j = ref.tree.query(chunk.reshape(-1, D), k=1)
    return ref.pts[j].reshape(B, L, D).astype(np.float32)
