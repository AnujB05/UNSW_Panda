"""
pool.py -- build and screen a pool of dynamical systems from dysts for the zero-shot corrector pilot (confirm9).

Phase 1 (this file): for every dysts flow, choose a sampling interval, integrate n_traj trajectories of NSTEP=4096 points,
compute screening statistics and a signature used later for de-duplication.  Nothing here uses Panda.

Sampling rule (so that every system has a comparable "difficulty per chunk" and is not aliased):
    chaotic candidates (db lambda >= 0.02):  dt_s = clip(T_L / (128 * lambda), period/100, period/12)   with T_L = 3 Lyapunov times per 128-step chunk
    others:                                   dt_s = period / 40
Realised covariates are stored: ppp (points per period), chunk_lyap (= 128 * dt_s * lambda), tau_steps (Lyapunov time in steps).

Usage:  python pool.py OUTDIR [n_traj] [max_systems]
"""
import json, math, os, signal, sys, time
import numpy as np
from scipy.integrate import solve_ivp
from scipy.signal import welch
from scipy.stats import kurtosis, skew
import dysts
import dysts.flows as fl

NSTEP, L, CTX = 4096, 128, 512
TARGET_CL = float(os.environ.get('TARGET_CL', 3.0))      # Lyapunov times per 128-step chunk requested for chaotic candidates
ONLY = set(os.environ['ONLY'].split(',')) if os.environ.get('ONLY') else None
DB = json.load(open(os.path.join(os.path.dirname(dysts.__file__), "data", "chaotic_attractors.json")))


def plan(name):
    v = DB[name]
    lam, per = float(v["maximum_lyapunov_estimated"]), float(v["period"])
    if lam >= 0.02:
        dt = float(np.clip(TARGET_CL / (L * lam), per / 100.0, per / 12.0))
    else:
        dt = per / 40.0
    return dict(lam=lam, period=per, dt=dt, ppp=per / dt, chunk_lyap=L * dt * lam, tau_steps=(1.0 / lam) / dt if lam > 0 else float("inf"))


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def integrate(name, n_traj, seed, per_traj_timeout=40):
    m = getattr(fl, name)()
    v, p = DB[name], plan(name)
    rng = np.random.default_rng(seed)
    ic0 = np.asarray(m.ic, float)
    sc = np.asarray(v["std"], float) if v.get("std") is not None else np.ones_like(ic0)
    sc = np.where(np.isfinite(sc) & (sc > 0), sc, 1.0)
    burn_t = max(10.0 * p["period"], (20.0 / p["lam"]) if p["lam"] >= 0.02 else 0.0)
    n_burn = int(math.ceil(burn_t / p["dt"]))
    out = np.empty((n_traj, NSTEP, len(ic0)), np.float32)
    f = lambda t, x: np.asarray(m.rhs(x, t), float)
    signal.signal(signal.SIGALRM, _alarm)
    for i in range(n_traj):
        ic = ic0 + 0.02 * sc * rng.standard_normal(len(ic0))
        t_eval = (n_burn + np.arange(NSTEP)) * p["dt"]
        signal.alarm(per_traj_timeout)
        try:
            sol = solve_ivp(f, (0.0, t_eval[-1] + p["dt"]), ic, t_eval=t_eval, method="LSODA", rtol=1e-8, atol=1e-10)
        finally:
            signal.alarm(0)
        if sol.status != 0 or sol.y.shape[1] != NSTEP:
            raise RuntimeError(f"integration status {sol.status}")
        out[i] = sol.y.T
    return out


