# ======================= CELL V3X (screen of corrector improvements + training-budget scaling + test-time fine-tune; stages S1, TT, S2; resumable; DEV systems only) =======================
# Select stages with  V3X_RUN = ("S1", "TT")  (default; add "S2" for the closed-loop stage).  V3X_BIG = True also trains a 36000-step baseline (about 27 min).  V3X_STEPS (default 4000) = budget of every screened variant.
# Needs notebook globals: cor (12000-step pretrained), bank, dev, DEV_OUT; optional CK (checkpoint dir).  Panda is NOT used anywhere here.
# QUESTION: V3W showed (a) 12 -> 52 pretraining systems changes nothing measurable, (b) 3x training steps improves mid-band denoising by about +0.1 R2, (c) history use at sigma 12 is flat (R2 about 0.04 in bands 4-15) for every budget/diversity tried.
#   What, if anything, in the training recipe / conditioning moves (b) or (c)?  Which single changes are worth combining?  Does an in-context input or test-time fine-tune break the flat (c)?
# ---- S1 (trains ~14 models of 4000 steps, ~3-7 min each; scored by R2 on the SAME 53 dev systems / windows / noise draws as V3W):
#   base4k (control), base4k_s1 (second SEED of the control = noise floor), wide (hidden 768, depth 4), M128 / M32 (network sees 128 / 32 coefficients), h128 (history 128 instead of 32), pdrop0 / pdrop50 (history dropout 0 / 0.5; stock 0.25),
#   sig_lo / sig_hi (training sigma ~ lognormal(mean -2.5 / +0.5, 1.4); stock -1), lr3e-3 (stock 1e-3), aug (time-rescaling augmentation: random speed factor 0.5-2 per series, plus the untouched halves),
#   ctxbase (denoises chunk MINUS an in-context ridge forecast fitted on the 512-sample context; trained with teacher-forced real history; NOT comparable by R2 because its output contains the ridge forecast: reported, excluded from win/loss, judged only in S2).
#   References: pre12000 (= your `cor`), and base36k if V3X_BIG.  After the singles, ONE automatic combo (all single-factor wins merged) is trained at 12000 steps and compared with pre12000.
#   Scores (per dev system, then median): den = mean R2 at (sigma 0.3, band 32-63), (sigma 1, band 16-31), (sigma 1, band 32-63);  hist = mean R2 at (sigma 12, band 1-3), (sigma 12, band 4-15).  Delta = variant minus base4k, per system.
#   Pre-stated rule: noise = |median delta of base4k_s1 vs base4k|, thr = max(0.03, 2 x noise).  WIN = median delta >= thr AND the variant is better on >= 60% of systems, for den or hist;  LOSS = median delta <= -thr and better on <= 40%;  else NEUTRAL.
#   Budget: pre12000 - base4k and base36k - pre12000 on den/hist: if the second is < 0.02, budget plateaus by 12000 steps.
# ---- TT (test-time fine-tune; dev10 clean systems, 4 series each, ~10-15 min): the pooled `cor` EMA network is fine-tuned for 300 steps (AdamW 3e-4, bs 64) on windows of the series' OWN 512-sample context, then scored like V3S's net at sigma 12 on the 5 following real chunks
#   (R2 of DCT bands 1-3 / 4-15 of chunk minus last history value).  References: the pooled network without fine-tune and the in-context ridge (ctx_lin).
#   Pre-stated: PROMISING if median(ft - pooled) >= 0.10 in band 4-15 AND ft >= ctx_lin - 0.05 (median over systems); PARTIAL if ft - pooled >= 0.05; else NO.  Overfitting risk: 353 overlapping windows, 300 steps (one setting only).
# ---- S2 (closed loop on dev10; ~10 min per arm; resumable): generation arms = model + flat base + sigma0 12 (noise start, Panda-free) for pre12000, base4k, the combo, the best 2 singles; ctxbase arms = ridge base (V3U's fitted-once ridge) + ctxbase model at sigma0 0.3 / 1 / 3.
#   References recomputed: iaaft; and the stored v2_cl.  Metrics as in V3V.  Pre-stated: IMPROVES-GENERATION if a model's gen arm has median kl <= 0.8 x pre12000's AND is better on >= 7/10 systems AND dc not worse by > 0.5 AND stdr in [0.7, 1.4];
#   BEATS-IAAFT if any arm has kl <= 1.15 x iaaft AND dc <= iaaft - 1 on >= 5/10 AND stdr in [0.7, 1.4] (V3U/V3V arms never did: 0/10).
# NOT included (and why): multichannel network (needs a D>1 bank and xc metrics; separate cell), rollout-level (unrolled) loss, Panda prefix hybrid (pipeline, not corrector), sampler changes (V3Q: sampler resolution irrelevant), more systems (V3W: flat).
# Caveats: one seed per variant (noise floor from base4k_s1 only), dev only (test split untouched), R2 proxies are not the end metrics (S2 is), ctxbase teacher-forced, combos are not guaranteed additive.  Dev configs used: about 14 (S1) + 1 combo + TT + about 8 arms (S2).
import os, zlib, copy, time, pickle, numpy as np, pandas as pd, torch, torch.nn as nn, corrlib as cl, confirm9 as c9, confirm7 as c7
LL = c9.L; HH = c9.H; CTXS = cl.CTX_STAT; DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); CKD = globals().get("CK", "ck9"); os.makedirs(CKD, exist_ok=True)
RUN = globals().get("V3X_RUN", ("S1", "TT")); BIG = bool(globals().get("V3X_BIG", False)); STEPS = int(globals().get("V3X_STEPS", 4000)); COMBO_STEPS = int(globals().get("V3X_COMBO_STEPS", 3 * STEPS))
BASECFG = dict(steps=STEPS, hidden=384, depth=3, M=64, h_len=HH, p_drop=0.25, p_mean=-1.0, p_std=1.4, lr=1e-3, bs=256, aug=False, base_mode=None, seed=0)
VARS = {"base4k": {}, "base4k_s1": dict(seed=1), "wide": dict(hidden=768, depth=4), "M128": dict(M=128), "M32": dict(M=32), "h128": dict(h_len=128), "pdrop0": dict(p_drop=0.0), "pdrop50": dict(p_drop=0.5),
        "sig_lo": dict(p_mean=-2.5), "sig_hi": dict(p_mean=0.5), "lr3e-3": dict(lr=3e-3), "aug": dict(aug=True), "ctxbase": dict(base_mode="ridge")}
