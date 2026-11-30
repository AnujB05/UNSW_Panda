"""
lhlib.py -- long-horizon gap experiments (uses corrlib.py and corrpanda.py).

What this file adds on top of corrlib:
  * Lyapunov audit (Benettin) so that every system used is verified chaotic before it is used.
  * Long closed-loop rollouts (default 28 chunks x 128 = 3584 steps, the range where Panda's own paper reports mean regression)
    scored with Panda-style long-horizon metrics: attractor KL (Gaussian-kernel mixtures), spectral Hellinger, NND,
    tail std ratio, Lyapunov-exponent ratio, valid prediction time, and a COPY-RESISTANCE score.
  * Baselines that the literature says we must beat: context parroting, DynaBase (alpha=1.006), a Thermalizer-style
    per-state denoiser with a noise-level classifier trigger, optional DynaMix hook, hand-off hybrids, two-chunk and
    MMD-regularised fine-tuning of Panda, and an optional Chronos backbone.
  * Pre-registered decision rules (PREREG in the notebook) executed automatically.
"""
import os
import time
import json
import math
import copy
import numpy as np
import torch
import torch.nn as nn
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from scipy.special import logsumexp
from scipy.signal import welch
import corrlib as cl

L_DEF, H_DEF = 128, 32


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------------------------------------
# 0. Systems + Lyapunov audit
# ------------------------------------------------------------------------------------------------
def register_extra_systems():
    """Chaotic Halvorsen (a=1.4); the a=1.89 variant in corrlib is NOT chaotic.  The audit below checks lambda anyway."""
    if "halvorsen14" not in cl.SYSTEMS:
        cl.SYSTEMS["halvorsen14"] = dict(
            D=3, dt=0.02, lam=0.72, kind="ode", f=lambda x: cl._halvorsen(x, a=1.4), max_int_dt=0.01, burn=60.0,
            ic=lambda rng, B: rng.normal(0, 1, (B, 3)) + np.array([-1.0, 0.0, 0.0]))


def lyap_benettin(name, n_ic=4, T_time=None, seed=0, renorm_time=0.5, eps=1e-7):
    """Largest Lyapunov exponent (per time unit) by two-trajectory renormalisation.  Returns (mean, std over initial conditions)."""
    base, dt = cl.parse_system(name)
    spec = cl.SYSTEMS[base]
    f = spec["f"]
    h = min(spec["max_int_dt"], dt)
    x = cl.simulate(name, n_ic, 1, seed)[:, 0, :].astype(np.float64)           # on-attractor start
    lam0 = spec["lam"] if (spec["lam"] is not None and spec["lam"] > 0) else 0.5
    T_time = T_time or max(150.0, 60.0 / lam0)
    rng = np.random.default_rng(seed + 1)
    u = rng.normal(size=x.shape)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    y = x + eps * u

    def step(z):
        k1 = f(z); k2 = f(z + 0.5 * h * k1); k3 = f(z + 0.5 * h * k2); k4 = f(z + h * k3)
        return z + h / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)

    n_renorm = max(1, int(round(renorm_time / h)))
    acc = np.zeros(n_ic)
    nb = 0
    for i in range(1, int(T_time / h) + 1):
        x, y = step(x), step(y)
        if i % n_renorm == 0:
            d = np.linalg.norm(y - x, axis=1)
            acc += np.log(d / eps)
            y = x + (y - x) * (eps / d)[:, None]
            nb += 1
    lam = acc / (nb * n_renorm * h)
    return float(lam.mean()), float(lam.std())


def audit_systems(names, L=L_DEF, min_lam=0.02):
    """Measure lambda1 for every system, overwrite cl.SYSTEMS[..]['lam'] with the measured value, report chunk length in Lyapunov times."""
    register_extra_systems()
    out = {}
    for name in names:
        base, dt = cl.parse_system(name)
        lam, sd = lyap_benettin(name)
        old = cl.SYSTEMS[base]["lam"]
        cl.SYSTEMS[base]["lam"] = lam
        chaotic = lam > min_lam
        r = lam * L * dt
        out[name] = dict(lam=lam, lam_sd=sd, prior=old, chaotic=chaotic, r_chunk=r, dt=dt)
        log(f"audit {name:12s} lambda1 = {lam:+.4f} (+-{sd:.4f}; prior {old})  dt={dt}  chunk = {r:.2f} Lyapunov times  "
            f"{'CHAOTIC' if chaotic else '*** NOT CHAOTIC -> excluded from chaos claims ***'}")
    return out


# ------------------------------------------------------------------------------------------------
# 1. Metrics for long rollouts
# ------------------------------------------------------------------------------------------------
def _sv(x, D):
    return cl.state_vectors(x[None], D)[0]


def kl_gmm(P, Q, sigma, n_mc=1500, seed=0, maxc=3000):
    """KL(P||Q) between Gaussian-kernel mixtures centred on the points of P and Q (Monte-Carlo, Hershey-Olsen style).
    Not numerically identical to the published D_stsp implementations -- compare arms to each other, not to papers."""
    rng = np.random.default_rng(seed)
    if len(P) > maxc:
        P = P[np.random.default_rng(1234).choice(len(P), maxc, replace=False)]
    if len(Q) > maxc:
        Q = Q[rng.choice(len(Q), maxc, replace=False)]
    D = P.shape[1]
    x = P[rng.integers(0, len(P), n_mc)] + sigma * rng.normal(size=(n_mc, D))
    lp = logsumexp(-cdist(x, P, "sqeuclidean") / (2 * sigma ** 2), axis=1) - math.log(len(P))
    lq = logsumexp(-cdist(x, Q, "sqeuclidean") / (2 * sigma ** 2), axis=1) - math.log(len(Q))
    return float(np.mean(lp - lq))


def _psd(x, nperseg):
    _, P = welch(x - x.mean(0), nperseg=nperseg, axis=0)
    return P / (P.sum(0, keepdims=True) + 1e-12)


def hellinger2(p, q):
    return float(np.mean(1.0 - np.sum(np.sqrt(p * q), 0)))


