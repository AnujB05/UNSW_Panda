# Gap check (steps 3 and 4 of the plan, 2026-11-25).  INFERENCE ONLY, no training, test split untouched, dev systems only.
# Question: on long chained rollouts (768 steps = 6 chunks of 128, context 512), where does Panda stand against cheap baselines?
#   data sets: T1 = chaotic dev systems (suite.load_T1), WEATHER (Jena, last 20% of the year), ETT x4 (same test slice as suite.load_T3; this is a REPRODUCTION CHECK of the earlier seasonal-mean result).
#   arms: panda (chained), hold, zero (= context mean, climatology reference), ar16 (per-window AR(16), chained), seasonal_naive / seasonal_mean (non-chaotic sets only, period 144 weather, 24 ETTh, 96 ETTm),
#         iaaft_ctx (IAAFT surrogate of the context, 3 seeds), panda_h3_iaaft (Panda for the first 384 steps, then IAAFT surrogate, 3 seeds).
#   metrics per window, then mean per series/system, then MEDIAN over series: MAE at h96/192/336/720 (context-sd units), spread ratio std(pred[336:])/std(true[336:]),
#           psd_dist = mean |log10(PSD_pred/PSD_true)| over Welch bins of steps 336-768 (nperseg 128, overlap 64, ratio clipped to +-4 decades),
#           marg_dist = 1-D Wasserstein distance between marginals of pred[336:] and true[336:], vpt = first step where the 16-step moving mean of |err| exceeds 0.5 (cap 768).
# Pre-stated readings (written before any number; units: dataset-level medians over series/systems):
#   G1 (chaotic headroom is distributional, not pointwise): on T1, zero-predictor MAE at h336 within 10% of Panda MAE (saturation) AND psd_dist(panda) >= 2x psd_dist(iaaft_ctx).
#   G2 (a surrogate hand-off already fixes the distribution): on T1 psd_dist(panda_h3_iaaft) <= 0.5 x psd_dist(panda) AND MAE at h96 of panda_h3_iaaft equals panda's (identical by construction).
#   G3 (reproduction): on ETT, seasonal_mean MAE at h336 < Panda on >= 3 of 4 sets (earlier finding 0.84/0.93/0.79/0.98).  If this fails the script/protocol differs from the earlier one and weather conclusions are not comparable.
#   G4 (weather headroom): a cheap baseline (best of seasonal_mean, seasonal_naive, ar16) has MAE <= 0.97 x Panda at h336 AND h720 on the weather median, and beats Panda on >= 60% of the 21 channels at h336.  Otherwise: no headroom shown for weather under this protocol.
# Expectations stated now: G1 medium (55%), G2 medium-high (70%), G3 medium-high (70%), G4 low-medium (35%).
# Caveats: windows overlap within a series; 3 trajectories x 4 windows per chaotic system; one Panda; seasonal periods hand-set; surrogate seams not smoothed (crude, same as Stage 2).
import os, sys, time, math
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "gapcheck"))
os.environ.setdefault("SUITE_THREADS", "1")
import numpy as np, pandas as pd
from scipy.signal import welch
from scipy.stats import wasserstein_distance
import suite as S
C, H, TT = S.C, S.H, 768; NK = TT // H; HZ = [96, 192, 336, 720]
OUTD = os.environ["SUITE_OUT"]; os.makedirs(OUTD, exist_ok=True)
FAST = os.environ.get("GAP_FAST", "0") == "1"
NTRAJ = 1 if FAST else int(os.environ.get("GAP_NTRAJ", "3")); NPER_T1 = 2 if FAST else int(os.environ.get("GAP_NPER_T1", "4")); NPER_REAL = 2 if FAST else int(os.environ.get("GAP_NPER_REAL", "8"))
SEEDS = (0,) if FAST else (0, 1, 2)
def log(*a): print(*a, flush=True)
# ------------------------------------------------------------------ surrogate (1-D IAAFT, same algorithm as confirm7.iaaft)
def iaaft(x, n_iter=40, seed=0):
    x = np.asarray(x, np.float64); T = len(x); rng = np.random.default_rng(seed); srt = np.sort(x); F = np.fft.rfft(x); amp = np.abs(F)
    ph = rng.uniform(0, 2 * np.pi, len(F)); ph[0] = 0
    if T % 2 == 0: ph[-1] = 0
    y = np.fft.irfft(F * np.exp(1j * ph), n=T)
    for _ in range(n_iter):
        y = srt[np.argsort(np.argsort(y))]; y = np.fft.irfft(amp * np.exp(1j * np.angle(np.fft.rfft(y))), n=T)
    return srt[np.argsort(np.argsort(y))].astype(np.float32)