CFG = {k: dict(BASECFG, **v) for k, v in VARS.items()}
if BIG: CFG["base36k"] = dict(BASECFG, steps=9 * STEPS)
def ck_path(name): return os.path.join(CKD, f"x_{name}_{CFG[name]['steps']}.pt")
# ------------------------------------------------------------------ in-context ridge base (batched, torch float64): fitted on each sample's own 512-sample stats window, applied to the sample's last 32 history samples
def ridge_base(W, b, lam=1e-2, chunk=256):
    if len(b["i"]) > chunk:
        parts = [ridge_base(W, {k: (v[a:a + chunk] if hasattr(v, '__len__') and len(v) == len(b['i']) else v) for k, v in b.items()}, lam, chunk) for a in range(0, len(b['i']), chunk)]; return torch.cat(parts, 0)
    s0 = b["s"] - CTXS - (b["k"] - 1) * LL; idx = s0[:, None] + np.arange(CTXS)[None]; z = torch.from_numpy((W.x[b["i"][:, None], idx, 0] - b["mu"][:, 0:1]) / b["sd"][:, 0:1])
    t = np.arange(32, CTXS - LL + 1, 2); hi_ = torch.from_numpy(t[:, None] - 32 + np.arange(32)[None]); yi_ = torch.from_numpy(t[:, None] + np.arange(LL)[None])
    Hh = z[:, hi_]; Y = z[:, yi_]; hl = Hh[:, :, -1:]; X = torch.cat([Hh - hl, hl], 2); Yr = Y - hl; mu = X.mean(1, keepdim=True); sd = X.std(1, keepdim=True) + 1e-8; Z = (X - mu) / sd; ym = Yr.mean(1, keepdim=True); n = Z.shape[1]
    A = Z.transpose(1, 2) @ Z + lam * n * torch.eye(33, dtype=Z.dtype); Wt = torch.linalg.solve(A, Z.transpose(1, 2) @ (Yr - ym))
    h_t = torch.from_numpy(b["hist"][:, -32:, 0].astype(np.float64)); hlt = h_t[:, -1:]; Xt = torch.cat([h_t - hlt, hlt], 1)
    pred = (((Xt - mu[:, 0]) / sd[:, 0]).unsqueeze(1) @ Wt)[:, 0] + ym[:, 0]; base = hlt + pred; lo = z.min(1).values[:, None]; hi = z.max(1).values[:, None]; r_ = hi - lo
    return torch.minimum(torch.maximum(base, lo - 3 * r_), hi + 3 * r_).float()
