# LANE: specialist corrector on ETT (E) and weather (W), LONG ROLLOUTS (768 steps = 6 chained chunks of 128), Panda-base (CPF) vs no-Panda (NP).
# Written 2026-11-25 BEFORE any number.  Dev data only (ETT eval slice = suite slice; weather eval = last 20% of weather.csv, identical windows to gap_check.py).  Test split untouched.
# Question: does a per-type specialist corrector (regression, L1) make Panda's long rollouts better than Panda AND than a per-series seasonal mean (the bar found in gap_check)?
# Design: types E (ETTh1/h2/m1/m2, 28 channel-series) and W (weather, 21 channels).  Series-level train / stop / eval segments (no overlap).  Per-type windows use their OWN rng
#   (default_rng(1000+type)), so windows do not depend on which other types are built; sha1 of every window set is logged and part of every cache name.
# Arms (same 0.25M V4Net-derived net, EMA, L1, plateau stopping as suite.py): CPF  y = last + (F-last) + Delta(x, F-last)   [F = Panda forecast]
#   S:E, S:W (specialists, 3 seeds), P (pooled E+W, no type id, 3 seeds); NP  y = last + G(x) + Delta(x) for S:E, S:W (seed 0; Panda-free control).
# Rollouts: every arm evaluated on ALL five eval sets (own type and off-type, off-type = negative-transfer check, needed for any router).  CPF arms re-call Panda on their own corrected history each chunk.
# References on the same windows: panda (chained), seasonal_mean (3 periods), seasonal_naive, ar16, hold, zero.
# Metrics (per window -> series mean -> type): MAE at h96/192/336/720 in context-sd units, spread ratio, psd (log-spectral distance, steps 336-768), marginal Wasserstein, VPT.
# AMENDMENT (2026-11-25, 15:55 IST, before any lane number): first-chunk (teacher-forced) training does not match long-rollout evaluation (exposure bias; my design error, inherited from the short-horizon nets).
#   Added arm family RO = no-Panda net trained on K=3 CHAINED chunks (loss averaged over chunks, previous chunk's prediction detached and fed back as context), specialists S:E, S:W and pooled P, seeds 0,1,2.  RO goes FIRST in the plan.
#   First-chunk CPF arms are reduced to seed 0 (control: tests whether Panda base + first-chunk training is enough).  NP first-chunk specialists seed 0 kept as the exposure-bias control.
#   R8 exposure bias:    RO_S_t <= 0.97 x NP_S_t (first-chunk, own type) at h336 AND h720  -> exposure bias matters.  R1/R2/R3/R5/R6 are applied to RO arms as well (RO is the main candidate).
#   Prior for R8: 55% (E), 50% (W).  Prior R1 (RO beats Panda) E 65%, W 45%; R2 (RO beats seasonal_mean) E 35%, W 30%.
# AMENDMENT 2 (2026-11-25, 12:30 IST, before any RP number): the rollout-aware wins so far come from a Panda-FREE net (RO).  Added arm family RP = CPF form  y = last + (F-last) + Delta(x, F-last)  trained on
#   Panda-chain-augmented contexts: for NRP train windows of length C+3H, Panda alone is rolled chunk by chunk (context_k = real context slid by Panda's own previous forecasts), and (context_k, F_k, truth_k), k=1..3, are the
#   training triples.  Cost: 3 Panda calls per window, offline once per type (NRP=4000 train + 800 stop windows).  Net sees Panda-driven drift, NOT its own (a DAgger round with the net's own drift is a stated follow-up if RP < RO).
#   Order: RO seed 0 (3 arms) -> RP seed 0 (3 arms) -> RO seeds 1,2 -> RP seeds 1,2 -> NP first-chunk controls.  The first-chunk CPF control is DROPPED by default (RP vs RO answers the Panda question; saves ~70 min of Panda calls); LANE_CPF=1 re-enables it.
#   R9 Panda used (the corrector claim):  RP_S_t <= 0.97 x RO_S_t at h336 AND h720 on own type (series-bootstrap CI of the mean log-ratio upper bound < 0).  Prior 35% (E), 40% (W).  If R9 fails but RP ~ RO, the win is a small forecaster, not a corrector.
#   R10 RP beats bars:   R1 and R2 applied to RP.  Priors: R1 E 75%, W 55%; R2 E 40%, W 35%.   R11 do-no-harm off-type: RP_S_t <= 1.03 x Panda on the OTHER type at h336 and h720 (a corrector built on Panda should not damage it off-type; RO did, S_W on ETT 1.13x).  Prior 50%.
#   Validity caveats: RP trains on Panda-driven drift and is evaluated on its own drift (mismatch); 4000 train windows per type (vs 12000 for RO) - RP vs RO therefore also differs in training-set size; Panda variance between processes (~0.6% at series level).
# AMENDMENT 3 (2026-11-25, 12:45 IST, before any RP number): SHAPE COMPARISON.  RP (Panda anchor, base = F-last) vs RPG (ridge anchor, F input only) vs RPS (seasonal-mean anchor, F input only); identical Panda-chain-augmented triples, net, seeds.
#   RPS (seasonal anchor) is IMPLEMENTED but OFF by default (LANE_SHAPES=F,G,S enables it): its per-window period picker is poor on training windows (checked on TRAIN windows only; correct pick rate: autocorrelation-argmax ETTh1 86%, ETTm1 58%, weather 23%; best variant tried, detrended ACF, 51% / 92% / 76%).
#   An RPS loss would therefore be confounded by period mis-picks.  A fair RPS test needs an oracle period per dataset (needs per-window dataset ids) or a real period classifier (part of the router work); deferred.  RPG is a forecaster-agnostic anchor; RP is not.
#   R12 shape matters:   RPG (and RPS if enabled) <= 0.97 x RP at h336 AND h720 on own type (CI upper < 0)  -> Panda anchor is not the best form; RP <= 0.97 x both -> Panda anchor best.  Else: no shape difference detected.
#   Priors (RP vs RPG only): RPG beats RP 40% on ETT, 40% on weather (my earlier 55%/50% was for the best of the shapes incl. the seasonal anchor).
#   Caveat: RPS inherits the seasonal baseline's hand-set periods, so a RPS win is partly "known periods" knowledge, not a learned property.
# PRE-STATED READINGS (type-level = mean over the type's series of series-mean MAE, seed-mean; CI = bootstrap over series of the mean log-ratio, 2000 resamples, seeds averaged first):
#   R1 beats Panda:      S_t CPF <= 0.97 x Panda at h336 AND h720, upper 95% CI of mean log-ratio < 0, and better than Panda on >= 60% of the type's series.
#   R2 beats seasonal:   same test against seasonal_mean (THE PRIMARY BAR: Panda is already beaten by it, so R1 without R2 means the corrector only recovers what a cheap baseline gives).
#   R3 do-no-harm:       S_t CPF <= 1.03 x Panda at h96, h192, h336, h720 on own type.
#   R4 Panda used:       CPF <= 0.97 x NP at h336 and h720 (own type, seed 0 comparison).
#   R5 specialisation:   S_t CPF <= 0.97 x P CPF on own type at h336 and h720.
#   R6 collapse flag:    an arm counts as a win only if its spread ratio is within [0.5, 2] x Panda's spread ratio on that type; otherwise "mean-collapse", not a win.
#   R7 distribution:     NOT a pass criterion (regression-only arms).  Reported: psd and marginal distance vs Panda / seasonal_mean; this is what a denoising stage would have to fix.
# DENOISING DECISION RULE (added 2026-11-25 16:10 IST, before any lane number; what this run can and cannot tell us about denoising)
#  The run trains regression only, so it cannot show that a denoiser works.  It can show whether a distributional gap is LEFT after regression, which is the precondition for denoising.
#  Reference levels come from gap_check (same windows): psd of "panda_h3_iaaft" (Panda 384 steps then IAAFT) per dataset = the distribution level a hand-off already reaches; seasonal_mean psd as second reference.
#  D-GO   (denoising has a measurable job): for a type, the best arm by MAE (passes R3 do-no-harm and h336/h720 <= 1.0 x Panda) has psd >= 2.0 x the hand-off psd on that type's datasets, OR spread ratio (pred std / true std, steps 336-768) outside [0.6, 1.6].
#  D-SKIP (no job for denoising on this type): best arm psd <= 1.3 x hand-off psd AND spread within [0.6, 1.6].
#  D-OPEN otherwise.  A type with no arm passing do-no-harm is D-OPEN by construction (nothing to add a denoiser to).
#  Also reported post hoc (no extra training): per-series G0 features (lag-1 autocorrelation, spectral flatness, ridge-explained variance) on eval contexts, to see whether any psd gap concentrates in series that pass the G0 gate (structured series) - descriptive only.
#  Priors: D-GO on ETT 60%, on weather 65% (Panda psd 3.3 / 2.2 vs hand-off 0.3 / 0.9 suggests a large gap; regression-only arms are likely to keep it).  D-SKIP on either 15%.
#  Not decided by this run: which denoising role (residual sampler / refiner / noise-augmented regressor), and whether any denoiser keeps the MAE win (needs the denoising run).  psd/marginal metrics rest on 8 overlapping windows per series and are noisy; treat factor-2 thresholds as coarse.
# Priors stated now: R1 E 60%, R1 W 35%, R2 E 30%, R2 W 25%, R3 E 60%, R3 W 45%, R4 E 40%, R5 35%.  Any other outcome is reported as "no support", not reinterpreted.
# Caveats stated now: 3 seeds; 8 overlapping windows/series; 12k training windows per type (suite used 30k); windows within a series overlap; weather is one dataset (21 correlated channels);
#   seasonal periods hand-set (24/96/144); regression-only (no denoising); one Panda; ETT eval slice is the same channels as training (later months); off-type eval uses the other type's windows.
import os, sys, time, hashlib, math
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane"))
os.environ.setdefault("SUITE_THREADS", "4")
import numpy as np, pandas as pd, torch
import suite as S
import gap_check as G
C, H, TT = S.C, S.H, 768
OUTD = os.environ["SUITE_OUT"]; os.makedirs(OUTD, exist_ok=True); os.makedirs(os.path.join(OUTD, "ck"), exist_ok=True)
DRY = os.environ.get("SUITE_DRY", "0") == "1"
NTRAIN = 600 if DRY else int(os.environ.get("LANE_NTRAIN", "12000")); NSTOP = 200 if DRY else int(os.environ.get("LANE_NSTOP", "2000"))
SEEDS = [int(s) for s in os.environ.get("LANE_SEEDS", "0").split(",")]; RO_SEEDS = [int(s) for s in os.environ.get("LANE_RO_SEEDS", "0,1,2").split(",")]; KRO = 3; NP_SEEDS = [int(s) for s in os.environ.get("LANE_NP_SEEDS", "0").split(",")]
ARMS = os.environ.get("LANE_ARMS", "S:E,S:W,P").split(","); NP_ARMS = os.environ.get("LANE_NP_ARMS", "S:E,S:W").split(",")
RON = int(os.environ.get("LANE_RO_N", "0")); SUF = os.environ.get("LANE_SUF", "")
NRP = 300 if DRY else int(os.environ.get("LANE_NRP", "4000")); NRPS = 100 if DRY else int(os.environ.get("LANE_NRPS", "800")); CPF_CTRL = os.environ.get("LANE_CPF", "0") == "1"
TYPES = ["E", "W"]; TID = {"E": 0, "W": 1}; ETT = ["ETTh1", "ETTh2", "ETTm1", "ETTm2"]
def log(*a): print(*a, flush=True)
def sha(a): return hashlib.sha1(np.ascontiguousarray(a).tobytes()).hexdigest()[:10]
# ------------------------------------------------------------------ data
def type_series(t):
    """train / stop series lists (1-D arrays)."""
    tr, va = [], []
    names = ETT if t == "E" else ["weather"]
    for nm in names:
        X = S.load_csv(nm)
        if X is None: log("missing", nm); continue
        if nm == "weather": tr_n, va_n = int(0.6 * len(X)), int(0.2 * len(X))
        else: u = 4 if nm.startswith("ETTm") else 1; tr_n, va_n = 12 * 30 * 24 * u, 4 * 30 * 24 * u
        for c in range(X.shape[1]): tr.append(X[:tr_n, c]); va.append(X[tr_n:tr_n + va_n, c])
    return tr, va