def iaaft_roll(ctx, n_steps, seed):
    nb = int(math.ceil(n_steps / ctx.shape[1])); return np.stack([np.concatenate([iaaft(c, 40, seed + 31 * i + b) for b in range(nb)])[:n_steps] for i, c in enumerate(ctx)])
# ------------------------------------------------------------------ chained step functions (h = last C steps [n, C])
def s_hold(h): return np.repeat(h[:, -1:], H, 1)
def s_zero(h): return np.zeros((len(h), H), np.float32)
def s_ar16(h, p=16, lam=1e-2):
    out = np.zeros((len(h), H), np.float32)
    for i, x in enumerate(h):
        X = np.stack([x[t - p:t] for t in range(p, len(x))]); y = x[p:]; w = np.linalg.solve(X.T @ X + lam * np.eye(p), X.T @ y); buf = list(x[-p:])
        for k in range(H): v = float(np.dot(w, buf[-p:])); v = min(max(v, -8.0), 8.0); buf.append(v); out[i, k] = v
    return out
def s_seasonal(period, k):
    def f(h):
        K = max(1, min(k, C // period)); tile = np.mean([h[:, C - (j + 1) * period:C - j * period] for j in range(K)], 0)
        return np.stack([tile[:, i % period] for i in range(H)], 1).astype(np.float32)
    return f
def chain(step, x0):
    tr = x0.copy()
    for _ in range(NK): ch = np.clip(np.nan_to_num(step(tr[:, -C:]), nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3).astype(np.float32); tr = np.concatenate([tr, ch], 1)
    return tr[:, C:]
def chain_panda(x0, key):
    f = os.path.join(OUTD, f"panda_chain_{key}.npy")
    if os.path.exists(f) and len(np.load(f)) == len(x0): return np.load(f)
    t0 = time.time(); P = chain(S.panda_batch, x0); np.save(f, P); log(f"  [panda] chained {key}: {len(x0)} windows in {time.time() - t0:.0f}s"); return P
# ------------------------------------------------------------------ metrics
def metrics(P, Y):
    n = len(P); err = np.abs(P - Y); R = {f"mae{h}": err[:, :h].mean(1) for h in HZ}
    R["spread"] = P[:, 336:].std(1) / (Y[:, 336:].std(1) + 1e-6)
    psd, wd, vpt = np.zeros(n), np.zeros(n), np.zeros(n); cs = np.concatenate([np.zeros((n, 1)), np.cumsum(err, 1)], 1); ma = (cs[:, 16:] - cs[:, :-16]) / 16
    for i in range(n):
        _, a = welch(P[i, 336:], nperseg=128, noverlap=64); _, b = welch(Y[i, 336:], nperseg=128, noverlap=64)
        psd[i] = np.clip(np.log10((a[1:] + 1e-6) / (b[1:] + 1e-6)), -4, 4).__abs__().mean(); wd[i] = wasserstein_distance(P[i, 336:], Y[i, 336:])
        j = np.where(ma[i] > 0.5)[0]; vpt[i] = j[0] if len(j) else TT
    R["psd"], R["marg"], R["vpt"] = psd, wd, vpt; return R
# ------------------------------------------------------------------ data sets
def ett_slice(nm):
    X = S.load_csv(nm)
    if X is None: return None
    u = 4 if nm.startswith("ETTm") else 1; tr_n, va_n, te_n = 12 * 30 * 24 * u, 4 * 30 * 24 * u, 4 * 30 * 24 * u
    return [(f"{nm}:{c}", X[tr_n + va_n - C:tr_n + va_n + te_n, c][None]) for c in range(X.shape[1])]
def datasets():
    D = {}
    ev = S.load_T1()[2]; idx = lambda n: np.unique(np.linspace(0, n - 1, NTRAJ).astype(int))
    D["T1"] = dict(ev=[(nm, np.atleast_2d(a)[idx(len(np.atleast_2d(a)))]) for nm, a in ev], nper=NPER_T1, period=None)
    X = S.load_csv("weather")
    if X is not None:
        te = X[int(0.8 * len(X)):]; D["weather"] = dict(ev=[(f"weather:{c}", te[:, c][None]) for c in range(te.shape[1])], nper=NPER_REAL, period=144)
    for nm in ("ETTh1", "ETTh2", "ETTm1", "ETTm2"):
        e = ett_slice(nm)
        if e is not None: D[nm] = dict(ev=e, nper=NPER_REAL, period=96 if nm.startswith("ETTm") else 24)
        else: log("missing", nm)
    return D
def main():
    D = datasets(); rows = []; t00 = time.time()
    for dn, d in D.items():
        E = S.eval_windows(d["ev"], d["nper"], np.random.default_rng(7), hor=TT); x = np.concatenate([e[1] for e in E]); y = np.concatenate([e[2] for e in E])[:, :TT]; grp = np.concatenate([[e[0]] * len(e[1]) for e in E])
        log(f"[{dn}] {len(x)} windows, {len(set(grp))} series")
        arms = {"hold": chain(s_hold, x), "zero": chain(s_zero, x), "ar16": chain(s_ar16, x)}
        if d["period"]: arms["seasonal_naive"] = chain(s_seasonal(d["period"], 1), x); arms["seasonal_mean"] = chain(s_seasonal(d["period"], 3), x)
        P = chain_panda(x, dn); arms["panda"] = P
        for sd in SEEDS:
            arms[f"iaaft_ctx_s{sd}"] = iaaft_roll(x, TT, 1000 * sd + 5)
            arms[f"panda_h3_iaaft_s{sd}"] = np.concatenate([P[:, :384], iaaft_roll(x, 384, 1000 * sd + 9)], 1)
        for an, A in arms.items():
            M = metrics(A, y)
            for g in sorted(set(grp)):
                m = grp == g; rows.append(dict(dataset=dn, arm=an, series=g, **{k: float(v[m].mean()) for k, v in M.items()}))
        pd.DataFrame(rows).to_csv(os.path.join(OUTD, "gapcheck_rows.csv"), index=False); log(f"  [{dn}] done, elapsed {time.time() - t00:.0f}s")
    summarise(pd.DataFrame(rows))
def summarise(R):
    R = R.copy(); R["base"] = R.arm.str.replace(r"_s\d+$", "", regex=True); R["seed"] = R.arm.str.extract(r"_s(\d+)$")[0].fillna("-")
    cols = ["mae96", "mae192", "mae336", "mae720", "spread", "psd", "marg", "vpt"]; out = []
    for dn in R.dataset.unique():
        r = R[R.dataset == dn]; med = r.groupby(["base", "seed"])[cols].median().reset_index(); fin = med.groupby("base")[cols].agg(["mean"]); fin.columns = cols
        rng_ = med[med.base.isin(["iaaft_ctx", "panda_h3_iaaft"])].groupby("base")[["psd", "mae336"]].agg(lambda s: s.max() - s.min()).add_suffix("_seedrange")
        pm = r[r.arm == "panda"].set_index("series")["mae336"]; frac = {}
        for b in r.base.unique():
            if b in ("panda",): continue
            a = r[r.arm == (b if b in set(r.arm) else b + "_s0")].set_index("series")["mae336"]; frac[b] = float((a.reindex(pm.index) < pm).mean())
        fin["frac_series_better_than_panda_mae336"] = pd.Series(frac); fin = fin.join(rng_)
        fin["mae336_over_panda"] = fin["mae336"] / fin.loc["panda", "mae336"]; fin["mae720_over_panda"] = fin["mae720"] / fin.loc["panda", "mae720"]
        out.append(f"\n=== {dn}: median over series ({r.series.nunique()}), mean over surrogate seeds ===\n" + fin.round(4).to_string())
    txt = "\n".join(out); log(txt); open(os.path.join(OUTD, "gapcheck_summary.txt"), "w").write(txt)
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "summary": summarise(pd.read_csv(os.path.join(OUTD, "gapcheck_rows.csv")))
    else: main()
