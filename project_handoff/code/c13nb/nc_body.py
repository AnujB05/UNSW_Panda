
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
MODELS_NC = {t: load_models(t) for t in NC_TAGS}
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
rows = []
for name in NC_SETS:
    bs = build_set(name)
    if bs is None: print(f"  {name}: data not found -> skipped", flush=True); continue
    ctx, fut, sr, grp, per = bs; t0 = time.time(); ROLLN = {}
    def getn(arm):
        if arm in ROLLN: return ROLLN[arm]
        f = os.path.join(OUTN, f"roll_{arm}__{name}.npy")
        if os.path.exists(f): ROLLN[arm] = np.load(f); return ROLLN[arm]
        if arm == "hold": x = chain(lambda h, k: np.repeat(h[:, -1:], 128, 1), ctx)
        elif arm == "ar": x = chain(lambda h, k: v4.fc_ar(h.astype(np.float64)), ctx)
        elif arm == "panda": x = chain(panda_step, ctx)
        elif arm == "iaaft_ctx": x = c7.iaaft_ctx_rollout(ctx[:, :, None], TT, seed=0)[:, :, 0]
        elif arm in ("snaive", "smean"):
            x = np.zeros((len(ctx), TT), np.float32)
            for p in np.unique(per): m_ = per == p; x[m_] = seasonal(ctx[m_], int(p), 7 if p <= 48 else 5, arm == "smean")
        elif arm == "R_ens": x = chain(lambda h, k: np.mean([MODELS_NC[t][0].predict(h) for t in NC_TAGS], 0), ctx)
        else:
            kind, tag = arm.split("_", 1); R_, W_, C_ = MODELS_NC[tag]
            if kind == "R": x = chain(lambda h, k: R_.predict(h), ctx)
            elif kind == "W2m": x = chain(lambda h, k: W_.sample(h, None, n=5, seed=100 + k).mean(0), ctx)
            elif kind == "RCm": x = chain(lambda h, k: C_.predict_mean(h, R_.predict(h)), ctx)
            else: raise ValueError(arm)
        x = x[:, :TT].astype(np.float32); np.save(f, x); ROLLN[arm] = x; return x
    arms = ["hold", "ar", "snaive", "smean", "panda", "iaaft_ctx", "R_ens"] + [f"{k}_{t}" for t in NC_TAGS for k in ("R", "W2m", "RCm")]
    for a in arms:
        try: x = getn(a)
        except Exception as e: print(f"  FAILED {a} on {name}: {repr(e)[:200]}", flush=True); continue
        x = np.clip(np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3); err = x - fut
        for h in HZS:
            mae = np.abs(err[:, :h]).mean(1) * sr; mse = (err[:, :h] ** 2).mean(1) * sr ** 2
            if name == "SYN":
                for g in np.unique(grp): m_ = grp == g; rows.append(dict(set=name, grp=g, arm=a, h=h, mae=float(mae[m_].mean()), mse=float(mse[m_].mean()), n=int(m_.sum())))
            else: rows.append(dict(set=name, grp=name, arm=a, h=h, mae=float(mae.mean()), mse=float(mse.mean()), n=len(mae)))
    print(f"{name}: done in {time.time() - t0:.0f}s, {len(ctx)} series", flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUTN, "nc_rows.csv"), index=False)
D = pd.DataFrame(rows); D.to_csv(os.path.join(OUTN, "nc_rows.csv"), index=False)
# -------- tables --------
ETTS = [s for s in NC_SETS if s.startswith("ETT") and s in set(D.set)]; BASES = ["hold", "ar", "snaive", "smean"]; NETS = [f"{k}_{t}" for t in NC_TAGS for k in ("R", "W2m", "RCm")] + ["R_ens"]
for kind in ("mae", "mse"):
    for h in HZS:
        T = D[(D.set.isin(ETTS)) & (D.h == h)].pivot(index="arm", columns="grp", values=kind); print(f"\n===== ETT {kind.upper()} (train-standardised), horizon {h} =====\n{T.round(3).to_string()}", flush=True)
print("\n===== N1/N2/N3 read-out (ETT) =====")
def val(s, a, h, kind="mae"): q = D[(D.set == s) & (D.arm == a) & (D.h == h)][kind]; return float(q.iloc[0]) if len(q) else np.nan
for h in HZS:
    for tag in NC_TAGS + ["ens"]:
        arms_ = [f"{k}_{tag}" for k in ("R", "W2m", "RCm")] if tag != "ens" else ["R_ens"]
        for a in arms_:
            beat = [s for s in ETTS if val(s, a, h) < min(val(s, b, h) for b in BASES)]; r_p = [val(s, a, h) / val(s, "panda", h) for s in ETTS]
            print(f"  h{h:4d} {a:8s} beats all 4 cheap baselines on {len(beat)}/{len(ETTS)} {beat} | ratio to Panda per set {np.round(r_p, 2).tolist()}")
for h in HZS:
    print(f"  h{h} baselines/Panda/surrogate ratio to Panda: " + "  ".join(f"{b} {np.round([val(s, b, h) / val(s, 'panda', h) for s in ETTS], 2).tolist()}" for b in BASES + ["iaaft_ctx"]))
if "SYN" in set(D.set):
    S_ = D[D.set == "SYN"]; print("\n===== N4 (synthetic regular systems): R tag-median vs min(ar, panda) =====")
    for h in HZS:
        wins = 0; tot = 0; wins_all = 0
        for g in S_.grp.unique():
            q = S_[(S_.grp == g) & (S_.h == h)].set_index("arm").mae; r = float(np.median([q[f"R_{t}"] for t in NC_TAGS])); tot += 1; wins += r <= min(q["ar"], q["panda"]); wins_all += r <= min(q["ar"], q["panda"], q["snaive"], q["smean"], q["hold"])
        print(f"  h{h}: R<=min(ar,panda) on {wins}/{tot}; R<=all cheap baselines + panda on {wins_all}/{tot}")
    for h in (336, 720):
        if h in HZS:
            t_ = S_[S_.h == h].pivot_table(index="arm", values="mae", aggfunc="median"); print(f"\n  SYN median MAE over systems h{h}:\n{t_.round(3).T.to_string()}", flush=True)
print("nc done", flush=True)