# ------------------------------------------------------------------ training (same loop as EDMCorrector.fit, with the knobs exposed; seed 0 and default knobs reproduce the stock fit)
def fit_x(model, arr, cfg):
    rng = np.random.default_rng(cfg["seed"]); W = cl.Windows(arr, LL, cfg["h_len"], 128, 6); net, ema = model.net, model.ema
    def target(b):
        h = torch.from_numpy(b["hist"]); hl = h[:, -1, :]; ch = torch.from_numpy(b["chunk"])
        anchor = ridge_base(W, b)[:, :, None] if cfg["base_mode"] == "ridge" else hl[:, None, :]
        return h, hl, ch - anchor
    b = W.sample(4096, rng); _, _, x0 = target(b); s = net.to_coef(x0).std(0).clamp_min(1e-3); net.s.copy_(s); ema.s.copy_(s)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg["lr"], weight_decay=0.0); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=cfg["lr"], total_steps=cfg["steps"], pct_start=0.05); bs = cfg["bs"]; t0 = time.time()
    for it in range(cfg["steps"]):
        b = W.sample(bs, rng); h, hl, x0 = target(b); hrel = h - hl[:, None, :]; sigma = torch.exp(cfg["p_mean"] + cfg["p_std"] * torch.randn(bs)); c0 = net.to_coef(x0); cn = c0 + sigma[:, None, None] * torch.randn_like(c0)
        mask = (torch.rand(bs) > cfg["p_drop"]).float(); den, c_out = net.denoise_coef(cn, sigma, hrel, hl, mask, None); loss = (((den - c0) / c_out) ** 2).mean()
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
        with torch.no_grad():
            d = min(0.999, (1 + it) / (10 + it))
            for pe, pn in zip(ema.parameters(), net.parameters()): pe.mul_(d).add_(pn, alpha=1 - d)
        if it % 2000 == 0 or it == cfg["steps"] - 1: print(f"    [fit] it {it:6d} loss {loss.item():7.4f} ({time.time() - t0:.0f}s)", flush=True)
def make_aug(arr, seed=0):
    rng = np.random.default_rng(seed); N, T, _ = arr.shape; out = np.zeros((N, 2048, 1), np.float32)
    for n in range(N):
        f = float(np.exp(rng.uniform(np.log(0.5), np.log(2.0)))); st = rng.uniform(0, max(T - 1 - f * 2047, 0)); out[n, :, 0] = np.interp(st + f * np.arange(2048), np.arange(T), arr[n, :, 0])
    return np.concatenate([arr[:, :2048], arr[:, 2048:4096], out], 0).astype(np.float32)
MODELS = {"pre12000": cor}
def get_model(name):
    if name in MODELS: return MODELS[name]
    cfg = CFG[name]; torch.manual_seed(cfg["seed"]); m = cl.EDMCorrector(LL, 1, cfg["h_len"], hidden=cfg["hidden"], depth=cfg["depth"], M=cfg["M"], seed=cfg["seed"]); p = ck_path(name)
    if os.path.exists(p): st = torch.load(p); m.net.load_state_dict(st["net"]); m.ema.load_state_dict(st["ema"]); print(f"  {name}: loaded {p}", flush=True)
    else:
        print(f"  training {name} {cfg['steps']} steps (params {m.n_params()})", flush=True); t0 = time.time(); arr = make_aug(bank) if cfg["aug"] else bank
        with torch.enable_grad(): fit_x(m, arr, cfg)
        torch.save(dict(net=m.net.state_dict(), ema=m.ema.state_dict()), p); print(f"  {name}: done in {time.time() - t0:.0f}s", flush=True)
    MODELS[name] = m; return m
