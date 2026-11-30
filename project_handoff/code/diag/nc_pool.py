"""nc_pool.py -- NON-chaotic strata with measured (not assumed) Lyapunov label.  Output dir/ncsys_{name}.npz (X [n,4096,D], meta in nc_meta.json).
Strata: (A) classical regular ODEs (limit cycles, quasi-periodic, damped-driven), (B) chaotic dysts systems moved to periodic parameter windows (same structure, different regime),
(C) noisy-observation variants (observation noise 5%,20% of std) of regular systems.  Every system gets a direct Benettin lambda*period; regular if |lam|*period < 0.05."""
import sys, os, json, numpy as np
from scipy.integrate import solve_ivp
NSTEP = 4096
def vdp(mu): return lambda t, x: np.array([x[1], mu * (1 - x[0] ** 2) * x[1] - x[0]])
def brus(a, b): return lambda t, x: np.array([a + x[0] ** 2 * x[1] - (b + 1) * x[0], b * x[0] - x[0] ** 2 * x[1]])
def fhn(I): return lambda t, x: np.array([x[0] - x[0] ** 3 / 3 - x[1] + I, 0.08 * (x[0] + 0.7 - 0.8 * x[1])])
def lv(): return lambda t, x: np.array([x[0] * (1 - x[1]), x[1] * (x[0] - 1) * 0.8, 0.0 * x[2] + 0.5 * (x[0] - x[2])])
def quasi(w1, w2): return lambda t, x: np.array([-w1 * x[1], w1 * x[0], -w2 * x[3], w2 * x[2]])[:4]  # two decoupled oscillators, readout 3 mixes
def duff_damped(): return lambda t, x: np.array([x[1], -0.2 * x[1] + x[0] - x[0] ** 3 + 0.2 * np.cos(x[2]), 1.0])  # forced, damped (periodic regime)
def lorenz(r): return lambda t, x: np.array([10 * (x[1] - x[0]), x[0] * (r - x[2]) - x[1], x[0] * x[1] - 8 / 3 * x[2]])
def rossler(a): return lambda t, x: np.array([-x[1] - x[2], x[0] + a * x[1], 0.2 + x[2] * (x[0] - 5.7)])
def chen_p(): return lambda t, x: np.array([35 * (x[1] - x[0]), (28 - 35) * x[0] - x[0] * x[2] + 28 * x[1], x[0] * x[1] - 3 * x[2]])
def coupled_osc(): return lambda t, x: np.array([x[1], -x[0] - 0.05 * (x[0] - x[2]), x[3], -1.3 * x[2] - 0.05 * (x[2] - x[0])])
SYS = {  # name: (rhs, ic, period_guess, readout cols)
 "vdp_mu1": (vdp(1.0), [2, 0], 6.7, [0, 1]), "vdp_mu4": (vdp(4.0), [2, 0], 11.0, [0, 1]), "brusselator": (brus(1.0, 3.0), [1, 3], 7.0, [0, 1]),
 "fhn_osc": (fhn(0.5), [0, 0], 40.0, [0, 1]), "lotka_volterra3": (lv(), [0.5, 0.5, 0.5], 6.5, [0, 1, 2]),
 "coupled_osc": (coupled_osc(), [1, 0, 0.5, 0], 6.0, [0, 2]), "lorenz_rho100": (lorenz(100.0), [10, 10, 100], 0.8, [0, 1, 2]),
 "lorenz_rho160": (lorenz(160.0), [10, 10, 150], 0.7, [0, 1, 2]), "rossler_a0.1": (rossler(0.1), [1, 1, 0], 6.0, [0, 1, 2]), "rossler_a0.15": (rossler(0.15), [1, 1, 0], 6.0, [0, 1, 2]),
}
def lam_direct(f, ic, per, rng, n_seg=300):
    x = solve_ivp(f, (0, 10 * per), ic, method="LSODA", rtol=1e-9, atol=1e-11).y[:, -1]
    d0 = 1e-7 * max(1.0, np.linalg.norm(x)); u = rng.standard_normal(len(x)); y = x + d0 * u / np.linalg.norm(u); dt = per / 4; L = []
    for _ in range(n_seg):
        x = solve_ivp(f, (0, dt), x, method="LSODA", rtol=1e-10, atol=1e-12).y[:, -1]; y = solve_ivp(f, (0, dt), y, method="LSODA", rtol=1e-10, atol=1e-12).y[:, -1]
        d = np.linalg.norm(y - x); L.append(np.log(d / d0)); y = x + (y - x) * d0 / d
    return float(np.sum(L) / (len(L) * dt))
def build(out, n_traj=12, seed=0):
    os.makedirs(out, exist_ok=True); rng = np.random.default_rng(seed); meta = []
    for name, (f, ic, per, cols) in SYS.items():
        ic = np.array(ic, float); lam = lam_direct(f, ic, per, rng); dt = per / 40.0
        X = []
        for i in range(n_traj):
            x0 = ic * (1 + 0.05 * rng.standard_normal(len(ic))) + 0.05 * rng.standard_normal(len(ic))
            t = (np.arange(NSTEP) + int(20 * 40)) * dt
            X.append(solve_ivp(f, (0, t[-1] + dt), x0, t_eval=t, method="LSODA", rtol=1e-9, atol=1e-11).y.T[:, cols])
        X = np.stack(X).astype(np.float32)
        if X.shape[-1] > 3: X = X[..., :3]
        for tag, nz in (("", 0.0), ("_obsnoise5", 0.05), ("_obsnoise20", 0.20)):
            Y = X + nz * X.std(1, keepdims=True) * rng.standard_normal(X.shape).astype(np.float32)
            np.savez_compressed(os.path.join(out, f"ncsys_{name}{tag}.npz"), X=Y)
            meta.append(dict(name=name + tag, base=name, lam=lam, lam_period=lam * per, ppp=40, D=Y.shape[-1], obs_noise=nz, regular=bool(abs(lam) * per < 0.05)))
        print(name, f"lam={lam:.4f} lam*period={lam*per:.3f}", flush=True)
    json.dump(meta, open(os.path.join(out, "nc_meta.json"), "w"), indent=1)
if __name__ == "__main__": build(sys.argv[1])