def build_type(t):
    rng = np.random.default_rng(1000 + TID[t]); tr, va = type_series(t)
    xt, yt = S.norm_windows(S.cut(tr, NTRAIN, rng)); xv, yv = S.norm_windows(S.cut(va, NSTOP, rng))
    log(f"[data] {t}: train {len(xt)} (sha {sha(xt)}) stop {len(xv)} (sha {sha(xv)})")
    return dict(train=dict(x=xt, y=yt), stop=dict(x=xv, y=yv))
def panda_cached(t, split, x):
    f = os.path.join(OUTD, f"pc_{t}_{split}_{len(x)}_{sha(x)}.npy")
    if os.path.exists(f): return np.load(f)
    t0 = time.time(); p = S.panda_batch(x); np.save(f, p); log(f"  [panda] {t} {split}: {len(x)} windows in {time.time() - t0:.0f}s"); return p
def eval_sets():
    D = G.datasets(); EV = {}
    for dn in ETT + ["weather"]:
        if dn not in D: continue
        d = D[dn]; E = S.eval_windows(d["ev"], d["nper"], np.random.default_rng(7), hor=TT)
        x = np.concatenate([e[1] for e in E]); y = np.concatenate([e[2] for e in E])[:, :TT]; grp = np.concatenate([[e[0]] * len(e[1]) for e in E])
        EV[dn] = dict(x=x, y=y, grp=grp, period=d["period"], type="W" if dn == "weather" else "E"); log(f"[eval] {dn}: {len(x)} windows, {len(set(grp))} series (sha {sha(x)})")
    return EV
