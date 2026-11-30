
# ============================ NON-CHAOTIC IN-SYSTEM TRAINING + LONG-HORIZON MAE (follow-up to the nc transfer test) ============================
# Question: if the SAME small regression net (R: d=96, 3 layers, 0.25M, L1, 4000 steps, seed 0) is trained on NON-CHAOTIC data, does it give useful long-horizon pointwise forecasts?
# Arms (what the net is trained on):  S = synthetic regular systems (6 of 10 base families, all 3 noise levels; the other 4 families are held out entirely);  E = ETT TRAIN segments (4 sets x 7 channels, first 12 months/ x4 for m);  M = S + E.
# Evaluation: ETT TEST segments (same 16 windows x 7 channels as the nc test; train/test separated by the 4-month val gap) and held-out synthetic families (vdp_mu4, lotka_volterra3, rossler_a0.15, coupled_osc, x3 noise levels).
# Pre-stated readings (written before any number):
#  T1  E gains on real data: E MAE <= 0.95x raw Panda at h336 AND h720 on >=3 of 4 ETT sets.
#  T2  E beats ALL of {hold, ridge-AR, seasonal-naive, seasonal-mean} at h336 AND h720 on >=3 of 4 ETT sets.
#  T3  S on UNSEEN synthetic families: R <= min(ar, panda, snaive, smean, hold) at h336 and h720 on >=60% of held-out systems.
#  T4  do-no-harm: E <= 1.03x Panda at h96, h336, h720 on >=3 of 4 ETT sets.
#  T5  transfer synthetic->real: S <= 1.03x Panda on >=3 of 4 ETT sets (report only);  M vs E: M <= E on >=3 of 4 (does synthetic data help?).
#  Anything else = non-chaotic in-system training of this small net does not give pointwise value over cheap baselines.
# Caveats: one seed; ETT windows overlap (effective n small); ETTm pieces outnumber ETTh in the training bank (sampling is uniform over 4096-step pieces); nets are small relative to Panda; ETT test is a single 4-month segment.
import pandas as pd, json
NCT_ARMS = os.environ.get("NCT_ARMS", "S,E,M").split(","); NCT_MODE = os.environ.get("NCT_MODE", "train"); NCT_STEPS = int(os.environ.get("NCT_STEPS", "4000")); NCT_TAG = os.environ.get("NCT_TAG", "nct")
HELD_BASES = ("vdp_mu4", "lotka_volterra3", "rossler_a0.15", "coupled_osc"); CKD = os.path.join(OUT, "ck_" + NCT_TAG); os.makedirs(CKD, exist_ok=True)
def load_ett(name):
    for d in ("realdata", "real", os.path.join("c9data", "real")):
        p = os.path.join(d, name + ".csv")
        if os.path.exists(p): return pd.read_csv(p).iloc[:, 1:].to_numpy(np.float32)
    return None
def synth_dir():
    for d in (os.path.join("c9data", "pool_nc"), "pool_nc"):
        if os.path.exists(os.path.join(d, "nc_meta.json")): return d
def synth_train_series():
    d = synth_dir(); out = []
    for r in json.load(open(os.path.join(d, "nc_meta.json"))):
        if not r["regular"] or r["base"] in HELD_BASES: continue
        X = np.load(os.path.join(d, f"ncsys_{r['name']}.npz"))["X"]
        for c in range(X.shape[2]): out.append(X[:, :, c])
    return np.concatenate(out, 0)[:, :4096, None].astype(np.float32)
