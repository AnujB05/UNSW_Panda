# Oracle-router suite (design: claude/Suite-component-design-freeze-v2.1, rules pre-registered in claude/Oracle-router-design-DRAFT-v1 + Outside-review-3-triage-and-design-v2).
# Stages (env SUITE_STAGE): exp0 | train | eval.   Everything writes under results_confirm13/suite/.
# Types: T1 chaotic (pool 'pretrain' train / 'val' stop / pool_dev eval), T2 non-chaotic synthetic (pool_nc: 6 base families train+stop(time split), 4 held-out families eval),
#        T3 real (ETT x4 + weather: first 12-month-equiv train, next 4 months stop, last 4 months eval).
# Arms: S_k (specialist on type k) | P (pooled, no id) | PID (pooled + FiLM type embedding) | SH (shared encoder + per-type heads); each as NP (no forecast) or CP (Panda forecast) twins with
#       identical output form  y = last + G(x) + Delta,  G = closed-form ridge fit on the arm's own training windows;  NP: Delta(x);  CP: Delta(x, F - G(x)).
import os, sys, json, glob, time, math, numpy as np, pandas as pd, torch, torch.nn as nn
sys.path.insert(0, "."); import v4lib as v4
ST = os.environ.get("SUITE_STAGE", "train"); DRY = os.environ.get("SUITE_DRY", "0") == "1"
OUT = os.environ.get("SUITE_OUT", os.path.join("results_confirm13", "suite")); os.makedirs(OUT, exist_ok=True)
C, H, PT = 512, 128, 16; CLIP = 8.0; TYPES = ["T1", "T2", "T3"]
NWIN_TRAIN = 600 if DRY else int(os.environ.get("SUITE_NTRAIN", "30000")); CAP = 600 if DRY else int(os.environ.get("SUITE_CAP", "8000")); EVAL_EVERY = 100 if DRY else 500; PATIENCE = 200 if DRY else 1000
torch.set_num_threads(int(os.environ.get("SUITE_THREADS", "2")))
DEV = "cuda" if (torch.cuda.is_available() and os.environ.get("SUITE_CPU", "0") != "1") else "cpu"; PANDA_DEV = os.environ.get("SUITE_PANDA_DEV", DEV); print(f"[device] nets on {DEV}, Panda on {PANDA_DEV}", flush=True)
D1 = "c9data"
# ------------------------------------------------------------------ data
def _ch0(path): return np.load(path)["X"][:, :, 0].astype(np.float32)
def load_T1():
    sel = json.load(open(os.path.join(D1, "pool", "pool_selection.json")))["systems"]; tr, va = [], []
    for r in sel:
        f = os.path.join(D1, "pool", f"sys_{r['name']}.npz")
        if not os.path.exists(f): continue
        if r.get("split") == "pretrain": tr.append(_ch0(f))
        elif r.get("split") == "val": va.append(_ch0(f))
    ev = [(r["name"], _ch0(os.path.join(D1, "pool_dev", f"sys_{r['name']}.npz"))) for r in json.load(open(os.path.join(D1, "pool_dev", "dev_meta.json")))
          if os.path.exists(os.path.join(D1, "pool_dev", f"sys_{r['name']}.npz"))]
    return np.concatenate(tr), np.concatenate(va), ev
HELD = {"vdp_mu4", "lotka_volterra3", "rossler_a0.15", "coupled_osc"}
def load_T2():
    meta = [r for r in json.load(open(os.path.join(D1, "pool_nc", "nc_meta.json"))) if r["regular"]]; tr, va, ev = [], [], []
    for r in meta:
        X = np.load(os.path.join(D1, "pool_nc", f"ncsys_{r['name']}.npz"))["X"]
        for c in range(X.shape[2]):
            s = X[:, :, c].astype(np.float32)
            if r["base"] in HELD: ev.append((r["name"], s))
            else: tr.append(s[:, :3072]); va.append(s[:, 3072:])
    return np.concatenate(tr), np.concatenate(va), ev