def panda_chain_cached(dn, x):
    """reuse gap_check's chain (same windows) after a 16-window check; Panda is deterministic and batch-size invariant (checked 2026-11-25)."""
    for d in (os.path.join("results_confirm13", "gapcheck"), OUTD):
        f = os.path.join(d, f"panda_chain_{dn}.npy")
        if os.path.exists(f):
            P = np.load(f)
            if len(P) == len(x) and np.allclose(S.panda_batch(x[:16]), P[:16, :H], atol=1e-4): log(f"  [panda chain] {dn}: reused {f}"); return P
    t0 = time.time(); P = G.chain(S.panda_batch, x); np.save(os.path.join(OUTD, f"panda_chain_{dn}.npy"), P); log(f"  [panda chain] {dn}: computed in {time.time() - t0:.0f}s"); return P
# ------------------------------------------------------------------ arms
def make_sets(DATA, tt, fc_on):
    """returns TR, SP dicts type -> dict(x,y,F,G,tid) and the ridge object used for G (None for CPF)."""
    if fc_on:
        g = None
        def ag(t, sp): D = DATA[t][sp]; return dict(x=D["x"], y=D["y"], F=D["F"], tid=np.full(len(D["x"]), TID[t]), G=(D["F"] - D["x"][:, -1:]).astype(np.float32))
    else:
        x = np.concatenate([DATA[t]["train"]["x"] for t in tt]); y = np.concatenate([DATA[t]["train"]["y"] for t in tt]); g = S.fit_G(x, y)
        def ag(t, sp): D = DATA[t][sp]; return dict(x=D["x"], y=D["y"], F=None, tid=np.full(len(D["x"]), TID[t]), G=g(S.feats(D["x"])).astype(np.float32))
    return {t: ag(t, "train") for t in tt}, {t: ag(t, "stop") for t in tt}, g