def ett_train_series():
    out = []
    for nm in ("ETTh1", "ETTh2", "ETTm1", "ETTm2"):
        X = load_ett(nm)
        if X is None: continue
        u = 4 if nm.startswith("ETTm") else 1; tr = 12 * 30 * 24 * u
        for c in range(X.shape[1]):
            for p in range(tr // 4096): out.append(X[p * 4096:(p + 1) * 4096, c])
    return np.array(out, np.float32)[:, :, None]
class ClipBank:
    """wraps cl.Windows: clips normalised history/target to +-CLIP (ETT windows with near-constant stats windows give huge normalised values; first attempt diverged: L1 loss 275-785)."""
    CLIP = 8.0
    def __init__(s, bank): s.bank = bank
    def sample(s, B, rng, **kw):
        o = s.bank.sample(B, rng, **kw); o["hist"] = np.clip(o["hist"], -s.CLIP, s.CLIP); o["chunk"] = np.clip(o["chunk"], -s.CLIP, s.CLIP); return o
def bank_for(arm):
    parts = []
    if arm in ("S", "M"): parts.append(synth_train_series())
    if arm in ("E", "M"): parts.append(ett_train_series())
    arr = np.concatenate(parts, 0); print(f"  bank {arm}: {arr.shape}", flush=True); w = cl.Windows(arr, c9.L, v4.C_LEN, 128, 6); _b = w.sample(4000, np.random.default_rng(1)); print(f"  bank {arm}: frac |normalised hist|>8: {(np.abs(_b['hist']) > 8).mean():.4f}, frac |chunk|>8: {(np.abs(_b['chunk']) > 8).mean():.4f}, max {max(np.abs(_b['hist']).max(), np.abs(_b['chunk']).max()):.1f}", flush=True); return ClipBank(w)
def new_R(): return V4Reg(whiten=False, probs=dict(none=1.0), d=96, layers=3, seed=0)
if NCT_MODE == "train":
    torch.set_num_threads(int(os.environ.get("SINGLE_THREADS", "2")))
    for arm in NCT_ARMS:
        f = os.path.join(CKD, f"R_{arm}.pt")
        if os.path.exists(f): print(f"  {arm}: checkpoint exists, skip", flush=True); continue
        bank = bank_for(arm); m = new_R(); t0 = time.time(); print(f"[train R on {arm}] params {m.n_params()} steps {NCT_STEPS}", flush=True)
        m.fit(bank, steps=NCT_STEPS, bs=128, seed=0, log_every=500); m.save(f); print(f"  saved {f} ({time.time() - t0:.0f}s)", flush=True)
    print("nct train done", flush=True)
else:
    exec(open("nc_defs.py").read())   # build_set, acf_period, seasonal (same as the nc test; deterministic windows)
    HZS = [96, 192, 336, 720]; NC_NWIN = 16; NC_DRY = False; K2 = 6; TT = 768; OUTN = os.path.join(OUT, "nc")   # reuse cached baseline rollouts of the nc test (same windows)
    NETS = {}
    for arm in NCT_ARMS:
        NETS[arm] = new_R().load(os.path.join(CKD, f"R_{arm}.pt"))
    OUTW = os.path.join(OUT, NCT_TAG); os.makedirs(OUTW, exist_ok=True); rows = []
    for name in ("ETTh1", "ETTh2", "ETTm1", "ETTm2", "SYN"):
        ctx, fut, sr, grp, per = build_set(name); keep = np.ones(len(ctx), bool)
        if name == "SYN":
            meta = {r["name"]: r["base"] for r in json.load(open(os.path.join(synth_dir(), "nc_meta.json")))}; keep = np.array([meta[g] in HELD_BASES for g in grp])
        def roll(arm):
            if arm in NETS or arm.startswith("R_"):
                f = os.path.join(OUTW, f"roll_{arm}__{name}.npy")
                if os.path.exists(f): return np.load(f)
                m = NETS[arm.replace("R_", "")]; x = chain(lambda h, k: m.predict(h), ctx)[:, :TT].astype(np.float32); np.save(f, x); return x
            return np.load(os.path.join(OUTN, f"roll_{arm}__{name}.npy"))
        for a in ["hold", "ar", "snaive", "smean", "panda"] + [f"R_{k}" for k in NCT_ARMS]:
            try: x = roll(a)
            except Exception as e: print(f"  FAILED {a} on {name}: {repr(e)[:150]}", flush=True); continue
            x = np.clip(np.nan_to_num(x, nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3); err = x - fut
            for h in HZS:
                mae = np.abs(err[:, :h]).mean(1) * sr
                if name == "SYN":
                    for g in np.unique(grp[keep]): m_ = grp == g; rows.append(dict(set=name, grp=g, arm=a, h=h, mae=float(mae[m_].mean()), n=int(m_.sum())))
                else: rows.append(dict(set=name, grp=name, arm=a, h=h, mae=float(mae.mean()), n=len(mae)))
        print(f"{name} scored", flush=True)
    D = pd.DataFrame(rows); D.to_csv(os.path.join(OUTW, "nct_rows.csv"), index=False)
    ETTS = [s for s in ("ETTh1", "ETTh2", "ETTm1", "ETTm2") if s in set(D.grp)]; BASES = ["hold", "ar", "snaive", "smean"]
    def val(s, a, h): q = D[(D.grp == s) & (D.arm == a) & (D.h == h)].mae; return float(q.iloc[0]) if len(q) else np.nan
    for h in HZS: print(f"\n===== ETT MAE (train-standardised), horizon {h} =====\n{D[(D.grp.isin(ETTS)) & (D.h == h)].pivot(index='arm', columns='grp', values='mae').round(3).to_string()}", flush=True)
    print("\n===== T1-T5 read-out (ETT) =====")
    for k in NCT_ARMS:
        a = f"R_{k}"
        for h in HZS:
            rp = [val(s, a, h) / val(s, "panda", h) for s in ETTS]; beat = [s for s in ETTS if val(s, a, h) < min(val(s, b, h) for b in BASES)]
            print(f"  {a} h{h}: ratio to Panda {np.round(rp, 2).tolist()} | beats all 4 cheap baselines on {len(beat)}/{len(ETTS)} {beat}")
    S_ = D[D.set == "SYN"]
    if len(S_):
        print("\n===== T3 held-out synthetic systems =====")
        for k in NCT_ARMS:
            for h in (96, 336, 720):
                w = 0; wp = 0; tot = 0
                for g in S_.grp.unique():
                    q = S_[(S_.grp == g) & (S_.h == h)].set_index("arm").mae; tot += 1; w += q[f"R_{k}"] <= min(q[b] for b in BASES + ["panda"]); wp += q[f"R_{k}"] <= q["panda"]
                print(f"  R_{k} h{h}: <= all cheap baselines + Panda on {w}/{tot}; <= Panda on {wp}/{tot}")
        for h in (336, 720): print(f"\n  held-out SYN median MAE h{h}:\n{S_[S_.h == h].pivot_table(index='arm', values='mae', aggfunc='median').round(3).T.to_string()}", flush=True)
    print("nct eval done", flush=True)
