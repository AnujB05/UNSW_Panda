"""
diag_nonchaos.py -- Is there a long-horizon rollout gap OUTSIDE chaos?  (No corrector involved: this only measures frozen forecasters.)

Question: do frozen foundation models (Panda, Chronos) degrade in closed-loop long rollouts (28 chunks x 128 = 3584 steps) on series
that are periodic, quasi-periodic, noise-driven, noisy-chaotic?  H1 general collapse | H2 chaos-specific | H3 other failure (phase/amplitude drift).
Metrics (tail = last 2048 steps, per series, all in context-normalised units): std ratio, PSD Hellinger^2, ACF distance, marginal W1,
per-chunk MSE and std ratio (when does collapse start), DCT-band energy ratio (which frequencies are lost).
Noise floors compare the first and last 2048 steps of the same REAL continuation (so a stochastic series is not penalised for being random).
Uses corrlib / lhlib from the long-horizon folder (same directory).
"""
import numpy as np, time
from scipy.signal import welch
from scipy.stats import wasserstein_distance
from scipy.fft import dct
import corrlib as cl, lhlib as lh

L, K, CTX, TAIL = 128, 28, 512, 2048
NSTEP = CTX + K * L          # 4096


# ---------------------------------------------------------------- synthetic suite ----------------------------------------------------
def _sine(rng, n, noise):
    t = np.arange(n)
    per = rng.uniform(40, 60); ph = rng.uniform(0, 2 * np.pi)
    return np.sin(2 * np.pi * t / per + ph) + noise * rng.normal(size=n)

def make_suite(n_series=12, seed=0):
    """name -> array [n_series, NSTEP, D].  All series are stationary except 'seasonal_trend' (a deliberate stress case)."""
    rng = np.random.default_rng(seed)
    out = {}
    out["sine_clean"] = np.stack([_sine(rng, NSTEP, 0.0) for _ in range(n_series)])[..., None]
    out["sine_noisy"] = np.stack([_sine(rng, NSTEP, 0.3) for _ in range(n_series)])[..., None]
    qp = []
    for _ in range(n_series):
        t = np.arange(NSTEP); p1, p2 = rng.uniform(0, 2 * np.pi, 2); w1 = 2 * np.pi / rng.uniform(30, 50)
        qp.append(np.sin(w1 * t + p1) + 0.6 * np.sin(w1 * 1.6180339887 * t + p2) + 0.05 * rng.normal(size=NSTEP))
    out["quasi_periodic"] = np.stack(qp)[..., None]
    def ar(coefs, n, burn=2000):
        e = rng.normal(size=n + burn); x = np.zeros(n + burn); p = len(coefs)
        for i in range(p, n + burn): x[i] = np.dot(coefs, x[i - p:i][::-1]) + e[i]
        return x[burn:]
    out["ar1_slow"] = np.stack([ar([0.97], NSTEP) for _ in range(n_series)])[..., None]
    r, per = 0.985, 40.0
    out["ar2_stochastic_cycle"] = np.stack([ar([2 * r * np.cos(2 * np.pi / per), -r * r], NSTEP) for _ in range(n_series)])[..., None]
    t = np.arange(NSTEP)
    out["seasonal_trend"] = np.stack([0.002 * t + np.sin(2 * np.pi * t / 24 + rng.uniform(0, 6.28)) + 0.2 * rng.normal(size=NSTEP)
                                      for _ in range(n_series)])[..., None]
    lz = cl.simulate("lorenz63", n_series, NSTEP, seed)                      # [n, NSTEP, 3]
    sd = lz.std((0, 1), keepdims=True)
    out["lorenz_obs_noise"] = lz + 0.15 * sd * rng.normal(size=lz.shape)      # 15% observation noise
    return {k: v.astype(np.float32) for k, v in out.items()}


# ---------------------------------------------------------------- metrics -----------------------------------------------------------
def acf(x, nlag=100):
    x = x - x.mean(); d = (x * x).sum() + 1e-12
    return np.array([(x[:len(x) - k] * x[k:]).sum() / d for k in range(nlag)])

def tail_stats(a, b, nperseg=256):
    """a, b: [T, D] tails of an arm and of a real series.  Returns std ratio, psd hellinger^2, acf distance, marginal W1 (mean over channels)."""
    D = a.shape[1]
    sr = float(np.mean(a.std(0) / (b.std(0) + 1e-9)))
    hel = lh.hellinger2(lh._psd(a, nperseg), lh._psd(b, nperseg))
    ad = float(np.mean([np.abs(acf(a[:, d]) - acf(b[:, d])).mean() for d in range(D)]))
    w1 = float(np.mean([wasserstein_distance(a[:, d], b[:, d]) for d in range(D)]))
    return dict(std_ratio=sr, psd_hel2=hel, acf_dist=ad, w1=w1)

