
# ============================ CORRECTOR TEST ON ETT (in-domain): is a net fed Panda's forecast better than Panda, than the net alone, and than simple linear models trained on the same data? ============================
# Why: nct2 showed a small net trained on ETT-train (E, never sees Panda) beats zero-shot Panda. Two confounds remain: (i) a simple linear model trained on the same data might do as well; (ii) nothing yet uses Panda's forecast.
# Arms (all trained on the SAME ETT train segments, 4 sets x 7 channels, windows from the same clipped bank, +-8):
#   LIN   ridge regression, context (relative to last value) -> next 128, 40000 windows, chained.        LIN8k = same with only the 8000 windows Panda also has.
#   BL    ridge STACKER: [context, Panda forecast] -> next 128 (8000 windows), chained with Panda re-run on the corrected history each chunk.   (linear way of using Panda)
#   CP    the net corrector: Panda forecast as base, V4 net (d=96, 3 layers, 4000 steps, seed 0, L1 on the residual) -> base + correction, chained like BL.   (non-linear way of using Panda)
#   reference rows (cached, identical windows): raw Panda, E (net trained on ETT without Panda), seasonal-mean, seasonal-naive, ridge-AR on the context only, hold.
# Pre-stated readings (written before any number):
#   C1  linear control: E beats LIN (MAE) at h336 AND h720 on >=3 of 4 ETT sets  -> the net adds something beyond a linear in-domain model; otherwise E's gain over Panda is "in-domain training", not the net.
#   C2  the corrector uses Panda usefully: CP <= 0.97x E at h336 AND h720 on >=3 of 4 sets (extra gain beyond the best in-domain net that never sees Panda).
#   C3  non-linear vs linear use of Panda: CP <= 0.97x BL at h336 AND h720 on >=3 of 4 sets.
#   C4  do-no-harm: CP <= 1.03x raw Panda at h96, h192, h336, h720 on 4 of 4 sets.
#   Expectations stated now: C1 low-medium, C2 low-medium, C3 low, C4 medium-high.  Caveats: one seed, 16 overlapping windows x 7 channels per set, same-channels/later-months split (no cross-dataset), Panda's forecast quality is itself the base, LIN8k/BL use fewer windows than LIN.
import pandas as pd, json
NCC_MODE = os.environ.get("NCC_MODE", "train"); NCC_N = int(os.environ.get("NCC_N", "30000")); NCC_STEPS = int(os.environ.get("NCC_STEPS", "5000")); NCC_TAG = os.environ.get("NCC_TAG", "ncc3"); NCC_DRY = os.environ.get("NCC_DRY", "0") == "1"
NCC_NLIN = int(os.environ.get("NCC_NLIN", "40000")); MODE = "PFREG"; P_PANDA = 1.0; K2 = 6; TT = 768
CKC = os.path.join(OUT, "ck_" + NCC_TAG); os.makedirs(CKC, exist_ok=True); OUTC = os.path.join(OUT, NCC_TAG); os.makedirs(OUTC, exist_ok=True)
class Ridge:
    def __init__(s, alpha=1.0): s.alpha = alpha
    def fit(s, X, Y): s.mx, s.my = X.mean(0), Y.mean(0); Xc, Yc = X - s.mx, Y - s.my; s.W = np.linalg.solve(Xc.T @ Xc + s.alpha * len(X) * np.eye(X.shape[1]), Xc.T @ Yc); return s
    def predict(s, F): return (F - s.mx) @ s.W + s.my
def feats(h, p=None):
    last = h[:, -1:]; X = h - last
    if p is not None: X = np.concatenate([X, p - last], 1)
    return X.astype(np.float64), last
def fit_ridge(h, c, p=None):
    ntr = int(0.85 * len(h)); X, last = feats(h, p); Y = (c - last).astype(np.float64); best = None
    for a in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0):
        r = Ridge(a).fit(X[:ntr], Y[:ntr]); e = float(np.abs(r.predict(X[ntr:]) - Y[ntr:]).mean())
        if best is None or e < best[0]: best = (e, a)
    r = Ridge(best[1]).fit(X[:ntr], Y[:ntr]); print(f"    ridge alpha {best[1]} holdout L1 {best[0]:.4f}", flush=True); return r
def ridge_step(r, p_used):
    def f(h, k, step_fn=None):
        pf = panda_step(h, k) if p_used else None; X, last = feats(h.astype(np.float64), pf); return (r.predict(X) + last).astype(np.float32)
    return f