# ------------------------------------------------------------------ evaluation on dev windows (same windows and noise for every model)
SIG = (0.3, 1.0, 3.0, 12.0); BANDS = [("0", 0, 1), ("1-3", 1, 4), ("4-15", 4, 16), ("16-31", 16, 32), ("32-63", 32, 64)]; NW = 1024
DEVARR = []
for r in dev:
    try: t_, _ = c9.load_arrays(r); DEVARR.append((r["name"], np.ascontiguousarray(t_.transpose(0, 2, 1).reshape(-1, t_.shape[1], 1)).astype(np.float32)))
    except Exception as e: print("skip", r["name"], repr(e)[:80])
@torch.no_grad()
def eval_model(model, cfg):
    net = model.ema; out = []; g = torch.Generator().manual_seed(1); eps = {s: torch.randn(NW, 1, LL, generator=g) for s in SIG}
    for name, arr in DEVARR:
        W = cl.Windows(arr, LL, cfg["h_len"], 128, 6); b = W.sample(NW, np.random.default_rng(0)); h = torch.from_numpy(b["hist"]); hl = h[:, -1, :]; hrel = h - hl[:, None, :]; ch = torch.from_numpy(b["chunk"]); y = net.to_coef(ch - hl[:, None, :])
        if cfg["base_mode"] == "ridge": base = ridge_base(W, b)[:, :, None]; anchor = base; off = net.to_coef(base - hl[:, None, :])
        else: anchor = hl[:, None, :]; off = 0.0
        c0 = net.to_coef(ch - anchor); o = {}
        for s in SIG:
            den, _ = net.denoise_coef(c0 + s * eps[s], torch.full((NW,), float(s)), hrel, hl, torch.ones(NW), None); est = den + off
            o[s] = {bn: 1.0 - float(((est[:, 0, a:z] - y[:, 0, a:z]) ** 2).sum() / ((y[:, 0, a:z] ** 2).sum() + 1e-12)) for bn, a, z in BANDS}
        out.append(o)
    return out
def scores(res):
    den = np.array([np.mean([o[0.3]["32-63"], o[1.0]["16-31"], o[1.0]["32-63"]]) for o in res]); hist = np.array([np.mean([o[12.0]["1-3"], o[12.0]["4-15"]]) for o in res]); return den, hist