def load_csv(name):
    for d in ("realdata", "real", os.path.join(D1, "real")):
        p = os.path.join(d, name + ".csv")
        if os.path.exists(p): return pd.read_csv(p).iloc[:, 1:].to_numpy(np.float32)
def load_T3():
    tr, va, ev = [], [], []
    for nm in ("ETTh1", "ETTh2", "ETTm1", "ETTm2", "weather"):
        X = load_csv(nm)
        if X is None: print("missing", nm); continue
        u = 4 if nm.startswith("ETTm") else (6 if (nm == "weather" and os.environ.get("SUITE_WEATHER_FIX", "0") != "1") else 1); tr_n, va_n, te_n = 12 * 30 * 24 * u, 4 * 30 * 24 * u, 4 * 30 * 24 * u
        if nm == "weather" and os.environ.get("SUITE_WEATHER_FIX", "0") == "1": tr_n = int(0.6 * len(X)); va_n = int(0.2 * len(X)); te_n = len(X) - tr_n - va_n  # ~1 year of data: same 12:4:4 ratio
        for c in range(X.shape[1]):
            tr.append(X[:tr_n, c]); va.append(X[tr_n:tr_n + va_n, c]); ev.append((f"{nm}:{c}", X[tr_n + va_n - C:tr_n + va_n + te_n, c][None]))
    return tr, va, ev
def cut(series_list, n, rng, ncond=C + H):
    """sample n windows of length C+H from a list of 1-D arrays (or 2-D arrays rows are series)."""
    S = []
    for a in series_list:
        a = np.atleast_2d(a)
        for r in a:
            if len(r) >= ncond: S.append(r)
    out = np.zeros((n, ncond), np.float32); ii = rng.integers(0, len(S), n)
    for k, i in enumerate(ii): s = S[i]; j = rng.integers(0, len(s) - ncond + 1); out[k] = s[j:j + ncond]
    return out
def norm_windows(W):
    mu = W[:, :C].mean(1, keepdims=True); sd = W[:, :C].std(1, keepdims=True) + 1e-6; Z = np.clip((W - mu) / sd, -CLIP, CLIP); return Z[:, :C], Z[:, C:]
def get_type(t, rng):
    if t == "T1": tr, va, ev = load_T1(); trl, val = [tr], [va]
    elif t == "T2": tr, va, ev = load_T2(); trl, val = [tr], [va]
    else: trl, val, ev = load_T3()
    return trl, val, ev
def eval_windows(ev, nper, rng, hor=H):
    """held-out windows: list of (series name, ctx [n,C], fut [n,H]) evenly spaced starts on each eval series; name grouped by system."""
    out = []
    for nm, a in ev:
        for r in np.atleast_2d(a):
            if len(r) < C + hor: continue
            starts = np.linspace(0, len(r) - C - hor, nper).astype(int); W = np.stack([r[s:s + C + hor] for s in starts]); x, y = norm_windows(W); out.append((nm, x, y))
    return out
# ------------------------------------------------------------------ ridge G
class Ridge:
    def fit(s, X, Y, alpha): s.mx, s.my = X.mean(0), Y.mean(0); Xc, Yc = X - s.mx, Y - s.my; s.W = np.linalg.solve(Xc.T @ Xc + alpha * len(X) * np.eye(X.shape[1]), Xc.T @ Yc); return s
    def __call__(s, X): return (X - s.mx) @ s.W + s.my
def feats(x): return (x - x[:, -1:]).astype(np.float64)
def fit_G(x, y):
    n = int(0.85 * len(x)); X, Y = feats(x), (y - x[:, -1:]).astype(np.float64); best = None
    for a in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0):
        r = Ridge().fit(X[:n], Y[:n], a); e = float(np.abs(r(X[n:]) - Y[n:]).mean())
        if best is None or e < best[0]: best = (e, a)
    return Ridge().fit(X, Y, best[1])
