# CELL 7 [E] -- NON-CHAOTIC REAL DATA (ETTh1/h2/m1/m2, standard 12/4/4-month split, TEST segment only; the ETT train/val segments were never used for training any v4 model).  Chunk 1 only (context 512, next 128), 24 evenly spaced windows per dataset (they overlap: indicative, not significance).
# Forecast sources: Panda chunk 1 (held out of training), ridge-AR, hold.  Errors in TRAIN-STANDARDISED units (literature-comparable) and CRPS likewise.  Needs Panda weights (as in confirm10/11); if Panda cannot be loaded the Panda columns are skipped and the rest still runs.
# Questions: (a) does a model trained only on chaos do harm / good on ETT; (b) does adding synthetic non-chaotic training data (L2mx) change that; (c) does the model use Panda's forecast (true vs shuffled forecast).  Pre-stated rules are in the first cell (E1-E3).
if RUN["E"]:
    import urllib.request
    ETT_DIRS = ["realdata", "real", os.path.join("c9data", "real")]; NWIN_E = 24
    def load_ett(name):
        for d in ETT_DIRS:
            p = os.path.join(d, name + ".csv")
            if os.path.exists(p): return pd.read_csv(p).iloc[:, 1:].to_numpy(np.float32)
        os.makedirs("realdata", exist_ok=True); p = os.path.join("realdata", name + ".csv")
        try: urllib.request.urlretrieve(f"https://raw.githubusercontent.com/zhouhaoyi/ETDataset/main/ETT-small/{name}.csv", p); return pd.read_csv(p).iloc[:, 1:].to_numpy(np.float32)
        except Exception as e: print(f"  cannot load {name}: {repr(e)[:100]}"); return None
    def ett_split(name, n): u = 4 if name.startswith("ETTm") else 1; tr = 12 * 30 * 24 * u; va = 4 * 30 * 24 * u; te = 4 * 30 * 24 * u; return (0, tr), (tr + va, tr + va + te)
    PANDA_OK = False
    try:
        if "panda_predict" in globals(): PANDA_OK = True
        else:
            import corrpanda as cp; sys.path.insert(0, "./panda"); from panda.patchtst.pipeline import PatchTSTPipeline
            _dev = "cuda" if torch.cuda.is_available() else "cpu"; _pl = PatchTSTPipeline.from_pretrained(mode="predict", pretrain_path="GilpinLab/panda", device_map=_dev)
            _conv, _ok, _, _ = cp.probe_panda(_pl, c9.L, 512); assert _ok; panda_predict = cp.PandaPredictor(_pl, c9.L, 512, convention=_conv).predict_batch; PANDA_OK = True
    except Exception as e: print("Panda not available for ETT (", repr(e)[:100], ") -> Panda columns skipped")
    ETT = {}
    for dsn in ("ETTh1", "ETTh2", "ETTm1", "ETTm2"):
        f = os.path.join(OUT, "pw", f"ett__{dsn}.pkl")
        if os.path.exists(f): ETT.update(pickle.load(open(f, "rb"))); continue
        X = load_ett(dsn)
        if X is None: continue
        (a0, a1), (c0, c1) = ett_split(dsn, len(X)); sd_tr = X[a0:a1].std(0) + 1e-6; seg = X[c0 - 512:c1]; starts = np.linspace(0, len(seg) - 512 - 128, NWIN_E).astype(int)
        ctx = np.stack([seg[s:s + 512] for s in starts]); fut = np.stack([seg[s + 512:s + 640] for s in starts]); mu = ctx.mean(1, keepdims=True); sg = ctx.std(1, keepdims=True) + 1e-6
        ctx_n = ((ctx - mu) / sg).astype(np.float32); fut_n = ((fut - mu) / sg).astype(np.float32); sr = np.concatenate([(sg / sd_tr)[:, 0, c:c + 1] for c in range(X.shape[1])], 0).astype(np.float32)
        hist = ci_(ctx_n); tgt = ci_(fut_n); out = {}; t0 = time.time(); fcs = dict(ar=v4.fc_ar(hist))
        if PANDA_OK: fcs["panda"] = ci_(panda_predict(ctx_n)[:, :128].astype(np.float32))
        def sc(S_, det):
            if det: e = S_ - tgt; return dict(mae={h: np.abs(e[:, :h]).mean(1) * sr[:, 0] for h in HZ}, mse={h: (e[:, :h] ** 2).mean(1) * sr[:, 0] ** 2 for h in HZ}, crps={h: np.abs(e[:, :h]).mean(1) * sr[:, 0] for h in HZ})
            e = S_.mean(0) - tgt; return dict(mae={h: np.abs(e[:, :h]).mean(1) * sr[:, 0] for h in HZ}, mse={h: (e[:, :h] ** 2).mean(1) * sr[:, 0] ** 2 for h in HZ}, crps={h: v4.crps_fair(S_[:, :, :h], tgt[:, :h]) * sr[:, 0] for h in HZ})
        out[(dsn, 1, "hold")] = sc(v4.fc_hold(hist), True)
        for fn, fv in fcs.items(): out[(dsn, 1, fn)] = sc(fv, True)
        out[(dsn, 1, "surr")] = sc(np.stack([c7.iaaft_ctx_rollout(hist[:, :, None], 128, seed=1000 * s)[:, :, 0] for s in range(NS)]), False)
        for mn, m in MODELS.items():
            if VARIANTS[mn][1] == dict(none=1.0): out[(dsn, 1, f"{mn}|nofc")] = sc(m.sample(hist, None, n=NS, seed=1), False); out[(dsn, 1, f"{mn}|shufctx")] = sc(m.sample(np.roll(hist, 1, 0), None, n=NS, seed=1), False); continue
            out[(dsn, 1, f"{mn}|nofc")] = sc(m.sample(hist, None, n=NS, seed=1), False)
            for fn, fv in fcs.items(): out[(dsn, 1, f"{mn}|{fn}")] = sc(m.sample(hist, fv, n=NS, seed=1), False); out[(dsn, 1, f"{mn}|{fn}_shuf")] = sc(m.sample(hist, np.roll(fv, 1, 0), n=NS, seed=1), False)
        pickle.dump(out, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f); ETT.update(out); print(f"{dsn}: {time.time() - t0:.0f}s, {hist.shape[0]} series", flush=True)
    def ev(dsn, arm, kind="mae", h=128): d = ETT.get((dsn, 1, arm)); return float(np.nanmean(d[kind][h])) if d is not None else np.nan
    dsets = sorted({k[0] for k in ETT})
    for kind in ("mae", "crps"):
        for h in (32, 128):
            arms_ = ["hold", "ar", "panda", "surr", "L1ch|nofc", "L1ch|shufctx", "L2ch|nofc", "L2ch|ar", "L2ch|panda", "L2ch|panda_shuf", "L3ch|panda", "L2mx|nofc", "L2mx|ar", "L2mx|panda", "L2mx|panda_shuf"]
            T_ = pd.DataFrame({a: [ev(d, a, kind, h) for d in dsets] for a in arms_}, index=dsets).dropna(axis=1, how="all"); print(f"\n===== E: ETT test segment, {kind.upper()} (train-standardised units; deterministic arms: MAE; models: {'mean read-out MAE' if kind == 'mae' else 'CRPS'}), horizon {h} =====\n{T_.round(3).to_string()}")