S1P = os.path.join(CKD, f"x_s1_{STEPS}.pkl")
if "S1" in RUN:
    print(f"S1: {len(DEVARR)} dev systems, {len(VARS)} variants at {STEPS} steps (checkpoints in {CKD}/x_*.pt)", flush=True); RES = {}
    for name in list(CFG) + (["pre12000"]):
        try:
            m = get_model(name); cfg = CFG.get(name, BASECFG); RES[name] = eval_model(m, cfg); d_, h_ = scores(RES[name]); print(f"  eval {name}: den {np.median(d_):.3f} hist {np.median(h_):.3f}", flush=True)
        except Exception as e: print("  FAILED", name, repr(e)[:200], flush=True)
    sc = {k: scores(v) for k, v in RES.items()}; bd, bh = sc["base4k"]; sd_, sh_ = sc["base4k_s1"]
    noise_d = abs(float(np.median(sd_ - bd))); noise_h = abs(float(np.median(sh_ - bh))); thr_d = max(0.03, 2 * noise_d); thr_h = max(0.03, 2 * noise_h)
    print(f"\n===== V3X S1 (median over {len(bd)} dev systems; delta = variant - base4k, per system) =====\nseed noise (base4k_s1 vs base4k): den {noise_d:.3f}, hist {noise_h:.3f}  -> thresholds den {thr_d:.3f}, hist {thr_h:.3f}")
    rows = []; wins = {}
    for k, (d_, h_) in sc.items():
        dd, dh = d_ - bd, h_ - bh; md, mh = float(np.median(dd)), float(np.median(dh)); fd, fh = float((dd > 0).mean()), float((dh > 0).mean())
        tag = "reference"
        if k not in ("base4k", "base4k_s1", "pre12000", "base36k", "ctxbase"):
            win = (md >= thr_d and fd >= 0.6) or (mh >= thr_h and fh >= 0.6); loss = (md <= -thr_d and fd <= 0.4) or (mh <= -thr_h and fh <= 0.4); tag = "WIN" if win and not loss else ("LOSS" if loss and not win else "neutral")
            if tag == "WIN": wins[k] = md + mh
        if k == "ctxbase": tag = "not comparable (contains ridge forecast)"
        rows.append(dict(model=k, steps=CFG.get(k, BASECFG)["steps"] if k != "pre12000" else 12000, den=np.median(d_), hist=np.median(h_), d_den=md, share_den=fd, d_hist=mh, share_hist=fh, verdict=tag))
    print(pd.DataFrame(rows).set_index("model").round(3).to_string())
    print("\nR2 detail (median over systems): sigma 0.3 band 32-63 | sigma 1 band 16-31 | sigma 12 band 1-3 | sigma 12 band 4-15 | sigma 12 band 0")
    print(pd.DataFrame({k: [float(np.median([o[0.3]["32-63"] for o in v])), float(np.median([o[1.0]["16-31"] for o in v])), float(np.median([o[12.0]["1-3"] for o in v])), float(np.median([o[12.0]["4-15"] for o in v])), float(np.median([o[12.0]["0"] for o in v]))] for k, v in RES.items()}, index=["s0.3 32-63", "s1 16-31", "s12 1-3", "s12 4-15", "s12 0"]).T.round(3).to_string())
    if "pre12000" in sc:
        dpre = np.median(sc["pre12000"][0] - bd), np.median(sc["pre12000"][1] - bh); print(f"\nbudget: pre12000 - base4k: den {dpre[0]:+.3f} hist {dpre[1]:+.3f}")
        if "base36k" in sc: d36 = np.median(sc["base36k"][0] - sc["pre12000"][0]), np.median(sc["base36k"][1] - sc["pre12000"][1]); print(f"budget: base36k - pre12000: den {d36[0]:+.3f} hist {d36[1]:+.3f}  ->", "plateau by 12000 steps" if max(d36) < 0.02 else "still improving at 12000 steps")
    combo = None
    if wins:
        cfgc = dict(BASECFG, steps=COMBO_STEPS)
        for k in sorted(wins, key=wins.get): cfgc.update({kk: vv for kk, vv in VARS[k].items()})
        CFG["combo"] = cfgc; print(f"\ncombo of wins {sorted(wins, key=wins.get)} at {COMBO_STEPS} steps; differences from base:", {k: v for k, v in cfgc.items() if BASECFG.get(k) != v}, flush=True)
        mc = get_model("combo"); rc = eval_model(mc, cfgc); dc_, hc_ = scores(rc); dp, hp = sc["pre12000"]; print(f"combo vs pre12000: den {np.median(dc_):.3f} vs {np.median(dp):.3f} (delta {np.median(dc_ - dp):+.3f}, better on {(dc_ > dp).mean():.0%}); hist {np.median(hc_):.3f} vs {np.median(hp):.3f} (delta {np.median(hc_ - hp):+.3f}, better on {(hc_ > hp).mean():.0%})"); combo = dict(cfg=cfgc)
    else: print("\nno single-factor WIN -> no combo trained.")
    pickle.dump(dict(wins=wins, combo=combo, steps=STEPS, scores={k: (v[0], v[1]) for k, v in sc.items()}), open(S1P, "wb"))
# ------------------------------------------------------------------ TT: test-time fine-tune on the series' own 512-sample context
def ridge_np(X, Y, lam):
    mu, sd = X.mean(0), X.std(0) + 1e-8; Z = (X - mu) / sd; ym = Y.mean(0); Wt = np.linalg.solve(Z.T @ Z + lam * len(Z) * np.eye(Z.shape[1]), Z.T @ (Y - ym)); return lambda Xn: ((Xn - mu) / sd) @ Wt + ym