# ------------------------------------------------------------------ anchors for the shape comparison (RP: Panda anchor, RPG: ridge anchor, RPS: seasonal anchor; all three take Panda's forecast F as input)
PERIODS = (24, 96, 144)
def pick_period(x):
    """per-window period = smallest candidate whose context autocorrelation is within 0.05 of the best (hand-set candidate list, same as the seasonal baseline's periods)."""
    xc = x - x.mean(1, keepdims=True); den = (xc ** 2).sum(1) + 1e-9; r = np.stack([(xc[:, p:] * xc[:, :-p]).sum(1) / den for p in PERIODS], 1)
    return np.array([PERIODS[int(np.where(r[i] >= r[i].max() - 0.05)[0][0])] for i in range(len(x))])
def seas_forecast(x, k=3):
    P = pick_period(x); out = np.zeros((len(x), H), np.float32)
    for p in set(P.tolist()):
        m = P == p; K = max(1, min(k, C // p)); tile = np.mean([x[m][:, C - (j + 1) * p:C - j * p] for j in range(K)], 0); out[m] = np.stack([tile[:, i % p] for i in range(H)], 1)
    return out
def make_sets_anchor(D_RP, tt, anchor):
    """anchor 'F': base = F-last (no ridge); 'G': ridge fit on the arm's training triples (F is input only); 'S': seasonal forecast - last (F is input only)."""
    g = None
    if anchor == "G": g = S.fit_G(np.concatenate([D_RP[t]["train"]["x"] for t in tt]), np.concatenate([D_RP[t]["train"]["y"] for t in tt]))
    def base(x, F):
        if anchor == "F": return (F - x[:, -1:]).astype(np.float32)
        if anchor == "G": return g(S.feats(x)).astype(np.float32)
        return (seas_forecast(x) - x[:, -1:]).astype(np.float32)
    if anchor == "S":
        for t in tt: u, c = np.unique(pick_period(D_RP[t]["train"]["x"]), return_counts=True); log(f"  [period picks] {t} train: {dict(zip(u.tolist(), c.tolist()))}")
    ag = lambda t, sp: dict(x=D_RP[t][sp]["x"], y=D_RP[t][sp]["y"], F=D_RP[t][sp]["F"], tid=np.full(len(D_RP[t][sp]["x"]), TID[t]), G=base(D_RP[t][sp]["x"], D_RP[t][sp]["F"]))
    return {t: ag(t, "train") for t in tt}, {t: ag(t, "stop") for t in tt}, g
def get_arm(name, sd, fc_on, DATA, ro=False, rp=False, anchor="F"):
    kind, tt = (name.split(":")[0], [name.split(":")[1]]) if name.startswith("S:") else (name, TYPES); tag = (("RP" + {"F": "", "G": "G", "S": "S"}[anchor]) if rp else (("RO" + SUF) if ro else ("CPF" if fc_on else "NP"))) + "_" + name.replace(":", "_") + f"_s{sd}"
    f = os.path.join(OUTD, "ck", tag + ".pt"); bm = "F" if (fc_on and (not rp or anchor == "F")) else "G"
    if os.path.exists(f):
        ck = torch.load(f, weights_only=False, map_location="cpu"); arm = S.Arm(kind, fc_on, tt, sd, bm); arm.ema.load_state_dict(ck["ema"]); r = None
        if ck["mx"] is not None: r = S.Ridge(); r.mx, r.my, r.W = ck["mx"], ck["my"], ck["W"]
        log(f"  [ck] loaded {tag}"); return arm, r, tag
    arm = S.Arm(kind, fc_on, tt, sd, bm); log(f"\n=== {tag}: params {arm.n_params()} types {tt} ===")
    if ro: _, g = ro_train(arm, DATA["_ro"], tt, tag)
    elif rp: TR, SP, g = make_sets_anchor(DATA["_rp"], tt, anchor); S.train_arm(arm, TR, SP, tag)
    else: TR, SP, g = make_sets(DATA, tt, fc_on); S.train_arm(arm, TR, SP, tag)
    torch.save(dict(ema=arm.ema.state_dict(), mx=None if g is None else g.mx, my=None if g is None else g.my, W=None if g is None else g.W, stopped=arm.stopped), f)
    return arm, g, tag
def arm_step(arm, r, fc_on, tid, anchor="F"):
    def step(h):
        last = h[:, -1:]
        if fc_on and anchor == "F": F = S.panda_batch(h); base = (F - last).astype(np.float32)
        elif fc_on and anchor == "G": F = S.panda_batch(h); base = r(S.feats(h)).astype(np.float32)
        elif fc_on: F = S.panda_batch(h); base = (seas_forecast(h) - last).astype(np.float32)
        else: F = None; base = r(S.feats(h)).astype(np.float32)
        return arm.predict(h, F, base, np.full(len(h), tid))
    return step

# ------------------------------------------------------------------ rollout-aware (RO) no-Panda arm
def build_ro(t):
    rng = np.random.default_rng(2000 + TID[t]); tr, va = type_series(t); n = C + KRO * H
    xt, yt = S.norm_windows(S.cut(tr, NTRAIN, rng, ncond=n)); xt, yt = (xt[:RON], yt[:RON]) if RON else (xt, yt); xv, yv = S.norm_windows(S.cut(va, NSTOP, rng, ncond=n)); log(f"[data RO] {t}: train {len(xt)} (sha {sha(xt)}) stop {len(xv)} (sha {sha(xv)})")
    return dict(train=dict(x=xt, y=yt), stop=dict(x=xv, y=yv))
def ro_forward(arm, g, x, Y, tid, net):
    """chain KRO chunks; returns mean L1 over chunks.  g = (mx,my,W) torch tensors.  previous prediction detached."""
    B = x.shape[0]; ctx = x; loss = 0.0; z = torch.zeros(B, H, device=S.DEV); zz = torch.zeros(B, device=S.DEV)
    for k in range(KRO):
        last = ctx[:, -1:]; ci = ctx - last; base = (ci - g[0]) @ g[2] + g[1]; res = net(ci, z, z, zz, zz, tid)
        pred = last + base + res; loss = loss + (pred - Y[:, k * H:(k + 1) * H]).abs().mean(); ctx = torch.cat([ctx[:, H:], pred.detach()], 1)
    return loss / KRO
def ro_train(arm, RO, tt, tag):
    x = np.concatenate([RO[t]["train"]["x"] for t in tt]); y = np.concatenate([RO[t]["train"]["y"] for t in tt]); gr = S.fit_G(x, y[:, :H])
    g = (torch.from_numpy(gr.mx.astype(np.float32)).to(S.DEV), torch.from_numpy(gr.my.astype(np.float32)).to(S.DEV), torch.from_numpy(gr.W.astype(np.float32)).to(S.DEV))
    rng = np.random.default_rng(arm.seed); opt = torch.optim.AdamW(arm.net.parameters(), lr=1e-3, weight_decay=1e-4); best = [1e9, 0]; bad = None; t0 = time.time(); run = 0.0
    sched = lambda it: 1e-3 * (0.5 * (1 + math.cos(math.pi * it / S.CAP))) * min(1.0, it / 200)
    T = lambda a: torch.from_numpy(a.astype(np.float32)).to(S.DEV); tid_of = lambda t, n: torch.full((n,), TID[t], dtype=torch.long, device=S.DEV)
    for it in range(1, S.CAP + 1):
        parts = []
        for i, t in enumerate(tt):
            n = 128 // len(tt) + (1 if i < 128 % len(tt) else 0); D = RO[t]["train"]; j = rng.integers(0, len(D["x"]), n); parts.append((D["x"][j], D["y"][j], np.full(n, TID[t])))
        xb = T(np.concatenate([p[0] for p in parts])); yb = T(np.concatenate([p[1] for p in parts])); tb = torch.from_numpy(np.concatenate([p[2] for p in parts]).astype(np.int64)).to(S.DEV)
        arm.net.train()
        for gp in opt.param_groups: gp["lr"] = sched(it)
        loss = ro_forward(arm, g, xb, yb, tb, arm.net); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(arm.net.parameters(), 1.0); opt.step(); run = 0.98 * run + 0.02 * float(loss) if it > 1 else float(loss)
        dcy = min(0.999, (1 + it) / (10 + it))
        with torch.no_grad():
            for pe, pn in zip(arm.ema.parameters(), arm.net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
        if it % S.EVAL_EVERY == 0:
            with torch.no_grad():
                errs = [float(ro_forward(arm, g, T(RO[t]["stop"]["x"]), T(RO[t]["stop"]["y"]), tid_of(t, len(RO[t]["stop"]["x"])), arm.ema)) for t in tt]
            e = float(np.mean(errs))
            if e < best[0]: best = [e, it]; bad = {k: v.clone() for k, v in arm.ema.state_dict().items()}
            log(f"    [{tag}] step {it} train {run:.4f} | held-out chained L1 {e:.4f} | best {best[1]} | {time.time() - t0:.0f}s")
            if it - best[1] >= S.PATIENCE: break
    if bad is not None: arm.ema.load_state_dict(bad)
    arm.stopped = best[1]; return arm, gr

# ------------------------------------------------------------------ Panda-in-the-loop rollout-aware arm (RP): Panda-chain-augmented CPF
def build_rp(t, RO):
    """offline: for the first NRP train / NRPS stop RO windows (length C+KRO*H), roll PANDA ALONE chunk by chunk (Panda-driven context drift), store (context_k, F_k, truth chunk k) for k=1..KRO."""
    out = {}
    for sp, n in (("train", NRP), ("stop", NRPS)):
        x = RO[t][sp]["x"][:n]; y = RO[t][sp]["y"][:n]; f = os.path.join(OUTD, f"rp_{t}_{sp}_{len(x)}_{sha(x)}.npz")
        if os.path.exists(f): z = np.load(f); X, F = z["X"], z["F"]
        else:
            t0 = time.time(); ctx = x.copy(); xs, Fs = [], []
            for k in range(KRO): Fk = S.panda_batch(ctx); xs.append(ctx.copy()); Fs.append(Fk); ctx = np.concatenate([ctx[:, H:], Fk], 1)
            X, F = np.concatenate(xs), np.concatenate(Fs); np.savez(f, X=X, F=F); log(f"  [panda RP] {t} {sp}: {len(x)} windows x {KRO} chunks in {time.time() - t0:.0f}s")
        Y = np.concatenate([y[:, k * H:(k + 1) * H] for k in range(KRO)]); out[sp] = dict(x=X, y=Y, F=F)
    return out
# ------------------------------------------------------------------ evaluation
def add_rows(rows, dn, arm, seed, P, EVd):
    M = G.metrics(P, EVd["y"])
    for g in sorted(set(EVd["grp"])):
        m = EVd["grp"] == g; rows.append(dict(dataset=dn, type=EVd["type"], arm=arm, seed=seed, series=g, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in M.items()}))
def main():
    EV = eval_sets(); fres = os.path.join(OUTD, "lane_rows.csv"); rows = pd.read_csv(fres).to_dict("records") if os.path.exists(fres) else []
    done = {(r["arm"], r["seed"], r["dataset"]) for r in rows}; save = lambda: pd.DataFrame(rows).to_csv(fres, index=False)
    # references
    for dn, d in EV.items():
        if ("panda", -1, dn) in done: continue
        x = d["x"]; refs = {"hold": G.chain(G.s_hold, x), "zero": G.chain(G.s_zero, x), "ar16": G.chain(G.s_ar16, x), "seasonal_naive": G.chain(G.s_seasonal(d["period"], 1), x), "seasonal_mean": G.chain(G.s_seasonal(d["period"], 3), x), "panda": panda_chain_cached(dn, x)}
        for an, P in refs.items(): add_rows(rows, dn, an, -1, P, d)
        save(); log(f"  [ref] {dn} done")
    DATA = {t: build_type(t) for t in TYPES}
    LAZY = {"done": False}
    def need_panda():
        if LAZY["done"]: return
        for t in TYPES:
            for sp in ("train", "stop"): DATA[t][sp]["F"] = panda_cached(t, sp, DATA[t][sp]["x"])
        LAZY["done"] = True
    DATA["_ro"] = {t: build_ro(t) for t in TYPES}
    RPD = {"d": None}
    def need_rp():
        if RPD["d"] is None: RPD["d"] = {t: build_rp(t, DATA["_ro"]) for t in TYPES}; DATA["_rp"] = RPD["d"]
    sd0 = RO_SEEDS[:1]; sdx = RO_SEEDS[1:]
    SH = [x for x in os.environ.get("LANE_SHAPES", "F,G").split(",") if x]
    plan = ([(a, sd, False, True, False, "F") for sd in sd0 for a in ARMS] + [(a, sd, True, False, True, an) for sd in sd0 for an in SH for a in ARMS] + [(a, sd, False, True, False, "F") for sd in sdx for a in ARMS] + [(a, sd, True, False, True, an) for sd in sdx for an in SH for a in ARMS]
            + [(a, sd, False, False, False, "F") for a in NP_ARMS if a for sd in NP_SEEDS] + ([(a, sd, True, False, False, "F") for a in ARMS for sd in SEEDS] if CPF_CTRL else []))
    for name, sd, fc_on, ro, rp, an in plan:
        tag = (("RP" + {"F": "", "G": "G", "S": "S"}[an]) if rp else (("RO" + SUF) if ro else ("CPF" if fc_on else "NP"))) + "_" + name.replace(":", "_")
        if all((tag, sd, dn) in done for dn in EV): continue
        if rp: need_rp()
        elif fc_on: need_panda()
        arm, r, _ = get_arm(name, sd, fc_on, DATA, ro, rp, an)
        for dn, d in EV.items():
            if (tag, sd, dn) in done: continue
            t0 = time.time(); P = G.chain(arm_step(arm, r, fc_on, TID[d["type"]], an), d["x"]); add_rows(rows, dn, tag, sd, P, d); done.add((tag, sd, dn)); save(); log(f"  [roll] {tag} s{sd} on {dn}: {time.time() - t0:.0f}s")
    summarise(pd.DataFrame(rows))
def boot_ci(v, n=2000, seed=0):
    rng = np.random.default_rng(seed); v = np.asarray(v); m = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(n)]); return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))
