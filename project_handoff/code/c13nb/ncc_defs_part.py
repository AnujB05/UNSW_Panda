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