DM = cl._dct_matrix(LL).astype(np.float64)
if "TT" in RUN:
    TTB = [("0", 0, 1), ("1-3", 1, 4), ("4-15", 4, 16), ("16-31", 16, 32)]; rowsT = []
    for r in dev:
        if not os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")): continue
        test, _ = c9.load_arrays(r); D = test.shape[-1]; rs = np.random.default_rng(zlib.crc32(r["name"].encode())); ser = [(i, c) for i in range(test.shape[0]) for c in range(D)]; rs.shuffle(ser); ser = ser[:4]
        acc = {m: {b: [0.0, 0.0] for b, _, _ in TTB} for m in ("pooled", "ft", "ctx_lin")}
        for (i, c) in ser:
            x = test[i, :, c].astype(np.float64); s0 = int(rs.integers(0, len(x) - (CTXS + 5 * LL))); mu, sd = x[s0:s0 + CTXS].mean(), x[s0:s0 + CTXS].std()
            if sd < 1e-6: continue
            z = (x - mu) / sd; tr = np.arange(32, CTXS - LL + 1); Hh = np.stack([z[t - 32:t] for t in tr]); Yc = np.stack([z[t:t + LL] for t in tr]); te = [s0 + CTXS + k * LL for k in range(5)]
            Ht = np.stack([z[t - 32:t] for t in te]); Yt = np.stack([z[t:t + LL] for t in te]); hlt = Ht[:, -1:]; Yrel = (Yt - hlt)
            ft = copy.deepcopy(cor.ema)
            with torch.enable_grad():
                opt = torch.optim.AdamW(ft.parameters(), lr=3e-4, weight_decay=0.0); g = torch.Generator().manual_seed(0)
                for _ in range(300):
                    j = torch.randint(0, len(tr), (64,), generator=g).numpy(); h = torch.from_numpy(Hh[j]).float()[:, :, None]; hl = h[:, -1, :]; x0 = torch.from_numpy(Yc[j]).float()[:, :, None] - hl[:, None, :]
                    sg = torch.exp(-1.0 + 1.4 * torch.randn(64, generator=g)); c0 = ft.to_coef(x0); cn = c0 + sg[:, None, None] * torch.randn(c0.shape, generator=g); mask = (torch.rand(64, generator=g) > 0.25).float()
                    den, c_out = ft.denoise_coef(cn, sg, h - hl[:, None, :], hl, mask, None); loss = (((den - c0) / c_out) ** 2).mean(); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(ft.parameters(), 1.0); opt.step()
            hrel_t = torch.from_numpy(Ht - hlt).float()[:, :, None]; hl_t = torch.from_numpy(hlt).float(); y64 = (Yrel @ DM.T)[:, :64]; ge = torch.Generator().manual_seed(0)
            with torch.no_grad():
                for nm, net in (("pooled", cor.ema), ("ft", ft)):
                    c0 = net.to_coef(torch.from_numpy(Yrel).float()[:, :, None]); cn = c0 + 12.0 * torch.randn(c0.shape, generator=ge.manual_seed(0)); den, _ = net.denoise_coef(cn, torch.full((5,), 12.0), hrel_t, hl_t, torch.ones(5), None); P = den[:, 0, :64].numpy().astype(np.float64)
                    for b, a, zz in TTB: acc[nm][b][0] += float(((P[:, a:zz] - y64[:, a:zz]) ** 2).sum()); acc[nm][b][1] += float((y64[:, a:zz] ** 2).sum())
            Xtr = np.concatenate([Hh - Hh[:, -1:], Hh[:, -1:]], 1)[::2]; Ytr = (Yc - Hh[:, -1:])[::2]; cut = int(0.75 * len(Xtr)); best = None
            for lam in (1e-3, 1e-2, 1e-1):
                f = ridge_np(Xtr[:cut], Ytr[:cut], lam); e = float(((f(Xtr[cut:]) - Ytr[cut:]) ** 2).mean()); best = (e, lam) if best is None or e < best[0] else best
            Pr = ridge_np(Xtr, Ytr, best[1])(np.concatenate([Ht - hlt, hlt], 1)) @ DM.T[:, :64]
            for b, a, zz in TTB: acc["ctx_lin"][b][0] += float(((Pr[:, a:zz] - y64[:, a:zz]) ** 2).sum()); acc["ctx_lin"][b][1] += float((y64[:, a:zz] ** 2).sum())
        res = {m: {b: 1.0 - v[0] / (v[1] + 1e-12) for b, v in d.items()} for m, d in acc.items()}; rowsT.append((r["name"], res)); print("TT", r["name"], {m: round(res[m]["4-15"], 2) for m in res}, flush=True)
    print(f"\n===== V3X TT (median R2 over {len(rowsT)} dev10 systems; sigma 12 = history-only generation regime) =====")
    print(pd.DataFrame({b: {m: float(np.median([r_[1][m][b] for r_ in rowsT])) for m in ("pooled", "ft", "ctx_lin")} for b, _, _ in TTB}).round(3).to_string())
    d4 = np.array([r_[1]["ft"]["4-15"] - r_[1]["pooled"]["4-15"] for r_ in rowsT]); c4 = float(np.median([r_[1]["ft"]["4-15"] - r_[1]["ctx_lin"]["4-15"] for r_ in rowsT])); d13 = float(np.median([r_[1]["ft"]["1-3"] - r_[1]["pooled"]["1-3"] for r_ in rowsT]))
    print(f"ft - pooled: band 4-15 median {np.median(d4):+.3f} (better on {(d4 > 0).sum()}/{len(d4)}), band 1-3 median {d13:+.3f}; ft - ctx_lin band 4-15 {c4:+.3f}")
    print("TT VERDICT:", "PROMISING" if np.median(d4) >= 0.10 and c4 >= -0.05 else ("PARTIAL" if np.median(d4) >= 0.05 else "NO"))