def k01(x, seed=0, n_c=12):
    """Gottwald-Melbourne 0-1 test for chaos (K near 1 chaotic, near 0 regular), median over c."""
    N = len(x); ncut = max(N // 10, 10); rng = np.random.default_rng(seed)
    j = np.arange(1, N + 1); Ks = []
    for c in rng.uniform(np.pi / 5, 4 * np.pi / 5, n_c):
        p = np.cumsum(x * np.cos(j * c)); q = np.cumsum(x * np.sin(j * c)); ns = np.arange(1, ncut + 1)
        M = np.array([np.mean((p[n:] - p[:-n]) ** 2 + (q[n:] - q[:-n]) ** 2) for n in ns])
        Dn = M - np.mean(x) ** 2 * (1 - np.cos(ns * c)) / (1 - np.cos(c))
        Ks.append(np.corrcoef(ns, Dn)[0, 1])
    return float(np.median(Ks))


def screen(X, pl):
    """X [n, N, D] raw.  Returns screening stats + signature."""
    n, N, D = X.shape
    st = dict(D=D, finite=bool(np.isfinite(X).all()))
    if not st["finite"]:
        return st, None
    sd = X.std(1)                                                       # [n, D]
    st["min_std_rel"] = float((sd / (np.abs(X).max((1,)) + 1e-12)).min())
    st["max_abs_over_std"] = float((np.abs(X - X.mean(1, keepdims=True)).max(1) / (sd + 1e-12)).max())
    a, b = X[:, : N // 2], X[:, N // 2:]
    st["half_dmean"] = float(np.median(np.abs(a.mean(1) - b.mean(1)) / (sd + 1e-12)))
    st["half_stdratio"] = float(np.median(b.std(1) / (a.std(1) + 1e-12)))
    ch = int(np.argmax(sd.mean(0))); s = max(1, int(round(pl["ppp"] / 8)))
    st["k01"] = float(np.mean([k01(X[i, ::s, ch].astype(float), seed=i) for i in range(min(n, 4))]))
    Z = (X - X.mean(1, keepdims=True)) / (sd[:, None, :] + 1e-12)
    f, P = welch(Z, nperseg=512, axis=1)                                # [n, F, D]
    P = P.mean((0, 2)) + 1e-12
    fb = np.logspace(np.log10(f[1]), np.log10(f[-1]), 24); psd = np.interp(np.log(fb), np.log(f[1:]), np.log(P[1:]))
    st["spec_flat"] = float(np.exp(np.mean(np.log(P[1:]))) / np.mean(P[1:]))
    lags = [1, 2, 4, 8, 16, 32, 64, 128]
    acf = np.array([np.mean((Z[:, :-l] * Z[:, l:])) for l in lags])
    sig = np.concatenate([psd, acf, [float(np.mean(skew(Z.reshape(-1, D), 0))), float(np.mean(kurtosis(Z.reshape(-1, D), 0)))]])
    return st, sig.astype(np.float32)


def work(args):
    name, out_dir, n_traj, seed = args
    rec = dict(name=name, **plan(name))
    v = DB[name]
    rec.update(nonautonomous=bool(v["nonautonomous"]), hamiltonian=bool(v["hamiltonian"]), unbounded=bool(v["unbounded_indices"]), D_db=int(v["embedding_dimension"]))
    t0 = time.time()
    try:
        X = integrate(name, n_traj, seed)
        st, sig = screen(X, rec)
        rec.update(st); rec["ok"] = sig is not None
        if sig is not None:
            np.savez_compressed(os.path.join(out_dir, f"sys_{name}.npz"), X=X, sig=sig)
    except Exception as e:  # noqa
        rec.update(ok=False, error=f"{type(e).__name__}: {e}"[:200])
    rec["secs"] = round(time.time() - t0, 1)
    return rec


if __name__ == "__main__":
    out_dir = sys.argv[1]; n_traj = int(sys.argv[2]) if len(sys.argv) > 2 else 24; mx = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
    os.makedirs(out_dir, exist_ok=True)
    names = [n for n in sorted(DB)[:mx] if ONLY is None or n in ONLY]
    done = {}
    mp = os.path.join(out_dir, "pool_meta.json")
    if os.path.exists(mp):
        done = {r["name"]: r for r in json.load(open(mp))}
    todo = [(nm, out_dir, n_traj, 1000 + i) for i, nm in enumerate(names) if nm not in done]
    from multiprocessing import Pool
    with Pool(2) as pool:
        for rec in pool.imap_unordered(work, todo):
            done[rec["name"]] = rec
            print(f"{rec['name']:32s} ok={rec['ok']} D={rec.get('D')} chunkL={rec['chunk_lyap']:.2f} ppp={rec['ppp']:.0f} k01={rec.get('k01', float('nan')):.2f} {rec['secs']}s {rec.get('error','')}", flush=True)
            json.dump(list(done.values()), open(mp, "w"))
