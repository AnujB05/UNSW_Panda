"""lyap_direct.py -- Benettin largest-Lyapunov estimate from the flow itself (replaces db value / 0-1 test as the chaotic-vs-regular label).
Usage: python lyap_direct.py OUT.json name1,name2,...   Reports lam (per time unit), its std over 4 segments, and lam*period."""
import sys, json, signal, numpy as np
from scipy.integrate import solve_ivp
import pool as P
fl = P.fl
def est(name, n_seg=600, seed=0, tmax=60):
    m = getattr(fl, name)(); v = P.DB[name]; per = float(v["period"])
    ic = np.asarray(m.ic, float); sc = np.asarray(v["std"], float); sc = np.where(np.isfinite(sc) & (sc > 0), sc, 1.0)
    rng = np.random.default_rng(seed); f = lambda t, x: np.asarray(m.rhs(x, t), float)
    signal.signal(signal.SIGALRM, P._alarm); signal.alarm(tmax)
    try:
        x = ic + 0.02 * sc * rng.standard_normal(len(ic))
        x = solve_ivp(f, (0, 10 * per), x, method="LSODA", rtol=1e-9, atol=1e-11).y[:, -1]
        d0 = 1e-7 * np.linalg.norm(sc); u = rng.standard_normal(len(ic)); y = x + d0 * u / np.linalg.norm(u)
        dt = per / 4; logs = []
        for _ in range(n_seg):
            x = solve_ivp(f, (0, dt), x, method="LSODA", rtol=1e-10, atol=1e-12).y[:, -1]
            y = solve_ivp(f, (0, dt), y, method="LSODA", rtol=1e-10, atol=1e-12).y[:, -1]
            d = np.linalg.norm(y - x); logs.append(np.log(d / d0)); y = x + (y - x) * d0 / d
    finally:
        signal.alarm(0)
    logs = np.array(logs); seg = np.array_split(logs, 4)
    lam = [s.sum() / (len(s) * dt) for s in seg]
    return dict(name=name, lam_direct=float(np.mean(lam)), lam_sd=float(np.std(lam)), lam_period=float(np.mean(lam) * per), db_lam=float(v["maximum_lyapunov_estimated"]))
if __name__ == "__main__":
    out = []
    for n in sys.argv[2].split(","):
        try: r = est(n)
        except Exception as e: r = dict(name=n, error=str(e)[:80])
        out.append(r); print(r, flush=True); json.dump(out, open(sys.argv[1], "w"))