def lyap_rosenstein(x, dt, lam_true, theiler=40):
    """Crude data-driven lambda1 estimate of a generated segment x [T,D] (secondary metric; noisy).  NaN if not estimable."""
    T = len(x)
    if lam_true is None or lam_true <= 0 or T < 200:
        return float("nan")
    k_max = int(min(1.5 / (lam_true * dt), T // 4))
    k_fit = max(3, int(0.7 / (lam_true * dt)))
    k_fit = min(k_fit, k_max)
    n = T - k_max
    if n < 100:
        return float("nan")
    tree = cKDTree(x[:n])
    kq = min(2 * theiler + 3, n)
    _, cj = tree.query(x[:n], k=kq)
    idx = np.arange(n)
    ok = np.abs(cj - idx[:, None]) > theiler
    has = ok.any(1)
    if has.sum() < 50:
        return float("nan")
    first = ok.argmax(1)
    i0 = idx[has]
    j0 = cj[np.arange(n), first][has]
    logd = np.array([np.mean(np.log(np.linalg.norm(x[i0 + k] - x[j0 + k], axis=1) + 1e-9)) for k in range(k_fit + 1)])
    ks = np.arange(k_fit + 1) * dt
    return float(np.polyfit(ks[1:], logd[1:], 1)[0])


def copy_ratio(gen, ctx, real, W=24, stride=12):
    """Copy-resistance.  Median over generated windows of the distance to the nearest CONTEXT window, divided by the same quantity
    for the true continuation.  ~0 => copies the context (parroting), ~1 => as novel as real dynamics, >1 => off the data."""
    D = ctx.shape[1]
    lib = np.stack([ctx[s:s + W].ravel() for s in range(len(ctx) - W + 1)])
    tree = cKDTree(lib)

    def med(x):
        q = np.stack([x[s:s + W].ravel() for s in range(0, len(x) - W + 1, stride)])
        d, _ = tree.query(q)
        return float(np.median(d)) / math.sqrt(W * D)

    return med(gen) / (med(real) + 1e-9)


def valid_prediction_time(roll, fut, dt, lam, thr=0.5):
    """Time (in Lyapunov times if lam>0 else in time units) until the RMS error over channels first exceeds thr (data are unit-std)."""
    e = np.sqrt(((roll - fut) ** 2).mean(-1))                         # [B,T]
    over = e > thr
    first = np.where(over.any(1), over.argmax(1), e.shape[1])
    t = first * dt
    return t * lam if (lam is not None and lam > 0) else t


class LongRef:
    """Reference statistics for long rollouts (held-out real trajectories; everything normalised by the 512-sample context)."""

    def __init__(self, ref_trajs, cal_trajs, D, L, K, tail_steps, kl_sigma, dt, lam, seed=0):
        self.D, self.L, self.K, self.dt, self.lam, self.kl_sigma = D, L, K, dt, lam, kl_sigma
        self.T = K * L
        self.tail = int(min(tail_steps, self.T))
        self.base = cl.Reference(ref_trajs, cal_trajs, L, K, seed=seed)   # kd-tree, nnd_ref, std_ref, cal_full (normalised)
        self.pts = self.base.pts
        self.nperseg = int(min(256, self.tail // 2))
        ctx_r, fut_r = cl.make_test_set(ref_trajs, K=K, L=L)
        self.psd_tail = np.mean([_psd(f[-self.tail:], self.nperseg) for f in fut_r], 0)
        self.std_tail_ref = float(np.mean([f[-self.tail:].std(0).mean() for f in fut_r]))
        self.n_blocks = max(1, self.T // 512)
        # "real" level: the same metrics on the true continuation of the calibration trajectories
        cal = self.base.cal_full
        self.cal_ctx, self.cal_fut = cal[:, :cl.CTX_STAT], cal[:, cl.CTX_STAT:]
        self.real_level = self.metrics(self.cal_fut, self.cal_fut, self.cal_ctx, with_acc=False)

    def metrics(self, roll, fut, ctx, with_acc=True):
        B, T, D = roll.shape
        t0 = T - self.tail
        out = {k: np.zeros(B) for k in ("kl_full", "kl_tail", "hel_full", "hel_tail", "nnd_full", "nnd_tail", "std_tail",
                                        "lyap_ratio", "copy", "finite")}
        out["kl_blocks"] = np.zeros((B, self.n_blocks))
        out["nnd_blocks"] = np.zeros((B, self.n_blocks))
        psd_full_ref = None
        for b in range(B):
            r = roll[b]
            fin = bool(np.isfinite(r).all())
            r = np.clip(np.nan_to_num(r, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)
            sv_full, sv_tail = _sv(r, D), _sv(r[t0:], D)
            out["finite"][b] = float(fin)
            out["kl_full"][b] = kl_gmm(self.pts, sv_full, self.kl_sigma)
            out["kl_tail"][b] = kl_gmm(self.pts, sv_tail, self.kl_sigma)
            for j in range(self.n_blocks):
                out["kl_blocks"][b, j] = kl_gmm(self.pts, _sv(r[j * 512:(j + 1) * 512], D), self.kl_sigma)
                out["nnd_blocks"][b, j] = self.base.nnd(r[None, j * 512:(j + 1) * 512])[0]
            out["hel_tail"][b] = hellinger2(_psd(r[t0:], self.nperseg), self.psd_tail)
            out["hel_full"][b] = hellinger2(_psd(r, min(256, T // 2)), np.mean([_psd(f, min(256, T // 2)) for f in self.cal_fut], 0)) \
                if with_acc else hellinger2(_psd(r, min(256, T // 2)), _psd(r, min(256, T // 2)))
            out["nnd_full"][b] = self.base.nnd(r[None])[0]
            out["nnd_tail"][b] = self.base.nnd(r[None, t0:])[0]
            out["std_tail"][b] = r[t0:].std(0).mean() / self.std_tail_ref
            lam_est = lyap_rosenstein(sv_tail, self.dt, self.lam)
            out["lyap_ratio"][b] = lam_est / self.lam if (self.lam and self.lam > 0 and np.isfinite(lam_est)) else float("nan")
            out["copy"][b] = copy_ratio(r[t0:], ctx[b], fut[b, t0:]) if with_acc else 1.0
        if with_acc:
            L = self.L
            out["mae_c1"] = np.abs(roll[:, :L] - fut[:, :L]).mean((1, 2))
            out["mae_c12"] = np.abs(roll[:, :2 * L] - fut[:, :2 * L]).mean((1, 2))
            out["vpt"] = valid_prediction_time(roll, fut, self.dt, self.lam)
        return out


# ------------------------------------------------------------------------------------------------
# 2. Baselines from the literature
# ------------------------------------------------------------------------------------------------
def parrot_generate(lib, seed_series, n_steps, E=5):
    """Context parroting (Zhang & Gilpin, Alg. 1), joint over channels.  Match the last E samples of `seed_series` against all
    E-windows of the library (excluding the last E windows), copy what follows the best match to the library's end, repeat."""
    T, D = lib.shape
    n_win = T - 2 * E                                    # windows ending at e = E-1 .. T-E-2 (the last E windows are excluded)
    wins = np.stack([lib[s:s + E].ravel() for s in range(n_win)])
    ends = np.arange(n_win) + E - 1
    tree = cKDTree(wins)
    out = [seed_series]
    cur = seed_series
    got = 0
    while got < n_steps:
        q = cur[-E:].ravel()
        _, j = tree.query(q)
        seg = lib[ends[j] + 1:]
        out.append(seg)
        cur = np.concatenate([cur, seg])[-max(E, 1):] if False else np.concatenate([cur[-E:], seg])
        got += len(seg)
    full = np.concatenate(out[1:])
    return full[:n_steps]


def parrot_batch(ctx, n_steps, E=5):
    return np.stack([parrot_generate(ctx[b], ctx[b], n_steps, E) for b in range(len(ctx))]).astype(np.float32)


def dynabase_generate(lib, z0, n_steps, alpha=1.006):
    """DynaBase (Hemmer, Plaswig, Durstewitz): z_{t+1} = alpha (z_t - c_tau) + c_{tau+1}, tau = nearest context point of z_t."""
    tree = cKDTree(lib[:-1])
    z = z0.astype(np.float64).copy()
    out = np.empty((n_steps, lib.shape[1]), np.float32)
    for t in range(n_steps):
        _, j = tree.query(z)
        z = alpha * (z - lib[j]) + lib[j + 1]
        z = np.clip(np.nan_to_num(z, nan=0.0), -1e3, 1e3)
        out[t] = z
    return out


def dynabase_batch(ctx, n_steps, alpha=1.006):
    if ctx.shape[-1] == 1:
        raise NotImplementedError("DynaBase here is implemented for multichannel states (D>1).")
    return np.stack([dynabase_generate(ctx[b], ctx[b][-1], n_steps, alpha) for b in range(len(ctx))])


def handoff(ctx, first, n_total, kind, E=5, alpha=1.006):
    """Panda forecast `first` [B,H0*L,D] for the first chunks, then the named generator continues from where Panda stopped,
    using the ORIGINAL context as its library."""
    B = len(ctx)
    rest = n_total - first.shape[1]
    outs = []
    for b in range(B):
        if kind == "parrot":
            seed = np.concatenate([ctx[b], first[b]])
            seg = parrot_generate(ctx[b], seed, rest, E)
        elif kind == "dynabase":
            seg = dynabase_generate(ctx[b], first[b][-1], rest, alpha)
        else:
            raise ValueError(kind)
        outs.append(np.concatenate([first[b], seg]))
    return np.stack(outs).astype(np.float32)


class ThermalizerLite:
    """Thermalizer-style (Pedersen et al. 2025) corrector, adapted to low-dimensional states:
    unconditional denoiser on single real STATES + noise-level classifier head; the trigger fires when the predicted noise level
    exceeds s_init; then re-noise to that level and run the reverse chain down to s_stop (DDIM eta=1 in a variance-exploding
    schedule).  Applied independently to every state of a chunk.  epsilon-prediction loss (the standard DDPM loss)."""

    def __init__(self, D, S=40, sig_lo=0.02, sig_hi=1.0, hidden=256, depth=3, seed=0):
        torch.manual_seed(seed)
        self.D, self.S = D, S
        self.sig = np.geomspace(sig_lo, sig_hi, S)
        layers, d = [], D
        for _ in range(depth):
            layers += [nn.Linear(d, hidden), nn.SiLU()]
            d = hidden
        self.body = nn.Sequential(*layers)
        self.eps_head = nn.Linear(hidden, D)
        self.cls_head = nn.Linear(hidden, S)
        self.params = list(self.body.parameters()) + list(self.eps_head.parameters()) + list(self.cls_head.parameters())

    def _fwd(self, x):
        h = self.body(x)
        return self.eps_head(h), self.cls_head(h)

    def fit(self, windows, steps=3000, bs=2048, lr=1e-3, seed=0):
        rng = np.random.default_rng(seed)
        opt = torch.optim.AdamW(self.params, lr=lr)
        sig = torch.tensor(self.sig, dtype=torch.float32)
        for it in range(steps):
            b = windows.sample(bs, rng)
            t = rng.integers(0, windows.L, bs)
            x = torch.from_numpy(b["chunk"][np.arange(bs), t])
            s = torch.randint(0, self.S, (bs,))
            eps = torch.randn_like(x)
            eh, lg = self._fwd(x + sig[s][:, None] * eps)
            loss = ((eh - eps) ** 2).mean() + nn.functional.cross_entropy(lg, s)
            opt.zero_grad(); loss.backward(); opt.step()
        return self

    @torch.no_grad()
    def predicted_level(self, x):
        """x [N,D] numpy -> argmax noise level [N]."""
        _, lg = self._fwd(torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)))
        return lg.argmax(1).numpy()

    @torch.no_grad()
    def correct_states(self, x, s_init, s_stop, seed=0):
        """x [N,D] -> (corrected [N,D], triggered mask)."""
        g = torch.Generator().manual_seed(seed)
        x = torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).clone()
        s_pred = self.predicted_level(x.numpy())
        trig = s_pred > s_init
        start = np.where(trig, s_pred, -1)
        for lev in range(self.S - 1, s_stop, -1):
            new = start == lev
            if new.any():                                                  # re-noise the states that start at this level
                x[new] = x[new] + float(self.sig[lev]) * torch.randn(x[new].shape, generator=g)
            act = start >= lev
            if not act.any():
                continue
            xa = x[act]
            eh, _ = self._fwd(xa)
            s_hi, s_lo = float(self.sig[lev]), float(self.sig[lev - 1])
            x0 = xa - s_hi * eh
            s_t = s_lo * math.sqrt(max(0.0, (s_hi ** 2 - s_lo ** 2))) / s_hi
            x[act] = x0 + math.sqrt(max(0.0, s_lo ** 2 - s_t ** 2)) * eh + s_t * torch.randn(xa.shape, generator=g)
        return x.numpy(), trig

    def correct_chunk(self, chunk, s_init, s_stop, seed=0):
        B, L, D = chunk.shape
        y, trig = self.correct_states(chunk.reshape(-1, D), s_init, s_stop, seed)
        return y.reshape(B, L, D), trig.reshape(B, L)


# ------------------------------------------------------------------------------------------------
# 3. Fine-tuning Panda with a two-chunk rollout loss (+ optional MMD term)
# ------------------------------------------------------------------------------------------------
def _mmd_torch(X, Y, bws=getattr(cl, "MMD_BWS", (0.5, 1.0, 2.0))):
    def k(A, B):
        d2 = (A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None, :] - 2 * A @ B.t()
        return sum(torch.exp(-d2.clamp_min(0) / (2 * b ** 2)) for b in bws) / len(bws)
    return k(X, X).mean() + k(Y, Y).mean() - 2 * k(X, Y).mean()


def finetune_two_chunk(inner, fwd, base_state, W_tr, W_val, L, steps=150, bs=8, lr=2e-5, lam_mmd=0.0, seed=0, eval_every=25, dev=None):
    """Fine-tune ALL parameters of Panda's inner model with loss = MSE(chunk1) + MSE(chunk2 | own chunk1) + lam_mmd * MMD^2(states of chunk2).
    Keeps the best state on validation INCLUDING step 0 (so the result is never worse on validation)."""
    dev = dev or next(inner.parameters()).device
    inner.load_state_dict(base_state)
    for p in inner.parameters():
        p.requires_grad_(True)
    ps = list(inner.parameters())
    opt = torch.optim.AdamW(ps, lr=lr, weight_decay=0.0)
    rng = np.random.default_rng(seed)

    def batch(W, B, r):
        k = int(r.integers(1, W.K))                                           # chunk index with a following chunk
        b = W.sample(B, r, k_fixed=k, want_pred_ctx=True)
        nxt = (W.x[b["i"][:, None], b["s"][:, None] + L + np.arange(L)[None, :]] - b["mu"][:, None]) / b["sd"][:, None]
        t = lambda a: torch.as_tensor(np.ascontiguousarray(a), dtype=torch.float32, device=dev)
        return t(b["pctx"]), t(b["chunk"]), t(nxt)

    def loss_fn(ctx, c1, c2, mmd_w):
        p1 = fwd(ctx)
        ctx2 = torch.cat([ctx[:, L:], p1], 1)
        p2 = fwd(ctx2)
        l = ((p1 - c1) ** 2).mean() + ((p2 - c2) ** 2).mean()
        if mmd_w > 0:
            l = l + mmd_w * _mmd_torch(p2.reshape(-1, p2.shape[-1]), c2.reshape(-1, c2.shape[-1]))
        return l

    vr = np.random.default_rng(999)
    vbs = [batch(W_val, 16, vr) for _ in range(3)]

    def val():
        inner.eval()
        with torch.no_grad():
            return float(np.mean([float(loss_fn(*b, lam_mmd)) for b in vbs]))

    best = v0 = val()
    best_state, best_step = copy.deepcopy(inner.state_dict()), 0
    t0 = time.time()
    for it in range(1, steps + 1):
        inner.train()
        loss = loss_fn(*batch(W_tr, bs, rng), lam_mmd)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(ps, 1.0); opt.step()
        if it == 3:
            log(f"    fine-tune {(time.time() - t0) / 3:.1f} s/step -> ~{(time.time() - t0) / 3 * steps / 60:.1f} min for {steps} steps")
        if it % eval_every == 0 or it == steps:
            v = val()
            if v < best:
                best, best_step, best_state = v, it, copy.deepcopy(inner.state_dict())
    inner.load_state_dict(best_state)
    inner.eval()
    return dict(val_before=v0, val_after=best, best_step=best_step)


# ------------------------------------------------------------------------------------------------
# 4. Optional Chronos backbone (backbone-agnostic check).  NOT tested against real weights in the authoring sandbox.
# ------------------------------------------------------------------------------------------------
class ChronosPredictor:
    name = "chronos"

    def __init__(self, pipe, L=128, ctx_len=512):
        self.pipe, self.L, self.c = pipe, L, ctx_len
        self.n_calls, self.t_total = 0, 0.0

    def predict_batch(self, ctx):
        B, T, D = ctx.shape
        x = torch.tensor(np.ascontiguousarray(ctx[:, -self.c:, :].transpose(0, 2, 1).reshape(B * D, -1)), dtype=torch.float32)
        t0 = time.time()
        with torch.no_grad():
            try:
                q, _ = self.pipe.predict_quantiles(context=x, prediction_length=self.L, quantile_levels=[0.5])
                out = q[..., 0]
            except Exception:
                s = self.pipe.predict(context=x, prediction_length=self.L)              # samples [N, S, L]
                out = s.median(dim=1).values
        self.t_total += time.time() - t0
        self.n_calls += B
        out = out.detach().cpu().numpy().reshape(B, D, self.L).transpose(0, 2, 1)
        return out.astype(np.float32)

    @property
    def sec_per_call(self):
        return self.t_total / max(self.n_calls, 1)


# ------------------------------------------------------------------------------------------------
# 5. Statistics helpers
# ------------------------------------------------------------------------------------------------
def auc(score, label):
    """Mann-Whitney AUC of `score` for binary `label` (nan if one class is empty)."""
    score, label = np.asarray(score, float), np.asarray(label, bool)
    pos, neg = score[label], score[~label]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    ranks = np.argsort(np.argsort(np.concatenate([pos, neg]))) + 1
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def paired_boot(a, b, n=2000, seed=0):
    """mean(a-b) with a 95% bootstrap interval over trajectories (paired)."""
    d = np.asarray(a, float) - np.asarray(b, float)
    d = d[np.isfinite(d)]
    if len(d) < 2:
        return float("nan"), float("nan"), float("nan")
    r = np.random.default_rng(seed)
    bs = d[r.integers(0, len(d), (n, len(d)))].mean(1)
    return float(d.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


# ------------------------------------------------------------------------------------------------
# 6. One system: all arms
# ------------------------------------------------------------------------------------------------
def build_data(name, cfg):
    L, K = cfg["L"], cfg["K_LONG"]
    need = cl.CTX_STAT + K * L
    base, dt = cl.parse_system(name)
    return dict(
        tr=cl.simulate(name, cfg["N_TRAIN"], need + 400, 1000),
        va=cl.simulate(name, cfg["N_VAL"], need + 50, 2100),
        te=cl.simulate(name, cfg["N_TEST"], need + 50, 3000),
        rt=cl.simulate(name, cfg["N_REF"], need + 50, 4000),
        rc=cl.simulate(name, cfg["N_CAL"], need + 50, 5000))


def run_long_system(name, make_predictor, cfg, results_dir, ckpt_dir, ft_hook=None, alt_hook=None, dynamix_fn=None):
    """make_predictor(D, W) -> frozen predictor.  ft_hook(name, D, W_tr, W_val, cfg) -> {arm: predictor}.
    alt_hook(name, D, W) -> {backbone: predictor}.  dynamix_fn(ctx[512,D], n_steps) -> [n_steps,D]."""
    L, K, H = cfg["L"], cfg["K_LONG"], cfg["H"]
    out_path = os.path.join(results_dir, f"{name}.npz")
    if os.path.exists(out_path):
        log(f"{name}: cached -> {out_path}")
        return dict(np.load(out_path)), json.load(open(out_path.replace(".npz", "_meta.json")))
    t_sys = time.time()
    base, dt = cl.parse_system(name)
    D, lam = cl.SYSTEMS[base]["D"], cl.SYSTEMS[base]["lam"]
    log(f"=== {name}: D={D} dt={dt} lambda1={lam:.4f}  rollout = {K} chunks = {K * L} steps = {K * L * dt * max(lam, 0):.1f} Lyapunov times")
    d = build_data(name, cfg)
    W = cl.Windows(d["tr"], L, H, 128, K)
    ref = LongRef(d["rt"], d["rc"], D, L, K, cfg["TAIL_STEPS"], cfg["KL_SIGMA"], dt, lam)
    ctx_te, fut_te = cl.make_test_set(d["te"], K, L)
    ctx_va, fut_va = cl.make_test_set(d["va"], K, L)
    store, meta = {}, dict(system=name, dt=dt, lam=lam, D=D, cfg={k: v for k, v in cfg.items()})

    def record(arm, m):
        for k, v in m.items():
            store[f"{arm}|{k}"] = np.asarray(v, np.float32)

    def score(arm, roll, ctx, fut):
        m = ref.metrics(roll, fut, ctx)
        record(arm, m)
        log(f"  {arm:22s} KLtail {m['kl_tail'].mean():6.2f} | Heltail {m['hel_tail'].mean():.3f} | NNDtail {m['nnd_tail'].mean():6.2f} | "
            f"stdtail {m['std_tail'].mean():.2f} | copy {m['copy'].mean():.2f} | VPT {m['vpt'].mean():.2f} | MAEc12 {m['mae_c12'].mean():.3f}")
        return m

    for k, v in ref.real_level.items():                      # the metric level of REAL data (ceiling)
        if k.endswith("blocks"):
            continue
        store[f"calreal|{k}"] = np.asarray(v, np.float32)
    score("real", fut_te, ctx_te, fut_te)

    # ---- corrector(s): real windows only, cached ------------------------------------------------------
    cors = []
    for s in range(cfg["N_COR_SEEDS"]):
        ck = os.path.join(ckpt_dir, f"edm_{name}_{cfg['EDM_STEPS']}_K{K}_s{s}.pt")
        cor = cl.EDMCorrector(L, D, H, hidden=384, depth=3, M=64, seed=s)
        if os.path.exists(ck):
            st = torch.load(ck)
            cor.net.load_state_dict(st["net"]); cor.ema.load_state_dict(st["ema"])
        else:
            t0 = time.time()
            cor.fit(W, steps=cfg["EDM_STEPS"], bs=256, seed=s, verbose=False)
            torch.save(dict(net=cor.net.state_dict(), ema=cor.ema.state_dict()), ck)
            log(f"corrector seed {s} trained in {time.time() - t0:.0f}s")
        cors.append(cor)
    cor0 = cors[0]

    # ---- Thermalizer-lite (per-state denoiser + classifier), trained on the same real windows ----------------
    ther = ThermalizerLite(D, seed=0).fit(W, steps=cfg["THER_STEPS"], seed=0)

    pred = make_predictor(D, W)
    pb = pred.predict_batch
    ncall0 = lambda: getattr(pred, "n_calls", 0)

    def roll_with(predict, ctx, correct=None, gate=None):
        return cl.closed_loop(predict, ctx, K, L, correct=correct, gate=gate, h_len=H, return_flawed=False)

    mk = lambda cor, s0, base_seed: (lambda fl, h, k: cor.correct(fl, h, mode="ode", sigma0=s0, seed=base_seed + k))

    # ---- validation: choose sigma0 (corrector) and (s_init, s_stop) (Thermalizer-lite) --------------------------
    r_none_v = roll_with(pb, ctx_va)
    m_none_v = ref.metrics(r_none_v, fut_va, ctx_va)
    sel = {}
    best = None
    for s0 in cfg["SIGMA_GRID"]:
        rv = roll_with(pb, ctx_va, mk(cor0, s0, 300000))
        mv = ref.metrics(rv, fut_va, ctx_va)
        ok = mv["mae_c12"].mean() <= 1.05 * m_none_v["mae_c12"].mean()
        log(f"  val ode@{s0}: KLtail {mv['kl_tail'].mean():.2f} MAEc12 {mv['mae_c12'].mean():.3f} (panda {m_none_v['mae_c12'].mean():.3f}) feasible={ok}")
        if ok and (best is None or mv["kl_tail"].mean() < best[0]):
            best = (mv["kl_tail"].mean(), s0)
    sel["sigma0"] = best[1] if best else cfg["SIGMA_GRID"][0]
    lev_real = ther.predicted_level(ref.base.cal_full[:, cl.CTX_STAT:cl.CTX_STAT + L].reshape(-1, D))
    s_inits = sorted(set(int(np.percentile(lev_real, p)) for p in (90, 99)))
    best_t = None
    for si in s_inits:
        for ss in cfg["THER_STOPS"]:
            if ss >= si:
                continue
            fn = lambda fl, h, k, si=si, ss=ss: ther.correct_chunk(fl, si, ss, seed=400000 + k)[0]
            rv = roll_with(pb, ctx_va, fn)
            mv = ref.metrics(rv, fut_va, ctx_va)
            ok = mv["mae_c12"].mean() <= 1.05 * m_none_v["mae_c12"].mean()
            log(f"  val ther(s_init={si}, s_stop={ss}): KLtail {mv['kl_tail'].mean():.2f} feasible={ok}")
            if ok and (best_t is None or mv["kl_tail"].mean() < best_t[0]):
                best_t = (mv["kl_tail"].mean(), si, ss)
    sel["ther"] = (best_t[1], best_t[2]) if best_t else (s_inits[-1], cfg["THER_STOPS"][0])
    meta["selected"] = sel
    log(f"  selected on validation: {sel}")

    # ---- gate calibration (real chunks only) ----------------------------------------------------------------------
    sc_real, nnd_real = [], []
    for k in range(K):
        ch, hs = ref.base.real_chunk_with_hist(k, H)
        sc_real.append(cor0.gate_score(ch, hs)); nnd_real.append(ref.base.nnd(ch))
    sc_real, nnd_real = np.stack(sc_real), np.stack(nnd_real)
    tau_res, tau_nnd = float(np.percentile(sc_real, 95)), float(np.percentile(nnd_real, 95))
    meta.update(tau_res=tau_res, tau_nnd=tau_nnd)
    s_init_t = sel["ther"][0]
    lv_cal = np.concatenate([ther.predicted_level(ref.base.cal_full[:, cl.CTX_STAT + k * L:cl.CTX_STAT + (k + 1) * L].reshape(-1, D)) for k in range(K)])
    meta["ther_real_trigger_rate"] = float((lv_cal > s_init_t).mean())

    # ---- test arms ---------------------------------------------------------------------------------------------------
    r_panda = roll_with(pb, ctx_te)
    score("panda", r_panda, ctx_te, fut_te)
    store["roll0|panda"] = r_panda[0].astype(np.float32)
    for s, cor in enumerate(cors):
        r = roll_with(pb, ctx_te, mk(cor, sel["sigma0"], 200000))
        score(f"panda+ode#{s}", r, ctx_te, fut_te)
        if s == 0:
            store["roll0|panda+ode#0"] = r[0].astype(np.float32)
        late = lambda fl, h, k, cor=cor: mk(cor, sel["sigma0"], 200000)(fl, h, k) if k >= cfg["H0"] else fl
        score(f"panda+ode_late#{s}", roll_with(pb, ctx_te, late), ctx_te, fut_te)
    gate = lambda fl, h, k: cor0.gate_score(fl, h) > tau_res
    r_g, fl_g, ap_g = cl.closed_loop(pb, ctx_te, K, L, correct=mk(cor0, sel["sigma0"], 200000), gate=gate, h_len=H, return_flawed=True)
    score("panda+ode_gated#0", r_g, ctx_te, fut_te)
    store["gated|applied"] = ap_g.astype(np.float32)                                         # [K,B]
    si, ss = sel["ther"]
    trig_log = []

    def ther_fn(fl, h, k):
        y, tg = ther.correct_chunk(fl, si, ss, seed=500000 + k)
        trig_log.append(tg.mean((1)))
        return y

    r_t = roll_with(pb, ctx_te, ther_fn)
    store["ther|trigger_rate"] = np.stack(trig_log).astype(np.float32)                       # [K,B]
    score("panda+ther#0", r_t, ctx_te, fut_te)

    # ---- baselines that do not use Panda ---------------------------------------------------------------------------------
    n_tot = K * L
    score("parrot", parrot_batch(ctx_te, n_tot, cfg["PARROT_E"]), ctx_te, fut_te)
    if D > 1:
        score("dynabase", dynabase_batch(ctx_te, n_tot, cfg["DYNABASE_ALPHA"]), ctx_te, fut_te)
    if dynamix_fn is not None:
        try:
            dm = np.stack([dynamix_fn(ctx_te[b], n_tot) for b in range(len(ctx_te))]).astype(np.float32)
            score("dynamix", dm, ctx_te, fut_te)
        except Exception as e:
            log(f"  dynamix hook failed: {type(e).__name__}: {str(e)[:120]} -> skipped")
    # ---- hand-off hybrids ------------------------------------------------------------------------------------------------
    first = r_panda[:, :cfg["H0"] * L]
    score("panda>parrot", handoff(ctx_te, first, n_tot, "parrot", cfg["PARROT_E"]), ctx_te, fut_te)
    if D > 1:
        score("panda>dynabase", handoff(ctx_te, first, n_tot, "dynabase", alpha=cfg["DYNABASE_ALPHA"]), ctx_te, fut_te)

    # ---- gate study on Panda's own uncorrected chunks ---------------------------------------------------------------------
    sc_fl, nnd_fl, nnd_cor = [], [], []
    traj = ctx_te.copy()
    for k in range(K):
        fl = r_panda[:, k * L:(k + 1) * L]
        hist = traj[:, -H:]
        sc_fl.append(cor0.gate_score(fl, hist))
        nnd_fl.append(ref.base.nnd(fl))
        nnd_cor.append(ref.base.nnd(cor0.correct(fl, hist, mode="ode", sigma0=sel["sigma0"], seed=9 + k)))
        traj = np.concatenate([traj, fl], 1)
    store["gate|score_flawed"], store["gate|nnd_flawed"], store["gate|nnd_corrected"] = (
        np.stack(sc_fl).astype(np.float32), np.stack(nnd_fl).astype(np.float32), np.stack(nnd_cor).astype(np.float32))
    store["gate|score_real"], store["gate|nnd_real"] = sc_real.astype(np.float32), nnd_real.astype(np.float32)

    # ---- fine-tuning arms (optional) --------------------------------------------------------------------------------------
    if ft_hook is not None:
        n_va = max(5, cfg["N_TRAIN"] // 10)
        W_tr = cl.Windows(d["tr"][:-n_va], L, H, 512, K)
        W_va = cl.Windows(d["tr"][-n_va:], L, H, 512, K)
        for arm, p in ft_hook(name, D, W_tr, W_va, cfg).items():
            r = roll_with(p.predict_batch, ctx_te)
            score(arm + "#0", r, ctx_te, fut_te)
    # ---- alternative backbones (optional) ----------------------------------------------------------------------------------
    if alt_hook is not None:
        for bb, p in alt_hook(name, D, W).items():
            r0 = roll_with(p.predict_batch, ctx_te)
            score(bb, r0, ctx_te, fut_te)
            r1 = roll_with(p.predict_batch, ctx_te, mk(cor0, sel["sigma0"], 200000))
            score(bb + "+ode#0", r1, ctx_te, fut_te)

    meta["wall_s"] = time.time() - t_sys
    meta["panda_calls"] = ncall0()
    meta["sec_per_call"] = getattr(pred, "sec_per_call", float("nan"))
    os.makedirs(results_dir, exist_ok=True)
    np.savez_compressed(out_path, **store)
    json.dump(meta, open(out_path.replace(".npz", "_meta.json"), "w"), indent=1, default=float)
    log(f"=== {name} done in {meta['wall_s'] / 60:.1f} min -> {out_path}")
    return store, meta


# ------------------------------------------------------------------------------------------------
# 7. Analysis + pre-registered decision rules
# ------------------------------------------------------------------------------------------------
def _arm_mean(S, arm, metric):
    """Per-trajectory values of `arm` averaged over corrector seeds (arms named arm#0, arm#1, ...)."""
    keys = [k for k in S if k.startswith(f"{arm}#") and k.endswith(f"|{metric}")] or ([f"{arm}|{metric}"] if f"{arm}|{metric}" in S else [])
    if not keys:
        return None
    return np.mean([S[k] for k in keys], 0)


def load_results(results_dir, systems):
    R = {}
    for s in systems:
        p = os.path.join(results_dir, f"{s}.npz")
        if os.path.exists(p):
            R[s] = (dict(np.load(p)), json.load(open(p.replace(".npz", "_meta.json"))))
    return R


def analyze_long(results_dir, systems, thr=None):
    thr = thr or dict(problem_factor=1.5, std_floor=0.7, mae_cost=1.05, auc_min=0.7, fire_max=0.9)
    R = load_results(results_dir, systems)
    chaotic = [s for s in R if R[s][1]["lam"] > 0.02]
    arms = ["real", "panda", "panda+ode", "panda+ode_late", "panda+ode_gated", "panda+ther", "panda_ft2", "panda_ft2mmd",
            "parrot", "dynabase", "dynamix", "panda>parrot", "panda>dynabase", "chronos", "chronos+ode"]
    cols = [("kl_tail", "KLtail"), ("hel_tail", "Heltail"), ("nnd_tail", "NNDtail"), ("std_tail", "stdTail"), ("copy", "copy"),
            ("lyap_ratio", "lam/lam*"), ("vpt", "VPT"), ("mae_c12", "MAEc12")]
    for s in R:
        S, M = R[s]
        print(f"\n=== {s}  (lambda1={M['lam']:.3f}{'' if M['lam'] > 0.02 else '  NOT CHAOTIC'})   n_test={len(S['real|kl_tail'])}  "
              f"[calibration level of REAL data: KLtail {S['calreal|kl_tail'].mean():.2f}, Heltail {S['calreal|hel_tail'].mean():.3f}]")
        print(f"{'arm':18s}" + "".join(f"{c[1]:>10s}" for c in cols))
        for a in arms:
            row = [_arm_mean(S, a, m) for m, _ in cols]
            if row[0] is None:
                continue
            print(f"{a:18s}" + "".join(f"{(np.nanmean(v) if v is not None else float('nan')):10.3f}" for v in row))

    def cmp(S, a, b, metric):
        x, y = _arm_mean(S, a, metric), _arm_mean(S, b, metric)
        if x is None or y is None:
            return None
        return paired_boot(x, y)

    def verdict_vs(other, metric="kl_tail"):
        better = worse = tie = n = 0
        for s in chaotic:
            c = cmp(R[s][0], "panda+ode", other, metric)
            if c is None:
                continue
            n += 1
            m, lo, hi = c
            if hi < 0: better += 1
            elif lo > 0: worse += 1
            else: tie += 1
        return dict(n=n, better=better, tie=tie, worse=worse)

    V, lines = {}, []
    # R1: does the long-horizon problem exist on our systems?
    n1 = 0
    for s in chaotic:
        S = R[s][0]
        kl_p, kl_r = S["panda|kl_tail"].mean(), S["calreal|kl_tail"].mean()
        he_p, he_r = S["panda|hel_tail"].mean(), S["calreal|hel_tail"].mean()
        sd_p = S["panda|std_tail"].mean()
        bad = (kl_p >= thr["problem_factor"] * max(kl_r, 1e-3)) or (he_p >= thr["problem_factor"] * max(he_r, 1e-3)) or (sd_p < thr["std_floor"])
        n1 += bad
        lines.append(f"  R1 {s}: Panda KLtail {kl_p:.2f} (real {kl_r:.2f}), Heltail {he_p:.3f} (real {he_r:.3f}), stdTail {sd_p:.2f} -> {'problem present' if bad else 'no clear problem'}")
    V["R1"] = n1 >= max(1, math.ceil(len(chaotic) / 2))
    # R2: corrector helps
    n2 = 0
    for s in chaotic:
        c1, c2 = cmp(R[s][0], "panda+ode", "panda", "kl_tail"), cmp(R[s][0], "panda+ode", "panda", "hel_tail")
        ok = c1 is not None and c2 is not None and c1[2] < 0 and c2[2] < 0
        n2 += ok
        if c1 is not None:
            lines.append(f"  R2 {s}: dKLtail {c1[0]:+.2f} [{c1[1]:+.2f},{c1[2]:+.2f}]  dHeltail {c2[0]:+.3f} [{c2[1]:+.3f},{c2[2]:+.3f}] -> {'helps' if ok else 'not shown'}")
    V["R2"] = n2 >= math.ceil(0.75 * max(1, len(chaotic)))
    # R3-R5: vs baselines
    for key, other in (("R3a_parrot", "parrot"), ("R3b_dynabase", "dynabase"), ("R4_thermalizer_lite", "panda+ther"),
                       ("R5_ft_mmd", "panda_ft2mmd"), ("R5b_ft2", "panda_ft2"), ("R3c_dynamix", "dynamix")):
        v = verdict_vs(other)
        V[key] = v
        if v["n"]:
            lines.append(f"  {key}: corrector vs {other} on KLtail over {v['n']} chaotic systems: better {v['better']}, tie {v['tie']}, worse {v['worse']}")
    # copy resistance of the copy baselines vs the corrector
    for s in chaotic:
        S = R[s][0]
        lines.append(f"  copy ratio {s}: parrot {np.nanmean(S['parrot|copy']):.2f} | dynabase {np.nanmean(_arm_mean(S, 'dynabase', 'copy')) if _arm_mean(S, 'dynabase', 'copy') is not None else float('nan'):.2f} | "
                     f"corrector {np.nanmean(_arm_mean(S, 'panda+ode', 'copy')):.2f} | panda {np.nanmean(S['panda|copy']):.2f}  (1 = as novel as real dynamics, 0 = copies context)")
    # R6: accuracy cost
    ratios = []
    for s in chaotic:
        S = R[s][0]
        ratios.append(np.mean(_arm_mean(S, "panda+ode", "mae_c12")) / np.mean(S["panda|mae_c12"]))
    V["R6_mae_ratio"] = float(np.mean(ratios)) if ratios else float("nan")
    V["R6"] = bool(ratios) and np.mean(ratios) <= thr["mae_cost"]
    # R7: gate
    aucs, fires, early, late = [], [], [], []
    for s in chaotic:
        S, M = R[s]
        sc, nd = S["gate|score_flawed"], S["gate|nnd_flawed"]
        aucs.append(auc(sc.ravel(), (nd > M["tau_nnd"]).ravel()))
        fire = (sc > M["tau_res"]).mean(1)
        fires.append(fire.mean()); K_ = len(fire)
        early.append(fire[:max(1, K_ // 3)].mean()); late.append(fire[-max(1, K_ // 3):].mean())
        lines.append(f"  R7 {s}: gate AUC(off-attractor) {aucs[-1]:.2f}, fires on {fire.mean():.0%} of Panda chunks (first third {early[-1]:.0%}, last third {late[-1]:.0%}); "
                     f"Thermalizer-lite trigger on real states {M['ther_real_trigger_rate']:.1%}")
    V["R7"] = bool(aucs) and np.nanmean(aucs) >= thr["auc_min"] and np.mean(fires) <= thr["fire_max"] and np.mean(late) > np.mean(early)
    # R8: hand-off hybrids make the corrector unnecessary?
    unnec = 0
    for s in chaotic:
        S = R[s][0]
        for h in ("panda>parrot", "panda>dynabase"):
            c = cmp(S, "panda+ode", h, "kl_tail")
            c2 = cmp(S, "panda+ode", h, "hel_tail")
            v1, v2 = _arm_mean(S, "panda+ode", "vpt"), _arm_mean(S, h, "vpt")
            if c is None or c2 is None or v1 is None or v2 is None:
                continue
            not_worse_hybrid = (c[1] <= 0 <= c[2] or c[1] > 0) and (c2[1] <= 0 <= c2[2] or c2[1] > 0) and np.mean(v2) >= np.mean(v1) - 0.1
            if not_worse_hybrid:
                unnec += 1
                break
    V["R8_handoff_makes_corrector_unnecessary"] = unnec >= math.ceil(len(chaotic) / 2) if chaotic else False
    print("\n--- pre-registered rules (heuristic thresholds, 1 seed unless N_COR_SEEDS>1, CIs over test trajectories only) ---")
    print("\n".join(lines))
    print("\nSUMMARY:", {k: v for k, v in V.items()})
    print("\nVERDICT")
    if not V["R1"]:
        print("  STOP: on these systems Panda shows no clear long-horizon fidelity failure at this horizon, so there is no problem to fix here.")
    elif not V["R2"]:
        print("  The failure exists but the corrector does not repair it reliably: treat as a negative result; do not build a method paper on it.")
    else:
        r3 = V["R3a_parrot"], V["R3b_dynabase"]
        dom = all(v["n"] and v["better"] >= math.ceil(v["n"] / 2) for v in r3)
        lose = any(v["n"] and v["worse"] >= math.ceil(v["n"] / 2) for v in r3)
        if V["R8_handoff_makes_corrector_unnecessary"]:
            print("  FALSIFIED as a method: a simple Panda->copy hand-off matches the corrector. Frame as an analysis paper at most.")
        elif lose:
            print("  Copy baselines beat the corrector on fidelity: method claim is not supported; analysis/diagnostic framing only.")
        elif dom:
            print("  The corrector beats the copy baselines on fidelity without being a copy: a method claim is plausible. "
                  "STILL REQUIRED before submission: real data, several seeds, other backbones, an equal-budget fine-tuning comparison.")
        else:
            print("  The corrector is not clearly better than the copy baselines: at best a tie. Weak for a method paper; consider the analysis framing.")
    print("  (Not tested here: real laboratory data, more than one training seed unless requested, systems outside this list.)")
    return R, V


def plot_long(R, results_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    arms = ["panda", "panda+ode", "panda+ther", "parrot", "dynabase", "panda>parrot", "panda>dynabase", "real"]
    names = [s for s in R if R[s][1]["lam"] > 0.02]
    if not names:
        return
    fig, axs = plt.subplots(2, len(names), figsize=(4.4 * len(names), 7), squeeze=False)
    for j, s in enumerate(names):
        S, M = R[s]
        for a in arms:
            kb = _arm_mean(S, a, "kl_blocks")
            if kb is None:
                continue
            x = (np.arange(kb.shape[1]) + 0.5) * 512
            axs[0, j].plot(x, kb.mean(0), marker="o", label=a, lw=2 if a in ("panda", "panda+ode") else 1)
        axs[0, j].set_title(f"{s}: attractor KL per 512-step block"); axs[0, j].set_xlabel("steps into rollout"); axs[0, j].set_ylabel("KL (lower better)")
        vals = [(a, np.nanmean(_arm_mean(S, a, "kl_tail"))) for a in arms if _arm_mean(S, a, "kl_tail") is not None]
        axs[1, j].bar([v[0] for v in vals], [v[1] for v in vals]); axs[1, j].tick_params(axis="x", rotation=70)
        axs[1, j].set_title(f"{s}: tail KL");
    axs[0, 0].legend(fontsize=7)
    fig.tight_layout()
    p = os.path.join(results_dir, "long_horizon.png")
    fig.savefig(p, dpi=130)
    print("figure ->", p)


# ------------------------------------------------------------------------------------------------
# 8. Optional: real recordings (user supplies arrays).  Protocol: time-ordered split -> train | reference | calibration | test.
# ------------------------------------------------------------------------------------------------
def _pieces(seg, length, stride):
    n = (len(seg) - length) // stride + 1
    if n < 3:
        raise ValueError(f"segment of {len(seg)} samples is too short for pieces of {length} (need >= {length + 2 * stride})")
    return np.stack([seg[i * stride: i * stride + length] for i in range(n)]).astype(np.float32)


def run_real_series(name, series, make_predictor, cfg, ckpt_dir, dt=1.0, lam=None, K_real=8, stride=256):
    """series [T,D].  Split in time (50% train, 20% reference, 10% calibration, 20% test); every piece = 512 context + K_real chunks.
    Arms: panda, panda+ode, parrot, dynabase.  lam=None => Lyapunov/VPT metrics are NaN."""
    L, H = cfg["L"], cfg["H"]
    T, D = series.shape
    n = 512 + K_real * L
    a, b, c = int(0.5 * T), int(0.7 * T), int(0.8 * T)
    tr = _pieces(series[:a], n + 400, stride) if a > n + 400 + 2 * stride else _pieces(series[:a], n + 1, 64)
    rt, rc, te = _pieces(series[a:b], n + 50, stride), _pieces(series[b:c], n + 50, stride), _pieces(series[c:], n + 50, stride)
    log(f"real series {name}: T={T}, D={D}; pieces train {len(tr)}, ref {len(rt)}, cal {len(rc)}, test {len(te)}")
    W = cl.Windows(tr, L, H, 128, K_real)
    ref = LongRef(rt, rc, D, L, K_real, int(0.55 * K_real * L), cfg["KL_SIGMA"], dt, lam)
    ctx, fut = cl.make_test_set(te, K_real, L)
    cor = cl.EDMCorrector(L, D, H, hidden=384, depth=3, M=64, seed=0)
    ck = os.path.join(ckpt_dir, f"edm_real_{name}_{cfg['EDM_STEPS']}.pt")
    if os.path.exists(ck):
        st = torch.load(ck); cor.net.load_state_dict(st["net"]); cor.ema.load_state_dict(st["ema"])
    else:
        cor.fit(W, steps=cfg["EDM_STEPS"], bs=256, seed=0); torch.save(dict(net=cor.net.state_dict(), ema=cor.ema.state_dict()), ck)
    pred = make_predictor(D, W)
    out = {}
    s0 = cfg["SIGMA_GRID"][-1]
    arms = {"real": fut,
            "panda": cl.closed_loop(pred.predict_batch, ctx, K_real, L, h_len=H),
            "panda+ode": cl.closed_loop(pred.predict_batch, ctx, K_real, L, h_len=H,
                                        correct=lambda fl, h, k: cor.correct(fl, h, mode="ode", sigma0=s0, seed=7 + k)),
            "parrot": parrot_batch(ctx, K_real * L, cfg["PARROT_E"])}
    if D > 1:
        arms["dynabase"] = dynabase_batch(ctx, K_real * L, cfg["DYNABASE_ALPHA"])
    for arm, roll in arms.items():
        m = ref.metrics(roll, fut, ctx)
        out[arm] = m
        print(f"  {name:10s} {arm:10s} KLtail {m['kl_tail'].mean():6.2f} | Heltail {m['hel_tail'].mean():.3f} | NNDtail {m['nnd_tail'].mean():6.2f} | "
              f"copy {m['copy'].mean():.2f} | MAEc12 {m['mae_c12'].mean():.3f}")
    return out