# ------------------------------------------------------------------ S2: closed loop on dev10
def ridge_fit_np(X, Y, lam): return ridge_np(X, Y, lam)
def fit_series(z):
    st = list(range(HH, CTXS - LL + 1, 2)); hist = np.stack([z[s - HH:s] for s in st]); hl = hist[:, -1]; X = np.concatenate([hist - hl[:, None], hl[:, None]], 1); Y = np.stack([z[s:s + LL] for s in st]) - hl[:, None]; cut = int(0.75 * len(st)); best = None
    for lam in (1e-3, 1e-2, 1e-1):
        f = ridge_np(X[:cut], Y[:cut], lam); e = float(((f(X[cut:]) - Y[cut:]) ** 2).mean()); best = (e, lam) if best is None or e < best[0] else best
    return ridge_np(X, Y, best[1])
def ridge_predictor(ctx):
    n, _, D = ctx.shape; fits = [[fit_series(ctx[i, :, c].astype(np.float64)) for c in range(D)] for i in range(n)]; lo, hi = ctx.min(1), ctx.max(1); rng_ = hi - lo
    def f(traj):
        out = np.zeros((traj.shape[0], LL, D), np.float32)
        for i in range(traj.shape[0]):
            for c in range(D):
                h = traj[i, -HH:, c].astype(np.float64); hl = h[-1]; p = hl + fits[i][c](np.concatenate([h - hl, [hl]])[None])[0]; out[i, :, c] = np.clip(p, lo[i, c] - 3 * rng_[i, c], hi[i, c] + 3 * rng_[i, c])
        return out
    return f
def cw_correct_b2(model, s0):
    def f(fl, hist, k):
        B, Lc, D = fl.shape; base = np.ascontiguousarray(fl.transpose(0, 2, 1).reshape(B * D, Lc, 1)); h = np.ascontiguousarray(hist.transpose(0, 2, 1).reshape(B * D, hist.shape[1], 1)); hl = h[:, -1:, :]
        o = model.correct(np.repeat(hl, Lc, 1), h, mode="ode", sigma0=s0, seed=7 + k, noise_init=True) - hl + base; return o.reshape(B, D, Lc).transpose(0, 2, 1)
    return f
def metrics(x, fut, ctx, os_, r):
    TL = c7.TAIL; m = c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"]); row = {k: float(np.median(m[k])) for k in ("kl_rg", "dc_abs", "copy")}
    row["stdr"] = float(np.median([np.mean(x[i, -TL:].std(0) / (fut[i, -TL:].std(0) + 1e-9)) for i in range(len(fut))])); row["nrmse128"] = float(np.median([np.sqrt(np.mean((x[i, :128] - fut[i, :128]) ** 2) / (np.mean(fut[i, :128] ** 2) + 1e-12)) for i in range(len(fut))])); return row