# ------------------------------------------------------------------ net with type conditioning
class SNet(v4.V4Net):
    """V4Net (d=96, 3 layers) + optional FiLM type embedding (mode 'film') or per-type output heads on a shared encoder (mode 'heads')."""
    def __init__(s, d=96, layers=3, mode="none", ntype=3):
        super().__init__(d, layers); s.mode, s.d = mode, d
        if mode == "film":
            s.emb = nn.Embedding(ntype, d); s.film = nn.Linear(d, 2 * d); nn.init.zeros_(s.film.weight); nn.init.zeros_(s.film.bias)
        if mode == "heads":
            s.heads = nn.ModuleList([nn.Linear(d, s.P) for _ in range(ntype)])
            for h_ in s.heads: nn.init.zeros_(h_.weight); nn.init.zeros_(h_.bias)
    def forward(s, ctx, xin, fc, has, cn, tid=None):
        B = ctx.shape[0]; P = s.P; c = s.ec(ctx.reshape(B, s.nc, P)); x = s.ex(xin.reshape(B, s.nh, P))
        f = s.ef(torch.cat([fc.reshape(B, s.nh, P) * has[:, None, None], has[:, None, None].expand(B, s.nh, 1)], -1))
        tok = torch.cat([c, x, f], 1) + s.pos[None]
        if s.mode == "film": g, b = s.film(s.emb(tid)).chunk(2, -1); tok = tok * (1 + g[:, None]) + b[:, None]
        h = s.norm(s.tf(tok)); hh = h[:, s.nc:s.nc + s.nh]
        if s.mode == "heads": return torch.stack([s.heads[int(t)](hh[i]).reshape(-1) for i, t in enumerate(tid)])
        return s.out(hh).reshape(B, -1)
class Arm:
    def __init__(s, kind, fc_on, types_train, seed, basemode="G"):
        s.kind, s.fc_on, s.tt, s.seed, s.bm = kind, fc_on, types_train, seed, basemode; torch.manual_seed(seed)
        mode = {"S": "none", "P": "none", "PID": "film", "SH": "heads", "PBIG": "none"}[kind]; s.net = SNet(mode=mode) if kind != "PBIG" else SNet(d=128, layers=4, mode="none")
        s.ema = SNet(mode=mode) if kind != "PBIG" else SNet(d=128, layers=4, mode="none"); s.ema.load_state_dict(s.net.state_dict()); s.ema.eval()
        for p in s.ema.parameters(): p.requires_grad_(False)
        s.net.to(DEV); s.ema.to(DEV)
    def n_params(s): return sum(p.numel() for p in s.net.parameters())
    def tens(s, x, y, F, G, tid, ema=True):
        last = x[:, -1:]; ctx = torch.from_numpy((x - last).astype(np.float32)); base = G.astype(np.float32)
        fc = torch.from_numpy(((F - last) if s.bm == "F" else (F - last - base)).astype(np.float32)) if (s.fc_on and F is not None) else torch.zeros(len(x), H)
        has = torch.ones(len(x)) if s.fc_on else torch.zeros(len(x)); yt = None if y is None else torch.from_numpy((y - last - base).astype(np.float32))
        return ctx, fc, has, torch.from_numpy(tid.astype(np.int64)), yt
    def run(s, net, ctx, fc, has, tid): return net(ctx.to(DEV), torch.zeros(len(ctx), H, device=DEV), fc.to(DEV), has.to(DEV), torch.zeros(len(ctx), device=DEV), tid.to(DEV))
    @torch.no_grad()
    def predict(s, x, F, G, tid):
        out = []
        for i in range(0, len(x), 512):
            ctx, fc, has, t, _ = s.tens(x[i:i + 512], None, None if F is None else F[i:i + 512], G[i:i + 512], tid[i:i + 512]); out.append(s.run(s.ema, ctx, fc, has, t).cpu().numpy())
        return x[:, -1:] + G + np.concatenate(out)
