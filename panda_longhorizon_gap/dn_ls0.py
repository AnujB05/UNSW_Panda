# LS2 step S0: do the candidate scores separate processes with equal marginal and (approximately) equal spectrum but different dependence?
# Pre-registered 2026-11-27 (Loss-comparison-LS2-proper-scores-preregistration, section S0). Unconditional test: obs ~ TRUE process, forecast ensembles from TRUE (independent draws) vs WRONG (IAAFT / shuffled copies of fresh true draws).
import os, sys, time
import numpy as np, pandas as pd, torch
import dn_ls_scores as Z
OUT = os.path.join("results_confirm13", "ls"); os.makedirs(OUT, exist_ok=True)
DRY = os.environ.get("LS_DRY", "0") == "1"; NOBS = 40 if DRY else 600; K = 8 if DRY else 16; T = 384; NIT = 20 if DRY else 100
def log(*a): print(*a, flush=True)
def gen_saw(n, rng):
    f = rng.uniform(0.02, 0.06, (n, 1)); ph = rng.uniform(0, 1, (n, 1)); t = np.arange(T)[None]; u = (ph + f * t) % 1.0
    return (u * 2 - 1) + 0.15 * rng.standard_normal((n, T))
def gen_lorenz(n, rng):
    s = np.array([10.0, 28.0, 8 / 3]); z = rng.standard_normal((n, 3)) * 5 + np.array([0, 0, 25.0])
    def f(z): return np.stack([s[0] * (z[:, 1] - z[:, 0]), z[:, 0] * (s[1] - z[:, 2]) - z[:, 1], z[:, 0] * z[:, 1] - s[2] * z[:, 2]], 1)
    def rk(z, h=0.01):
        k1 = f(z); k2 = f(z + h / 2 * k1); k3 = f(z + h / 2 * k2); k4 = f(z + h * k3); return z + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    for _ in range(2000): z = rk(z)
    out = np.empty((n, T))
    for t in range(T):
        for _ in range(3): z = rk(z)
        out[:, t] = z[:, 0]
    return out
def gen_ar(n, rng):
    x = np.zeros((n, T + 200)); e = rng.standard_normal((n, T + 200))
    for t in range(1, T + 200): x[:, t] = 0.9 * x[:, t - 1] + e[:, t]
    return x[:, 200:]
PAIRS = {"saw_vs_IAAFT": (gen_saw, "iaaft"), "lorenz_vs_IAAFT": (gen_lorenz, "iaaft"), "AR1_vs_shuffled": (gen_ar, "shuffle")}
def boot(d, rng, B=2000):
    idx = rng.integers(0, len(d), (B, len(d))); m = d[idx].mean(1); return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
def main():
    t0 = time.time(); rows = []; edges = Z.band_edges(T); pairs = Z.vario_pairs(T, 64 if not DRY else 16, 0); brng = np.random.default_rng(5)
    for pn, (gen, kind) in PAIRS.items():
        rng = np.random.default_rng(abs(hash(pn)) % (2 ** 31) if False else {"saw_vs_IAAFT": 11, "lorenz_vs_IAAFT": 12, "AR1_vs_shuffled": 13}[pn])
        obs = gen(NOBS, rng); tru = gen(NOBS * K, rng); src = gen(NOBS * K, rng); mu, sd = obs.mean(), obs.std(); obs, tru, src = [(a - mu) / sd for a in (obs, tru, src)]
        wrong = Z.iaaft(src, rng, NIT) if kind == "iaaft" else rng.permuted(src, axis=1)
        log(f"[{pn}] data+surrogates {time.time() - t0:.0f}s")
        f32 = lambda a: torch.as_tensor(a, dtype=torch.float32); y = f32(obs); Xt = f32(tru).reshape(NOBS, K, T); Xw = f32(wrong).reshape(NOBS, K, T)
        S = {n: Z.median_scale(obs, n) for n in ("raw", "diff", "pool8")}
        M = {"crps": lambda X, y: Z.crps(X, y), "patch_es": lambda X, y: Z.patch_es(X, y), "full_es": lambda X, y: Z.full_es(X, y), "kernel_raw": lambda X, y: Z.kernel_score(X, y, S["raw"], "raw"),
             "kernel_all": lambda X, y: Z.kernel_all(X, y, S), "variogram": lambda X, y: Z.vario_score(X, y, pairs), "stat_A(1 draw)": lambda X, y: Z.stat_loss(X[:, 0], y, edges)}
        for mn, fn in M.items():
            with torch.no_grad(): st = torch.cat([fn(Xt[i:i + 50], y[i:i + 50]) for i in range(0, NOBS, 50)]).numpy(); sw = torch.cat([fn(Xw[i:i + 50], y[i:i + 50]) for i in range(0, NOBS, 50)]).numpy()
            d = sw - st; lo, hi = boot(d, brng); rows.append(dict(pair=pn, score=mn, mean_true=float(st.mean()), mean_wrong=float(sw.mean()), delta=float(d.mean()), ci_lo=lo, ci_hi=hi, rel_gap=float(d.mean() / abs(sw.mean())), S0_OK=bool(lo > 0)))
            log(f"  {pn:18s} {mn:15s} true {st.mean():9.4f} wrong {sw.mean():9.4f} delta {d.mean():9.4f} [{lo:8.4f},{hi:8.4f}] rel {d.mean() / abs(sw.mean()):6.3f} OK={lo > 0}")
        pd.DataFrame(rows).to_csv(os.path.join(OUT, "s0_rows.csv" if not DRY else "s0_rows_dry.csv"), index=False)
    log(f"s0 DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