if "S2" in RUN:
    s1 = pickle.load(open(S1P, "rb")) if os.path.exists(S1P) else dict(wins={}, combo=None); top = [k for k in sorted(s1["wins"], key=s1["wins"].get, reverse=True)[:2]]
    if s1.get("combo"): CFG["combo"] = s1["combo"]["cfg"]
    gen_models = ["pre12000", "base4k"] + (["combo"] if s1.get("combo") else []) + top; print("S2 generation models:", gen_models, "| ctxbase arms: sigma0 0.3 / 1 / 3", flush=True); rowsS = []
    for r in dev:
        if not os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")): continue
        path = os.path.join(DEV_OUT, f"x_s2_{'_'.join(gen_models)}_{r['name']}.pkl")
        if os.path.exists(path): rowsS.append(pickle.load(open(path, "rb"))); continue
        test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); arms = {"iaaft": c7.iaaft_ctx_rollout(ctx, c9.K * c9.L)}; p2 = os.path.join(DEV_OUT, f"roll_v2_{r['name']}.npy")
        if os.path.exists(p2): arms["v2_cl"] = np.load(p2)
        for nm in gen_models: arms[f"gen:{nm}"] = cl.closed_loop(c9.flat_predict, ctx, c9.K, c9.L, h_len=CFG.get(nm, BASECFG)["h_len"], correct=c9.cw_correct(get_model(nm), 12.0, True))
        pr = ridge_predictor(ctx); mb = get_model("ctxbase")
        for s0 in (0.3, 1.0, 3.0): arms[f"b2r{s0:g}"] = cl.closed_loop(pr, ctx, c9.K, c9.L, h_len=HH, correct=cw_correct_b2(mb, s0))
        row = dict(system=r["name"])
        for nm, x in arms.items():
            for k, v in metrics(x, fut, ctx, os_, r).items(): row[f"{nm}:{k}"] = v
        pickle.dump(row, open(path, "wb")); rowsS.append(row); print("S2", r["name"], {a: round(row[f"{a}:kl_rg"], 2) for a in arms}, flush=True)
    dS = pd.DataFrame(rowsS); AS = [c[:-len(":kl_rg")] for c in dS.columns if c.endswith(":kl_rg")]; n = len(dS); ia = dS["iaaft:dc_abs"]
    print(f"\n===== V3X S2 (n={n} dev10 systems; medians; closed loop) =====\n" + pd.DataFrame({m: {a: dS[f"{a}:{m}"].median() for a in AS} for m in ("kl_rg", "dc_abs", "copy", "stdr", "nrmse128")}).round(3).to_string())
    ref = dS["gen:pre12000:kl_rg"] if "gen:pre12000:kl_rg" in dS else None
    for a in AS:
        if a.startswith("gen:") and a != "gen:pre12000" and ref is not None:
            better = int((dS[f"{a}:kl_rg"] < ref).sum()); ok = dS[f"{a}:kl_rg"].median() <= 0.8 * ref.median() and better >= 7 and dS[f"{a}:dc_abs"].median() <= dS["gen:pre12000:dc_abs"].median() + 0.5 and 0.7 <= dS[f"{a}:stdr"].median() <= 1.4
            print(f"  {a:18s} kl {dS[f'{a}:kl_rg'].median():.2f} vs pre12000 {ref.median():.2f}; better on {better}/{n} -> {'IMPROVES-GENERATION' if ok else 'no'}")
    beat = [a for a in AS if a not in ("iaaft", "v2_cl") and dS[f"{a}:kl_rg"].median() <= 1.15 * dS["iaaft:kl_rg"].median() and (dS[f"{a}:dc_abs"] <= ia - 1).sum() >= 5 and 0.7 <= dS[f"{a}:stdr"].median() <= 1.4]
    print("BEATS-IAAFT:", beat if beat else "none (no arm has kl <= 1.15 x iaaft AND dc <= iaaft - 1 on >= 5/10 AND stdr in range)")
    print("V3V references (different run, same systems): ridgeC kl 7.63, rcC0.1 5.56, rcC0.3 3.84, iaaft 0.875; compare b2r arms against those.")