def band_energy(roll, ctx, nb=8):
    """Mean DCT energy per band (nb bands over the L coefficients) of each chunk minus its start value (chunks 5..K).  roll [B,K*L,D]."""
    B, T, D = roll.shape
    start = np.concatenate([ctx[:, -1:, :], roll[:, L - 1:-1:L, :][:, : K - 1, :]], 1)       # last value before each chunk
    out = np.zeros((B, K, nb))
    for k in range(K):
        ch = roll[:, k * L:(k + 1) * L, :] - start[:, k:k + 1, :]
        c = dct(ch, axis=1, norm="ortho") ** 2                                                # [B,L,D]
        out[:, k] = c.mean(2).reshape(B, nb, L // nb).sum(2)
    return out[:, 4:].mean(1)                                                                # [B, nb]


# ---------------------------------------------------------------- runner ------------------------------------------------------------
def run_suite(suite, predictors, parrot_E=48, names=None, log=print, cache_dir=None):
    """predictors: dict arm_name -> predict_batch(ctx[B,T,D]) -> [B,L,D]  (e.g. {'panda': PandaPredictor(..).predict_batch}).
    Returns (rows, extras).  rows: list of dict(system, arm, + metrics).  extras[system][arm] = dict(chunk_mse, chunk_std_ratio, band_ratio)."""
    import os, pickle
    rows, extras = [], {}
    if cache_dir: os.makedirs(cache_dir, exist_ok=True)
    for name, arr in suite.items():
        if names and name not in names: continue
        key = (name, tuple(sorted(predictors)), tuple(arr.shape), float(np.round(arr[..., :16].sum(), 3)))   # system, arms, shape, data fingerprint
        cpath = os.path.join(cache_dir, f"{name}.pkl") if cache_dir else None
        if cpath and os.path.exists(cpath):
            try:
                ck = pickle.load(open(cpath, "rb"))
                if ck["key"] == key:
                    rows += ck["rows"]; extras[name] = ck["extras"]; log(f"{name:22s} loaded from checkpoint"); continue
                log(f"{name:22s} checkpoint is for different arms/data -> recomputing")
            except Exception as e:
                log(f"{name:22s} checkpoint unreadable ({e}) -> recomputing")
        rows_sys = []
        ctx, fut = cl.make_test_set(arr, K, L)                      # normalised by context stats; fut = real continuation [n, K*L, D]
        n, T, D = fut.shape
        arms = {"real": fut}
        fp = float(np.round(arr[..., :16].sum(), 3))
        def _cached(arm, compute):
            rp = os.path.join(cache_dir, "rolls", f"{name}__{arm}.npz") if cache_dir else None
            if rp and os.path.exists(rp):
                try:
                    z = np.load(rp)
                    if float(z["fp"]) == fp and z["roll"].shape == fut.shape:
                        log(f"{name:22s} {arm:8s} rollout loaded from cache"); return z["roll"]
                except Exception: pass
            t0 = time.time(); roll = compute(); log(f"{name:22s} {arm:8s} rollout done in {time.time() - t0:.0f}s")
            if rp:
                os.makedirs(os.path.dirname(rp), exist_ok=True); np.savez(rp + ".tmp.npz", roll=roll, fp=fp); os.replace(rp + ".tmp.npz", rp)
            return roll
        def _timed(fn, arm):
            st = {"i": 0, "t0": time.time()}
            def w(x):
                if st["i"] % 7 == 0:
                    el = time.time() - st["t0"]
                    log(f"    {name} {arm}: chunk {st['i']}/{K}  elapsed {el:.0f}s" + (f"  ETA ~{el / st['i'] * (K - st['i']):.0f}s" if st["i"] else ""))
                st["i"] += 1
                return fn(x)
            return w
        for arm, fn in predictors.items():
            arms[arm] = _cached(arm, lambda fn=fn, arm=arm: cl.closed_loop(_timed(fn, arm), ctx, K, L, h_len=32))
        arms["parrot"] = _cached("parrot", lambda: lh.parrot_batch(ctx, K * L, parrot_E))
        # noise floor: the SAME real series, first TAIL steps of the continuation vs last TAIL steps (finite-sample variation; for a
        # non-stationary series like seasonal_trend the floor is large, which is informative)
        fl = [tail_stats(fut[i, :TAIL], fut[i, -TAIL:]) for i in range(n)]
        floor = {k: float(np.mean([f[k] for f in fl])) for k in fl[0]}
        rows_sys.append(dict(system=name, arm="real_vs_real(floor)", **floor))
        extras[name] = {}
        for arm, roll in arms.items():
            if arm == "real": continue
            ms = [tail_stats(roll[i, -TAIL:], fut[i, -TAIL:]) for i in range(n)]
            m = {k: float(np.mean([x[k] for x in ms])) for k in ms[0]}
            mse = ((roll - fut) ** 2).reshape(n, K, L, D).mean((0, 2, 3))              # per-chunk MSE vs the real continuation
            csr = np.array([np.mean(roll[:, k * L:(k + 1) * L].std(1) / (fut[:, k * L:(k + 1) * L].std(1) + 1e-9)) for k in range(K)])
            br = band_energy(roll, ctx) / (band_energy(fut, ctx) + 1e-12)
            m["mse_chunk1"], m["mse_chunk28"] = float(mse[0]), float(mse[-1])
            rows_sys.append(dict(system=name, arm=arm, **m))
            extras[name][arm] = dict(chunk_mse=mse, chunk_std_ratio=csr, band_ratio=br.mean(0))
            log(f"  {name:22s} {arm:8s} std_ratio {m['std_ratio']:.2f} | psd_hel2 {m['psd_hel2']:.3f} (floor {floor['psd_hel2']:.3f}) | "
                f"acf {m['acf_dist']:.3f} (floor {floor['acf_dist']:.3f}) | W1 {m['w1']:.3f} | mse c1 {mse[0]:.2f} c28 {mse[-1]:.2f}")
        rows += rows_sys
        if cpath:
            tmp = cpath + ".tmp"; pickle.dump(dict(key=key, rows=rows_sys, extras=extras[name]), open(tmp, "wb")); os.replace(tmp, cpath)   # atomic write
            log(f"{name:22s} checkpoint saved")
    return rows, extras

def verdict(rows, std_thr=0.7, hel_mult=3.0):
    """Mechanical flag: 'gap' if the arm's tail std ratio < std_thr OR its PSD Hellinger^2 > hel_mult x the real-vs-real floor.  A flag, not a conclusion."""
    floors = {r["system"]: r for r in rows if r["arm"].startswith("real_vs_real")}
    out = []
    for r in rows:
        if r["arm"].startswith("real_vs_real"): continue
        f = floors[r["system"]]
        out.append((r["system"], r["arm"], r["std_ratio"] < std_thr, r["psd_hel2"] > hel_mult * max(f["psd_hel2"], 1e-4)))
    return out


def load_real_csv(path, cols=None, n_series=12, stride=1024, max_d=3):
    """Cut one long real series (CSV, e.g. ETTh1, Electricity, Weather) into overlapping windows of NSTEP samples.  Windows overlap, so they are
    NOT independent: report this.  cols: list of column names/indices (default: first max_d numeric columns, 'date' dropped)."""
    import pandas as pd
    df = pd.read_csv(path)
    df = df.select_dtypes(include=[np.number]) if cols is None else df[cols]
    x = df.values[:, :max_d].astype(np.float32)
    starts = list(range(0, len(x) - NSTEP + 1, stride))[:n_series]
    if not starts: raise ValueError(f"series too short: {len(x)} < {NSTEP}")
    return np.stack([x[s:s + NSTEP] for s in starts])


class ChronosAdapter:
    """Chronos wrapper robust to API versions: tries predict_quantiles(inputs=..) then (context=..), then predict(x, ..) samples -> median.
    Chronos-T5 returns quantiles [N, L, Q] (median taken) or samples [N, S, L]."""
    name = "chronos"

    def __init__(self, pipe, L=128, ctx_len=512, num_samples=8):
        import torch
        self.torch, self.pipe, self.L, self.c, self.ns = torch, pipe, L, ctx_len, num_samples
        self.n_calls, self.t_total, self.mode = 0, 0.0, None

    def _forward(self, x):
        torch, pipe, L = self.torch, self.pipe, self.L
        last = None
        for kw in ("inputs", "context"):
            for extra in ({"num_samples": self.ns}, {}):
                try:
                    q, _ = pipe.predict_quantiles(**{kw: x}, prediction_length=L, quantile_levels=[0.5], **extra)
                    self.mode = f"predict_quantiles({kw}=, {list(extra) or 'default samples'})"
                    return q[..., 0]
                except TypeError as e:
                    last = e
        try:
            s = pipe.predict(x, prediction_length=L)                    # positional first argument
            self.mode = "predict(x) samples -> median"
            return s.median(dim=1).values
        except TypeError as e:
            raise TypeError(f"no Chronos call signature worked; last errors: {last} | {e}")

    def predict_batch(self, ctx):
        torch = self.torch
        B, T, D = ctx.shape
        x = torch.tensor(np.ascontiguousarray(ctx[:, -self.c:, :].transpose(0, 2, 1).reshape(B * D, -1)), dtype=torch.float32)
        t0 = time.time()
        with torch.no_grad():
            out = self._forward(x)
        self.t_total += time.time() - t0; self.n_calls += B
        out = out.detach().cpu().numpy().reshape(B, D, self.L).transpose(0, 2, 1)
        return out.astype(np.float32)