class PBank:
    """ETT-train windows with Panda forecasts attached (cached on disk); first 85% used for training, last 15% held for ridge alpha."""
    def __init__(s, bank, n, seed=11):
        f = os.path.join(OUT, f"ncc2_pcache_{n}.npz")
        if os.path.exists(f): z = np.load(f); s.h, s.c, s.p = z["h"], z["c"], z["p"]; print(f"[pcache] loaded {len(s.h)}", flush=True)
        else:
            rng = np.random.default_rng(seed); b = bank.sample(n, rng); s.h, s.c = b["hist"][..., 0].astype(np.float32), b["chunk"][..., 0].astype(np.float32); t0 = time.time()
            s.p = np.clip(np.concatenate([panda_step(s.h[i:i + 250], 0) for i in range(0, n, 250)]).astype(np.float32), -8, 8); np.savez(f, h=s.h, c=s.c, p=s.p); print(f"[pcache] {n} Panda forecasts in {time.time() - t0:.0f}s", flush=True)
        s.ntr = int(0.85 * len(s.h))
    def sample(s, bs, rng, **kw): i = rng.integers(0, s.ntr, bs); return dict(hist=s.h[i][..., None], chunk=s.c[i][..., None], pfc=s.p[i])


# ===== Panda ablation: NP = same net, same cache, no forecast input; seeds 0/1; CP2 seed 1 =====
# Rules in claude/Panda-ablation-design-and-readout-rules-2026-11-24.md (written before any number).
ABL_ARM = os.environ.get("ABL_ARM", "NP"); ABL_SEED = int(os.environ.get("ABL_SEED", "0")); ABL_TAG = f"{ABL_ARM}s{ABL_SEED}"
class V4NP(V4P):
    def _batch(s, bank, bs, rng):
        b = bank.sample(bs, rng); hist, chunk = b["hist"][..., 0], b["chunk"][..., 0]; fc = np.zeros((bs, v4.H_LEN), np.float32); has = np.zeros(bs, np.float32)
        ctx, fct, y, st = s.prep(hist, fc, chunk); has_t = torch.from_numpy(has); base = fct * has_t[:, None]; return ctx, fct, y, has_t, base
def mk(arm, seed): return (V4NP if arm == "NP" else V4P)(whiten=False, probs=ZP, d=96, layers=3, seed=seed)
if NCC_MODE == "train":
    torch.set_num_threads(int(os.environ.get("SINGLE_THREADS", "2")))
    ebank = ClipBank(cl.Windows(ett_train_series(), c9.L, v4.C_LEN, 128, 6)); pb = PBank(ebank, NCC_N, seed=23)
    f_best = os.path.join(CKC, ABL_TAG + "_best.pt"); hh, cc, pp = pb.h[pb.ntr:][:2000], pb.c[pb.ntr:][:2000], pb.p[pb.ntr:][:2000]; panda_ho = float(np.abs(pp - cc).mean()); best = [1e9, 0]
    print(f"[{ABL_TAG}] windows {len(pb.h)} (train {pb.ntr}); held-out Panda L1 {panda_ho:.4f}", flush=True); m = mk(ABL_ARM, ABL_SEED)
    def cb(it, loss):
        cp = np.concatenate([m.predict_mean(hh[i:i + 500], None if ABL_ARM == "NP" else pp[i:i + 500]) for i in range(0, len(hh), 500)]); ho = float(np.abs(cp - cc).mean())
        if ho < best[0]: best[0], best[1] = ho, it; m.save(f_best)
        print(f"    [{ABL_TAG} snapshot step {it}] train loss {loss:.4f} | held-out L1 {ho:.4f} (Panda {panda_ho:.4f}; ratio {ho / panda_ho:.3f}) | best step {best[1]}", flush=True)
    t0 = time.time(); m.fit(pb, steps=NCC_STEPS, bs=128, seed=ABL_SEED, log_every=500, callback=cb, cb_steps=set(range(500, NCC_STEPS + 1, 500))); print(f"  {ABL_TAG} done in {time.time() - t0:.0f}s; best held-out L1 {best[0]:.4f} at step {best[1]}", flush=True); print("ncc3 train done", flush=True)
