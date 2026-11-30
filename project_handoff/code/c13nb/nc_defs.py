
# ============================ NON-CHAOTIC / REAL-DATA LONG-HORIZON MAE TEST (inference only; nets trained on chaotic A1-A3 only => TRANSFER test) ============================
# Question: do the Stage-1/arm-RC nets give better LONG-HORIZON POINTWISE forecasts (MAE) than raw Panda and cheap baselines on non-chaotic data?
# Pre-stated readings (written before any number):
#  N1  a net arm (R, W2mean, RCmean, R_ens; per-tag) beats ALL of {hold, ridge-AR, seasonal-naive, seasonal-mean} on mean MAE at h336 AND h720 on >=3 of 4 ETT sets, for >=2 of the 3 tags -> nets add pointwise value on real data beyond cheap baselines.
#  N2  (do-no-harm vs Panda) best-of-tags R MAE <= 1.03x chained Panda at h96, h336, h720 on >=3 of 4 ETT sets.   N3 (gain) <= 0.95x at h336 and h720 on >=3 of 4.
#  N4  synthetic regular/periodic systems (30 variants incl. obs-noise): R (tag-median) <= min(ar, panda) at h336 and h720 on >=60% of systems.
#  Anything else = no support for pointwise transfer. Units: ETT = train-standardised; synthetic = context-sd.  One seed per tag, tags are DIFFERENT training systems (not seeds), windows overlap (indicative only).
import pandas as pd, json, glob
NC_DRY = os.environ.get("NC_DRY", "0") == "1"; NC_K = int(os.environ.get("NC_K", "6")); K2 = NC_K; TT = K2 * 128
NC_TAGS = os.environ.get("NC_TAGS", "A1,A2,A3").split(","); NC_NWIN = int(os.environ.get("NC_NWIN", "16")); NC_SETS = os.environ.get("NC_SETS", "ETTh1,ETTh2,ETTm1,ETTm2,SYN").split(",")
HZS = [h for h in (96, 192, 336, 720) if h <= TT]; OUTN = os.path.join(OUT, os.environ.get("NC_TAG", "nc")); os.makedirs(OUTN, exist_ok=True)
MODELS_NC = {}
def load_ett(name):
    for d in ("realdata", "real", os.path.join("c9data", "real")):
        p = os.path.join(d, name + ".csv")
        if os.path.exists(p): return pd.read_csv(p).iloc[:, 1:].to_numpy(np.float32)
    return None
def acf_period(c, lo=4, hi=256):
    z = c - c.mean(); f = np.fft.rfft(z, 2 * len(z)); a = np.fft.irfft(f * np.conj(f))[:len(z)]; a = a / (a[0] + 1e-12); return int(lo + np.argmax(a[lo:hi]))
def seasonal(ctx, p, k, mean):
    kk = max(1, min(k, 512 // p)); last = ctx[:, -kk * p:].reshape(len(ctx), kk, p); per = last.mean(1) if mean else last[:, -1]; return np.tile(per, (1, TT // p + 1))[:, :TT]
def build_set(name):
    """return ctx [N,512], fut [N,TT], sr [N] (scale back to reporting units), grp [N], per [N] seasonal period"""
    rng = np.random.default_rng(5)
    if name.startswith("ETT"):
        X = load_ett(name)
        if X is None: return None
        u = 4 if name.startswith("ETTm") else 1; tr = 12 * 30 * 24 * u; va = 4 * 30 * 24 * u; te = 4 * 30 * 24 * u; sd_tr = X[:tr].std(0) + 1e-6; seg = X[tr + va - 512: tr + va + te]
        starts = np.linspace(0, len(seg) - 512 - TT, NC_NWIN if not NC_DRY else 2).astype(int); C, F, S, G, P = [], [], [], [], []
        for c in range(X.shape[1]):
            for s in starts:
                w = seg[s:s + 512 + TT, c].astype(np.float64); mu, sg = w[:512].mean(), w[:512].std() + 1e-6; C.append((w[:512] - mu) / sg); F.append((w[512:] - mu) / sg); S.append(sg / sd_tr[c]); G.append(name); P.append(24 if u == 1 else 96)
        return np.array(C, np.float32), np.array(F, np.float32), np.array(S, np.float32), np.array(G), np.array(P)
    mp = None
    for d in (os.path.join("c9data", "pool_nc"), "pool_nc"):
        if os.path.exists(os.path.join(d, "nc_meta.json")): mp = d
    meta = [r for r in json.load(open(os.path.join(mp, "nc_meta.json"))) if r["regular"]]; C, F, S, G, P = [], [], [], [], []
    for r in (meta[:2] if NC_DRY else meta):
        X = np.load(os.path.join(mp, f"ncsys_{r['name']}.npz"))["X"]
        for i in range(min(len(X), 12 if not NC_DRY else 2)):
            s0 = int(rng.integers(0, X.shape[1] - 512 - TT)); w = X[i, s0:s0 + 512 + TT, 0].astype(np.float64); mu, sg = w[:512].mean(), w[:512].std() + 1e-6
            C.append((w[:512] - mu) / sg); F.append((w[512:] - mu) / sg); S.append(1.0); G.append(r["name"]); P.append(acf_period((w[:512] - mu) / sg))
    return np.array(C, np.float32), np.array(F, np.float32), np.array(S, np.float32), np.array(G), np.array(P)