def summarise(R):
    out = []; L = lambda *a: out.append(" ".join(str(x) for x in a))
    R = R.copy(); H_ = [f"mae{h}" for h in G.HZ]
    # seed-mean per (type, arm, series)
    A = R.groupby(["type", "arm", "series"])[H_ + ["spread", "psd", "marg", "vpt"]].mean().reset_index()
    for t in TYPES:
        L(f"\n=== type {t}: mean over series of series-mean metrics (seed-mean) ===")
        T = A[A.type == t]; tb = T.groupby("arm")[H_ + ["spread", "psd", "marg", "vpt"]].mean(); pa = tb.loc["panda"]; sm = tb.loc["seasonal_mean"]
        tb["r336_panda"] = tb.mae336 / pa.mae336; tb["r720_panda"] = tb.mae720 / pa.mae720; tb["r336_seas"] = tb.mae336 / sm.mae336; tb["r720_seas"] = tb.mae720 / sm.mae720
        L(tb.round(4).to_string())
        P = T[T.arm == "panda"].set_index("series"); Sx = T[T.arm == "seasonal_mean"].set_index("series")
        for a in sorted(set(T.arm) - {"panda", "seasonal_mean", "hold", "zero", "ar16", "seasonal_naive"}):
            X = T[T.arm == a].set_index("series")
            if len(X) < 3: continue
            for h in (336, 720):
                k = f"mae{h}"; lp = np.log((X[k] / P[k]).dropna()); ls = np.log((X[k] / Sx[k]).dropna()); cp, cs = boot_ci(lp.values), boot_ci(ls.values)
                L(f"  {a:14s} h{h}: vs panda ratio {np.exp(lp.mean()):.3f} CI[{np.exp(cp[0]):.3f},{np.exp(cp[1]):.3f}] better {np.mean(lp < 0):.0%} | vs seasonal ratio {np.exp(ls.mean()):.3f} CI[{np.exp(cs[0]):.3f},{np.exp(cs[1]):.3f}] better {np.mean(ls < 0):.0%} | spread {X.spread.mean() / P.spread.mean():.2f}x panda")
    open(os.path.join(OUTD, "lane_summary.txt"), "w").write("\n".join(out)); print("\n".join(out), flush=True)
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "summary": summarise(pd.read_csv(os.path.join(OUTD, "lane_rows.csv")))
    else: main()