def train_arm(arm, TRAIN, STOP, tag):
    """TRAIN/STOP: dict type -> dict(x,y,F,G,tid) arrays; pooled arms sample types equally (P_eq)."""
    rng = np.random.default_rng(arm.seed); opt = torch.optim.AdamW(arm.net.parameters(), lr=1e-3, weight_decay=1e-4); types = list(TRAIN); best = [1e9, 0]; bad_state = None; t0 = time.time(); run = 0.0
    sched = lambda it: 1e-3 * (0.5 * (1 + math.cos(math.pi * it / CAP))) * min(1.0, it / 200)
    def sample(bs):
        parts = []
        for i, t in enumerate(types):
            n = bs // len(types) + (1 if i < bs % len(types) else 0); D = TRAIN[t]; j = rng.integers(0, len(D["x"]), n); parts.append({k: (None if D[k] is None else D[k][j]) for k in D})
        return {k: (None if parts[0][k] is None else np.concatenate([p[k] for p in parts])) for k in parts[0]}
    def ho():
        errs = []
        for t in types: D = STOP[t]; p = arm.predict(D["x"], D["F"], D["G"], D["tid"]); errs.append(float(np.abs(p - D["y"]).mean()))
        return float(np.mean(errs)), errs
    for it in range(1, CAP + 1):
        b = sample(128); ctx, fc, has, tid, yt = arm.tens(b["x"], b["y"], b["F"], b["G"], b["tid"]); arm.net.train()
        for g in opt.param_groups: g["lr"] = sched(it)
        loss = (arm.run(arm.net, ctx, fc, has, tid) - yt.to(DEV)).abs().mean(); opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(arm.net.parameters(), 1.0); opt.step(); run = 0.98 * run + 0.02 * float(loss) if it > 1 else float(loss)
        dcy = min(0.999, (1 + it) / (10 + it))
        with torch.no_grad():
            for pe, pn in zip(arm.ema.parameters(), arm.net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
        if it % EVAL_EVERY == 0:
            e, per = ho()
            if e < best[0]: best = [e, it]; bad_state = {k: v.clone() for k, v in arm.ema.state_dict().items()}
            print(f"    [{tag}] step {it} train {run:.4f} | held-out L1 {e:.4f} per-type {np.round(per, 4).tolist()} | best {best[1]} | {time.time() - t0:.0f}s", flush=True)
            if it - best[1] >= PATIENCE: break
    if bad_state is not None: arm.ema.load_state_dict(bad_state)
    arm.stopped = best[1]; return arm
# ------------------------------------------------------------------ Panda forecasts (laptop only)
_pl = {}
def panda_batch(x):
    if os.environ.get("SUITE_FAKEPANDA"): return np.repeat(x[:, -1:], H, 1) + 0.1 * np.random.default_rng(0).standard_normal((len(x), H)).astype(np.float32)
    if "pp" not in _pl:
        import corrpanda as cp; sys.path.insert(0, "./panda"); from panda.patchtst.pipeline import PatchTSTPipeline
        pl = PatchTSTPipeline.from_pretrained(mode="predict", pretrain_path="GilpinLab/panda", device_map=PANDA_DEV); conv, ok, det, sec = cp.probe_panda(pl, 128, 512); assert ok
        _pl["pp"] = cp.PandaPredictor(pl, 128, 512, convention=conv)
    return np.clip(np.concatenate([_pl["pp"].predict_batch(x[i:i + 250, :, None])[:, :, 0] for i in range(0, len(x), 250)]), -CLIP, CLIP).astype(np.float32)
def cached_panda(key, x):
    f = os.path.join(OUT, f"pcache_{key}.npy")
    if os.path.exists(f) and len(np.load(f)) == len(x):
        c = np.load(f); chk = panda_batch(x[:16])
        if np.allclose(chk, c[:16], atol=1e-3): return c
        print(f"  [panda] cache {key} does NOT match current windows -> recomputing", flush=True)
    t0 = time.time(); p = panda_batch(x); np.save(f, p); print(f"  [panda] {key}: {len(x)} windows in {time.time() - t0:.0f}s", flush=True); return p
# ------------------------------------------------------------------ build per-type datasets (fixed seeds => identical windows across arms)
def build(use_panda):
    rng = np.random.default_rng(101); DATA = {}; EV = {}
    for ti, t in enumerate(TYPES):
        trl, val, ev = get_type(t, rng); n_stop = 400 if DRY else 3000
        Wt, Wv = cut(trl, NWIN_TRAIN, rng), cut(val, n_stop, rng); xt, yt = norm_windows(Wt); xv, yv = norm_windows(Wv); E = eval_windows(ev, 3 if DRY else 24, rng)
        d = {}
        for nm, x, y in (("train", xt, yt), ("stop", xv, yv)): d[nm] = dict(x=x, y=y, F=cached_panda(f"{t}_{nm}_{len(x)}", x) if use_panda else None, tid=np.full(len(x), ti))
        DATA[t] = d; xe = np.concatenate([e[1] for e in E]); ye = np.concatenate([e[2] for e in E]); ge = np.concatenate([[e[0]] * len(e[1]) for e in E])
        EV[t] = dict(x=xe, y=ye, grp=ge, F=cached_panda(f"{t}_eval_{len(xe)}", xe) if use_panda else None, tid=np.full(len(xe), ti)); print(f"[data] {t}: train {len(xt)} stop {len(xv)} eval {len(xe)} windows, {len(set(ge))} eval series", flush=True)
    return DATA, EV
def with_G(D, G): return dict(x=D["x"], y=D["y"], F=D["F"], tid=D["tid"], G=G(feats(D["x"])) if callable(G) else G)
def G_for(D, types):
    x = np.concatenate([D[t]["train"]["x"] for t in types]); y = np.concatenate([D[t]["train"]["y"] for t in types]); r = fit_G(x, y); g = lambda X: r(X); g.r = r; return g
def add_G(D_, g): return dict(x=D_["x"], y=D_["y"], F=D_["F"], tid=D_["tid"], G=(g(feats(D_["x"])) ).astype(np.float32))
# ------------------------------------------------------------------ Exp 0: residual-structure similarity (linear probe, permutation test)
def exp0(DATA, EV):
    print("\n===== Exp 0: residual structure (linear) =====", flush=True); rows = []
    gp = G_for(DATA, TYPES)  # pooled G
    R = {}
    for t in TYPES:
        x, y = DATA[t]["train"]["x"], DATA[t]["train"]["y"]; R[t] = (feats(x), (y - x[:, -1:]) - gp(feats(x)))
    for i in TYPES:
        Xi, Ri = R[i]; n = int(0.85 * len(Xi)); best = None
        for a in (1e-4, 1e-3, 1e-2, 1e-1, 1.0):
            r = Ridge().fit(Xi[:n], Ri[:n], a); e = float(np.abs(r(Xi[n:]) - Ri[n:]).mean())
            if best is None or e < best[0]: best = (e, a)
        r = Ridge().fit(Xi, Ri, best[1])
        for j in TYPES:
            Xe = feats(EV[j]["x"]); Re = (EV[j]["y"] - EV[j]["x"][:, -1:]) - gp(Xe); base = float(np.abs(Re).mean()); m = float(np.abs(r(Xe) - Re).mean()); rng = np.random.default_rng(0)
            perm = [float(np.abs(r(Xe[rng.permutation(len(Xe))]) - Re).mean()) for _ in range(50)]
            rows.append(dict(fit=i, eval=j, resid_L1=base, probe_L1=m, gain=1 - m / base, perm_gain_mean=1 - np.mean(perm) / base, perm_p=float((np.array(perm) <= m).mean())))
    D0 = pd.DataFrame(rows); D0.to_csv(os.path.join(OUT, "exp0_rows.csv"), index=False); print(D0.round(4).to_string(), flush=True)
    print("Exp0 readout: off-diagonal gain close to diagonal gain => residual structure shared (linear level); off-diag<=0 with diag>0 => type-specific. Linear only: nonlinear structure not tested.", flush=True)
# ------------------------------------------------------------------ main

# ------------------------------------------------------------------ long-horizon rollout stage
def roll_eval():
    HZ = [96, 192, 336, 720]; TT = 768; NK = TT // H; rows = []; fres = os.path.join(OUT, "rows_roll.csv")
    if os.path.exists(fres): rows = pd.read_csv(fres).to_dict("records")
    done = {(r["variant"], r["arm"], r["seed"]) for r in rows}
    rng = np.random.default_rng(7); EVL = {}
    for ti, t in enumerate(TYPES):
        trl, val, ev = get_type(t, rng); E = eval_windows(ev, 2 if DRY else int(os.environ.get("SUITE_NROLL", "8")), rng, hor=TT)
        EVL[t] = dict(x=np.concatenate([e[1] for e in E]), y=np.concatenate([e[2] for e in E]), grp=np.concatenate([[e[0]] * len(e[1]) for e in E]), tid=ti)
        print(f"[roll data] {t}: {len(EVL[t]['x'])} windows, {len(set(EVL[t]['grp']))} series", flush=True)
    DATA, _ = build(False); gp = G_for(DATA, TYPES)
    def chain(step, x0):
        tr = x0.copy()
        for k in range(NK): ch = np.clip(np.nan_to_num(step(tr[:, -C:]), nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3).astype(np.float32); tr = np.concatenate([tr, ch], 1)
        return tr[:, C:]
    def score_roll(variant, arm, seed, step_for_type):
        for t in TYPES:
            D = EVL[t]; P = chain(step_for_type(t), D["x"]); err = np.abs(P - D["y"][:, :TT]); sp = P[:, 336:].std(1) / (D["y"][:, 336:TT].std(1) + 1e-6)
            for g in sorted(set(D["grp"])):
                m = D["grp"] == g
                for h in HZ: rows.append(dict(variant=variant, arm=arm, seed=seed, eval_type=t, series=g, h=h, mae=float(err[m][:, :h].mean()), spread=float(sp[m].mean())))
        pd.DataFrame(rows).to_csv(fres, index=False); print(f"  roll saved {variant} {arm} s{seed}", flush=True)
    refs = {"hold": lambda t: (lambda h: np.repeat(h[:, -1:], H, 1)), "ridgeG_pooled": lambda t: (lambda h: h[:, -1:] + gp(feats(h))), "panda": lambda t: (lambda h: panda_batch(h))}
    for nm, mk_ in refs.items():
        if ("ref", nm, -1) not in done: score_roll("ref", nm, -1, mk_)
    for f in sorted(glob.glob(os.path.join(OUT, "ck", "*.pt"))):
        b = os.path.basename(f)[:-3]; var, rest = b.split("_", 1); name, sd = rest.rsplit("_s", 1); sd = int(sd)
        if (var, name, sd) in done: continue
        ck = torch.load(f, weights_only=False, map_location="cpu"); arm = Arm(ck["kind"], ck["fc_on"], ck["tt"], sd, ck["bm"]); arm.ema.load_state_dict(ck["ema"]); r = Ridge(); r.mx, r.my, r.W = ck["mx"], ck["my"], ck["W"]
        def step_for_type(t, arm=arm, r=r, ck=ck):
            tid = EVL[t]["tid"]
            def step(h):
                last = h[:, -1:]; F = panda_batch(h) if ck["fc_on"] else None
                base = (F - last) if (ck["fc_on"] and ck["bm"] == "F") else r(feats(h)); base = base.astype(np.float32)
                return arm.predict(h, F, base, np.full(len(h), tid))
            return step
        score_roll(var, name, sd, step_for_type)
    R = pd.DataFrame(rows); print(R[R.h.isin([336, 720])].groupby(["variant", "arm", "seed", "h", "eval_type"]).mae.mean().unstack().round(4).to_string(), flush=True)
def score(arm, EVD, Gs):
    rows = []
    for t in TYPES:
        D = EVD[t]; p = arm.predict(D["x"], D["F"], D["G"], D["tid"]); e = np.abs(p - D["y"]).mean(1)
        for g in sorted(set(D["grp"])): rows.append(dict(eval_type=t, series=g, mae=float(e[D["grp"] == g].mean())))
    return rows
if __name__ == "__main__":
    if ST == "roll": roll_eval(); sys.exit(0)
    use_panda = ST == "cp"; DATA, EV = build(use_panda or ST == "cp_eval")
    if ST == "exp0": exp0(DATA, EV); sys.exit(0)
    arms = os.environ.get("SUITE_ARMS", "S:T1,S:T2,S:T3,P,PID,SH").split(","); seeds = [int(s) for s in os.environ.get("SUITE_SEEDS", "0,1").split(",")]; fc_on = ST == "cp"; BM = os.environ.get("SUITE_BASE", "G"); tagfc = ("CPF" if BM == "F" else "CP") if fc_on else "NP"
    fres = os.path.join(OUT, f"rows_{tagfc}{os.environ.get('SUITE_SUFFIX', '')}.csv"); allrows = pd.read_csv(fres).to_dict("records") if os.path.exists(fres) else []
    done = {(r["arm"], r["seed"]) for r in allrows}
    for a in arms:
        for sd in seeds:
            name = a.replace(":", "_")
            if (name, sd) in done: continue
            kind, tt = (a.split(":")[0], [a.split(":")[1]]) if a.startswith("S:") else (a, TYPES)
            if a == "PBIG": kind = "PBIG"
            g = G_for(DATA, tt); ag = (lambda D_: dict(x=D_["x"], y=D_["y"], F=D_["F"], tid=D_["tid"], G=(D_["F"] - D_["x"][:, -1:]).astype(np.float32))) if (BM == "F" and fc_on) else (lambda D_: add_G(D_, g)); TR = {t: ag(DATA[t]["train"]) for t in tt}; SP = {t: ag(DATA[t]["stop"]) for t in tt}; EVG = {t: dict(ag(EV[t]), grp=EV[t]["grp"]) for t in TYPES}
            if not fc_on:
                for dd in (TR, SP, EVG): 
                    for k in dd: dd[k]["F"] = None
            arm = Arm(kind, fc_on, tt, sd, BM if fc_on else "G"); print(f"\n=== {tagfc} {name} seed {sd}: params {arm.n_params()} types {tt} ===", flush=True); train_arm(arm, TR, SP, f"{tagfc}:{name}:s{sd}")
            os.makedirs(os.path.join(OUT, "ck"), exist_ok=True); torch.save(dict(ema=arm.ema.state_dict(), kind=kind, fc_on=fc_on, bm=BM if fc_on else "G", tt=tt, mx=g.r.mx, my=g.r.my, W=g.r.W), os.path.join(OUT, "ck", f"{tagfc}_{name}_s{sd}.pt"))
            for r in score(arm, EVG, g): allrows.append(dict(r, arm=name, seed=sd, fc=tagfc, params=arm.n_params(), stopped=arm.stopped))
            # references (once)
            if (name, sd) == (arms[0].replace(":", "_"), seeds[0]):
                for t in TYPES:
                    for kind_, fn in (("ridgeG_pooled", lambda D_: D_["x"][:, -1:] + G_for(DATA, TYPES)(feats(D_["x"]))), ("hold", lambda D_: np.repeat(D_["x"][:, -1:], H, 1)), ("panda", lambda D_: D_["F"] if D_["F"] is not None else None)):
                        D_ = EV[t]; p = fn(D_)
                        if p is None: continue
                        e = np.abs(p - D_["y"]).mean(1)
                        for gname in sorted(set(D_["grp"])): allrows.append(dict(eval_type=t, series=gname, mae=float(e[D_["grp"] == gname].mean()), arm=kind_, seed=-1, fc=tagfc, params=0, stopped=0))
            pd.DataFrame(allrows).to_csv(fres, index=False); print(f"  saved {fres}", flush=True)
    R = pd.DataFrame(allrows); print("\n" + R.groupby(["arm", "seed", "eval_type"]).mae.mean().unstack().round(4).to_string(), flush=True)