else:
    exec(open("nc_defs.py").read()); HZS = [96, 192, 336, 720]; NC_NWIN = 16; NC_DRY = NCC_DRY; K2 = 6; TT = 768; OUTN = os.path.join(OUT, "nc"); OUTE = os.path.join(OUT, "nct2"); OUT2 = os.path.join(OUT, "ncc2")
    M_ = {}
    for t_ in ("NPs0", "NPs1", "CPs1"):
        f_ = os.path.join(CKC, t_ + "_best.pt")
        if os.path.exists(f_): M_[t_] = mk("NP" if t_.startswith("NP") else "CP", 0).load(f_)
    rows = []; SETS = ["ETTh1"] if NCC_DRY else ["ETTh1", "ETTh2", "ETTm1", "ETTm2"]
    for name in SETS:
        ctx, fut, sr, grp, per = build_set(name); t0 = time.time()
        def roll(arm):
            if arm in ("hold", "ar", "snaive", "smean", "panda"): return np.load(os.path.join(OUTN, f"roll_{arm}__{name}.npy"))
            if arm == "R_E": return np.load(os.path.join(OUTE, f"roll_R_E__{name}.npy"))
            if arm in ("LIN", "LIN30", "BL30"): return np.load(os.path.join(OUT2, f"roll_{arm}__{name}.npy"))
            if arm == "CPs0": return np.load(os.path.join(OUT2, f"roll_CP2__{name}.npy"))
            f = os.path.join(OUTC, f"roll_{arm}__{name}.npy")
            if os.path.exists(f): return np.load(f)
            if arm.startswith("NP"): x = chain(lambda h, k: M_[arm].predict_mean(h, None), ctx)
            else: x = chain(lambda h, k: M_[arm].predict_mean(h, np.clip(panda_step(h, k), -50, 50)), ctx)
            x = x[:, :TT].astype(np.float32); np.save(f, x); return x
        for a in ["hold", "smean", "panda", "R_E", "LIN", "BL30", "CPs0", "CPs1", "NPs0", "NPs1"]:
            try: x = roll(a)
            except Exception as e: print(f"  skip {a} on {name}: {repr(e)[:120]}", flush=True); continue
            if x.shape[0] != len(ctx): print(f"  skip {a} on {name}: shape mismatch", flush=True); continue
            x = np.clip(np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3); err = x - fut
            for h in HZS: rows.append(dict(set=name, arm=a, h=h, mae=float((np.abs(err[:, :h]).mean(1) * sr).mean()), n=len(sr)))
        print(f"{name} scored ({time.time() - t0:.0f}s)", flush=True)
    D = pd.DataFrame(rows); D.to_csv(os.path.join(OUTC, "ncc3_rows.csv"), index=False)
    def val(s, a, h): q = D[(D.set == s) & (D.arm == a) & (D.h == h)].mae; return float(q.iloc[0]) if len(q) else np.nan
    for h in HZS: print(f"\n===== ETT MAE, horizon {h} =====\n{D[D.h == h].pivot(index='arm', columns='set', values='mae').round(3).to_string()}", flush=True)
    def mean2(s, p, h): v = [val(s, f"{p}s{k}", h) for k in (0, 1)]; return float(np.nanmean(v))
    def spread(s, p, h): v = [val(s, f"{p}s{k}", h) for k in (0, 1)]; return abs(v[0] - v[1]) / np.nanmean(v)
    print("\n===== A1-A3 read-out (NP / CP2, mean of seeds 0,1) =====")
    for h in (336, 720):
        print(f"  h{h} NP/CP ratio per set {SETS}: {np.round([mean2(s, 'NP', h) / mean2(s, 'CP', h) for s in SETS], 3).tolist()} | seed spread NP {np.round([spread(s, 'NP', h) for s in SETS], 3).tolist()} CP {np.round([spread(s, 'CP', h) for s in SETS], 3).tolist()}")
    for h in (336, 720):
        r = [mean2(s, 'NP', h) / mean2(s, 'CP', h) for s in SETS]; print(f"  h{h}: A1 sets met {[s for s, x in zip(SETS, r) if x >= 1.03]} | A2 sets met {[s for s, x in zip(SETS, r) if x <= 1.02]}")
    for h in (336, 720): print(f"  A3 h{h}: NP/E {np.round([mean2(s, 'NP', h) / val(s, 'R_E', h) for s in SETS], 3).tolist()} | CP/E {np.round([mean2(s, 'CP', h) / val(s, 'R_E', h) for s in SETS], 3).tolist()} | NP/Panda {np.round([mean2(s, 'NP', h) / val(s, 'panda', h) for s in SETS], 3).tolist()}")
    print("ncc3 eval done", flush=True)
