# HIGH-NOISE TEST -- is the denoiser starved of high-noise (regression-like) training samples?  (cells 1-3 must have run.)  Same level-matched duplicate-free split as single2, same net (d=96, 3 layers), same 4000 steps, seed 0.
# Hypothesis (not established): in EDM training the noise level is lognormal(-1.2, 1.2) (median 0.30, sigma_data=1), so <0.5% of samples have sigma>5, while sampling starts at sigma_max=20 and spends its first steps there; at high sigma the optimal denoiser is the conditional MEAN given the context, so the context-dependent mean may never be learned -> the net ignores context/forecast.
# Arms: W0 = standard lognormal (baseline re-run with the MAE-of-mean readout; same seed => should reproduce the single2 CRPS numbers up to the different noise generator); W1 = wider lognormal (P_mean 0.0, P_std 2.0); W2 = 25% of samples with sigma ~ logUniform(3, 50) + 75% standard.  Compared with the baseline denoising arms already run in single2 (same seed/split; A1 0.959|0.772, A2 0.904|1.023, A3 1.154|0.946 for h32 all-level in-system true/surr | true/shuf at step 4000).
# Extra control (new): MAE of the SAMPLE MEAN of the denoiser at h16/32/128 against shuffled context, ridge-AR(16), hold-last and the analog oracle, so the denoiser can be compared with the regression net (reg_*.csv) on the same scale.
# Pre-stated readings (before any result):
#   H1  high-noise starvation is a limit if, at step 4000 on >= 2 of the 3 systems tested, either W1 or W2 lowers h32 all-level in-system true/shuf by >= 0.10 AND lowers true/surr by >= 0.05 relative to the baseline arm of that system.
#   H2  it is NOT the limit if both ratios stay within +-0.05 of the baseline on all systems tested.
#   H3  in between = inconclusive.  Report the MAE-of-mean ratios (true/shuf, true/AR, true/hold, true/oracle) either way.
# Expectations stated now: H1 medium-low.  Caveats: one seed, ~24 held-out series per system, MAE of a sample mean vs CRPS are different quantities, the baseline arms are single2 runs (deterministic, identical seed).
import csv
NS_C = int(os.environ.get("CURVE_NS", "5")); NPL = int(os.environ.get("SINGLE_NPL", "8")); STEPS = int(os.environ.get("SINGLE_STEPS", "4000")); SEED = int(os.environ.get("SINGLE_SEED", "0"))
SN = tuple(int(x) for x in os.environ.get("SINGLE_SNAPS", "1000,2000,4000").split(","))
ARMS_RUN = os.environ.get("SINGLE_ARMS", "ORACLE,A1,A2,A3,P3").split(","); THREADS = int(os.environ.get("SINGLE_THREADS", "2"))
torch.set_num_threads(THREADS)
rng_s = np.random.default_rng(77)
cand = [s for s in sorted(PSYS) if PSYS[s]["D"] <= 3 and PSYS[s]["X"].shape[0] >= int(os.environ.get("SINGLE_MINN", "10")) and PSYS[s]["X"].shape[1] >= 1300]
SYS = [cand[i] for i in np.sort(rng_s.choice(len(cand), 3, replace=False))]
print("systems:", SYS, "| trajectories x T x D:", [PSYS[s]["X"].shape for s in SYS], flush=True)
def blocks(N):  # [(level, start, stop)] of the concatenated PSYS trajectories (order level1, level3, level9)
    return [(1, 0, 6), (3, 6, 18), (9, 18, 24)] if N == 24 else [(3, 0, N)]
def held_idx(N):
    if N == 24: return {1: [5], 3: [15, 16, 17], 9: [23]}
    k = max(1, int(round(0.2 * N))); return {3: list(range(N - k, N))}
def chan(X): return np.concatenate([X[:, :, c:c + 1] for c in range(X.shape[2])], 0)
TRAIN = {}; HELD = {}
for nm in SYS:
    X = PSYS[nm]["X"].astype(np.float64); N = len(X); hi = held_idx(N); allh = sorted(i for v in hi.values() for i in v)
    TRAIN[nm] = chan(X[[i for i in range(N) if i not in allh]]).astype(np.float32); HELD[nm] = {lv: chan(X[v]) for lv, v in hi.items()}
print("train series / held series per level:", {nm: (len(TRAIN[nm]), {lv: len(v) for lv, v in HELD[nm].items()}) for nm in SYS}, flush=True)
rng_e = np.random.default_rng(2025); EV = {}
for nm in SYS:
    H_, T_, L_ = [], [], []
    for lv, X in HELD[nm].items():
        for j in rng_e.choice(len(X), NPL, replace=True):
            s0 = int(rng_e.integers(0, X.shape[1] - 640)); w = X[j, s0:s0 + 640, 0]; mu, sd = w[:512].mean(), w[:512].std(); sd = sd if sd > 1e-6 else 1.0; H_.append((w[:512] - mu) / sd); T_.append((w[512:] - mu) / sd); L_.append(lv)
    EV[nm] = (np.array(H_, np.float32), np.array(T_, np.float32), np.array(L_))
HZC = (16, 32, 128); SURR = {}
for nm, (h, t, lv) in EV.items():
    sam = np.stack([c7.iaaft_ctx_rollout(h[:, :, None], 128, seed=1000 * s)[:, :, 0] for s in range(NS_C)]); SURR[nm] = {hz: v4.crps_fair(sam[:, :, :hz], t[:, :hz]) for hz in HZC}
def summarise(tr_arr, sh_arr, su_arr, lv):
    out = {}
    for tag, m_ in [("all", np.ones(len(lv), bool))] + [(int(l), lv == l) for l in np.unique(lv)]: out[tag] = (float(np.median(tr_arr[m_])), float(np.median(sh_arr[m_])) if sh_arr is not None else float("nan"), float(np.median(su_arr[m_])))
    return out
def evalm(m):
    res = {}
    for nm, (h, t, lv) in EV.items():
        S_ = m.sample(h, None, n=NS_C, seed=1); Ss = m.sample(np.roll(h, 1, 0), None, n=NS_C, seed=1)
        for hz in HZC: res[(nm, hz)] = summarise(v4.crps_fair(S_[:, :, :hz], t[:, :hz]), v4.crps_fair(Ss[:, :, :hz], t[:, :hz]), SURR[nm][hz], lv)
    return res
def analog(nm, K=8, QL=16, stride=3, offset=False):
    lib_v, lib_f = [], []
    for s in TRAIN[nm]:
        z = (s[:, 0] - s[:, 0].mean()) / max(float(s[:, 0].std()), 1e-6)
        for t0 in range(QL, len(z) - 128, stride): lib_v.append(z[t0 - QL:t0]); lib_f.append(z[t0:t0 + 128])
    lv_, lf_ = np.array(lib_v, np.float32), np.array(lib_f, np.float32); h = EV[nm][0]; q = h[:, -QL:]
    d = (q ** 2).sum(1)[:, None] + (lv_ ** 2).sum(1)[None] - 2 * q @ lv_.T; idx = np.argsort(d, 1)[:, :K]; fut = lf_[idx]   # [B,K,128]
    if offset: fut = fut - lv_[idx][:, :, -1:] + q[:, None, -1:]
    return fut.transpose(1, 0, 2)

VARIANT = os.environ.get("WIDE_VAR", "W2"); ARMS_RUN = os.environ.get("WIDE_ARMS", "A1,A3").split(",")
class V4W(v4.V4):
    def fit(s, bank, steps=4000, bs=128, lr=1e-3, seed=0, log_every=1000, callback=None, cb_steps=()):
        rng = np.random.default_rng(seed); opt = torch.optim.AdamW(s.net.parameters(), lr=lr, weight_decay=1e-4); t0 = time.time(); run = 0.0; g_ = torch.Generator().manual_seed(seed + 99)
        for it in range(1, steps + 1):
            for g in opt.param_groups: g["lr"] = lr * min(1.0, it / 300) * (0.01 + 0.99 * 0.5 * (1 + math.cos(math.pi * it / steps)))
            b = bank.sample(bs, rng); hist, chunk = b["hist"][..., 0], b["chunk"][..., 0]; fc, has = v4.make_fc(hist, chunk, rng, s.probs)
            ctx, fct, y, st = s.prep(hist, fc, chunk); has_t = torch.from_numpy(has)
            if VARIANT == "W1": sig = torch.exp(0.0 + 2.0 * torch.randn(bs, generator=g_))
            elif VARIANT == "W2":
                sig = torch.exp(-1.2 + 1.2 * torch.randn(bs, generator=g_)); hi = torch.rand(bs, generator=g_) < 0.25
                sig = torch.where(hi, torch.exp(math.log(3.0) + (math.log(50.0) - math.log(3.0)) * torch.rand(bs, generator=g_)), sig)
            else: sig = torch.exp(-1.2 + 1.2 * torch.randn(bs, generator=g_))   # W0 = standard lognormal (baseline, re-run so it also gets the MAE-of-mean readout)
            xn = y + sig[:, None] * torch.randn(y.shape, generator=g_)
            den, _ = s._D(s.net, ctx, xn, fct, has_t, sig); w = (sig ** 2 + s.SD ** 2) / (sig * s.SD) ** 2; loss = (w[:, None] * (den - y) ** 2).mean()
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(s.net.parameters(), 1.0); opt.step()
            with torch.no_grad():
                dcy = min(0.999, (1 + it) / (10 + it))
                for pe, pn in zip(s.ema.parameters(), s.net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
            run = 0.98 * run + 0.02 * loss.item() if it > 1 else loss.item()
            if it % log_every == 0: print(f"    step {it}/{steps} loss {run:.4f} ({time.time() - t0:.0f}s)", flush=True)
            if callback is not None and it in cb_steps: s.ema.eval(); callback(it, run)
        s.ema.eval(); return s
def mae(p, t, hz): return np.abs(p[:, :hz] - t[:, :hz]).mean(1)
BASE = {}
for nm, (h, t, lv) in EV.items():
    ar = v4.fc_ar(h.astype(np.float64)); hold = v4.fc_hold(h); orc = analog(nm).mean(0)
    BASE[nm] = {hz: dict(ar=mae(ar, t, hz), hold=mae(hold, t, hz), oracle=mae(orc, t, hz)) for hz in HZC}

# ============================ STAGE 2 -- long-horizon rollouts of the Stage-1 checkpoints (inference only) ============================
# Question: does a trained net add anything to long rollouts beyond the cheap spectral wrapper?  Dev (pretraining) systems A1-A3, HELD-OUT series only; test split untouched.
# Pre-stated readings (written before any number): L1 some non-bar arm beats iaaft_ctx on D_stsp AND D_H AND kl_rg (system medians) on >=2 of 3 systems; L2 R's MAE at h128 (EV windows) <= raw Panda on >=2 of 3;
# L3 denoiser arms (W2, W2s, RC) not lower than R_proj by >=0.5 nat D_stsp on >=2 of 3 -> the learned denoiser is not the source of distribution quality.
import pickle, pandas as pd
from scipy.signal import welch
MODE = "PFRES"; ZP = dict(none=0.2, hold=0.1, ar=0.3, corrupt=0.2, shifted=0.2)
class V4Reg(v4.V4):
    def fit(s, bank, steps=4000, bs=128, lr=1e-3, seed=0, log_every=1000, callback=None, cb_steps=()):
        rng = np.random.default_rng(seed); opt = torch.optim.AdamW(s.net.parameters(), lr=lr, weight_decay=1e-4); t0 = time.time(); run = 0.0
        z = torch.zeros(bs, 128); zh = torch.zeros(bs); zc = torch.zeros(bs)
        for it in range(1, steps + 1):
            for g in opt.param_groups: g["lr"] = lr * min(1.0, it / 300) * (0.01 + 0.99 * 0.5 * (1 + math.cos(math.pi * it / steps)))
            b = bank.sample(bs, rng); hist, chunk = b["hist"][..., 0], b["chunk"][..., 0]
            ctx, _, y, st = s.prep(hist, np.zeros((bs, 128), np.float32), chunk)
            F = s.net(ctx, z, z, zh, zc); loss = (F - y).abs().mean()
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(s.net.parameters(), 1.0); opt.step()
            with torch.no_grad():
                dcy = min(0.999, (1 + it) / (10 + it))
                for pe, pn in zip(s.ema.parameters(), s.net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
            run = 0.98 * run + 0.02 * loss.item() if it > 1 else loss.item()
            if it % log_every == 0: print(f"    step {it}/{steps} L1 {run:.4f} ({time.time() - t0:.0f}s)", flush=True)
            if callback is not None and it in cb_steps: s.ema.eval(); callback(it, run)
        s.ema.eval(); return s
    @torch.no_grad()
    def predict(s, hist):
        B = len(hist); ctx, _, _, st = s.prep(hist.astype(np.float32), np.zeros((B, 128), np.float32)); z = torch.zeros(B, 128)
        F = s.ema(ctx, z, z, torch.zeros(B), torch.zeros(B)); return s.unprep(F.numpy(), st)

class V4P(v4.V4):
    def _batch(s, bank, bs, rng):
        b = bank.sample(bs, rng); hist, chunk, pfc = b["hist"][..., 0], b["chunk"][..., 0], b["pfc"]; fc, has = v4.make_fc(hist, chunk, rng, ZP); m = rng.random(bs) < P_PANDA; fc[m] = pfc[m]; has[m] = 1.0
        ctx, fct, y, st = s.prep(hist, fc, chunk); has_t = torch.from_numpy(has); base = fct * has_t[:, None]; return ctx, fct, y, has_t, base
    def fit(s, bank, steps=4000, bs=128, lr=1e-3, seed=0, log_every=1000, callback=None, cb_steps=()):
        rng = np.random.default_rng(seed); opt = torch.optim.AdamW(s.net.parameters(), lr=lr, weight_decay=1e-4); t0 = time.time(); run = 0.0; g_ = torch.Generator().manual_seed(seed + 99); z = torch.zeros(bs, 128); zh = torch.zeros(bs)
        for it in range(1, steps + 1):
            for g in opt.param_groups: g["lr"] = lr * min(1.0, it / 300) * (0.01 + 0.99 * 0.5 * (1 + math.cos(math.pi * it / steps)))
            ctx, fct, y, has_t, base = s._batch(bank, bs, rng); yr = y - base
            if MODE == "PFREG": F = s.net(ctx, z, fct, has_t, zh); loss = (F - yr).abs().mean()
            else:   # PFRES: residual denoiser, W2 noise (standard low-noise coverage + 25% high-noise mixture)
                sig = torch.exp(-1.2 + 1.2 * torch.randn(bs, generator=g_)); hi = torch.rand(bs, generator=g_) < 0.25
                sig = torch.where(hi, torch.exp(math.log(3.0) + (math.log(50.0) - math.log(3.0)) * torch.rand(bs, generator=g_)), sig); xn = yr + sig[:, None] * torch.randn(yr.shape, generator=g_)
                den, _ = s._D(s.net, ctx, xn, fct, has_t, sig); w = (sig ** 2 + s.SD ** 2) / (sig * s.SD) ** 2; loss = (w[:, None] * (den - yr) ** 2).mean()
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(s.net.parameters(), 1.0); opt.step()
            with torch.no_grad():
                dcy = min(0.999, (1 + it) / (10 + it))
                for pe, pn in zip(s.ema.parameters(), s.net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
            run = 0.98 * run + 0.02 * loss.item() if it > 1 else loss.item()
            if it % log_every == 0: print(f"    step {it}/{steps} loss {run:.4f} ({time.time() - t0:.0f}s)", flush=True)
            if callback is not None and it in cb_steps: s.ema.eval(); callback(it, run)
        s.ema.eval(); return s
    @torch.no_grad()
    def _prep_eval(s, hist, fc):
        B = len(hist); has = np.zeros(B, np.float32) if fc is None else np.ones(B, np.float32); fc_ = np.zeros((B, v4.H_LEN), np.float32) if fc is None else fc
        ctx, fct, _, st = s.prep(hist.astype(np.float32), fc_.astype(np.float32)); has_t = torch.from_numpy(has); return ctx, fct, has_t, fct * has_t[:, None], st
    @torch.no_grad()
    def predict_mean(s, hist, fc):   # deterministic readout. PFREG: base + regression output. PFRES: base + D(x=0, sigma=20) ~ conditional mean of the residual (no sampling noise)
        ctx, fct, has_t, base, st = s._prep_eval(hist, fc); B = len(hist)
        if MODE == "PFREG": F = s.ema(ctx, torch.zeros(B, 128), fct, has_t, torch.zeros(B))
        else: F, _ = s._D(s.ema, ctx, torch.zeros(B, 128), fct, has_t, torch.full((B,), 20.0))
        return s.unprep((F + base).numpy(), st)
    @torch.no_grad()
    def sample_res(s, hist, fc, n=5, steps=18, smax=20.0, smin=0.01, rho=7.0, seed=1):
        ctx, fct, has_t, base, st = s._prep_eval(hist, fc); B = len(hist); g = torch.Generator().manual_seed(seed); sg = (smax ** (1 / rho) + np.arange(steps) / (steps - 1) * (smin ** (1 / rho) - smax ** (1 / rho))) ** rho; sg = np.append(sg, 0.0); out = []
        for k in range(n):
            x = torch.randn(B, 128, generator=g) * sg[0]
            for i in range(steps):
                s0, s1 = float(sg[i]), float(sg[i + 1]); d, _ = s._D(s.ema, ctx, x, fct, has_t, torch.full((B,), s0)); d0 = (x - d) / s0; xn = x + (s1 - s0) * d0
                if s1 > 0: d2, _ = s._D(s.ema, ctx, xn, fct, has_t, torch.full((B,), s1)); xn = x + (s1 - s0) * 0.5 * (d0 + (xn - d2) / s1)
                x = xn
            out.append(s.unprep((x + base).numpy(), st))
        return np.clip(np.nan_to_num(np.stack(out), nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)


K2 = int(os.environ.get("S2_K", "28")); TT = K2 * 128; NSER = int(os.environ.get("S2_NSER", "0")); S2_SYS = os.environ.get("S2_SYS", "A1,A2,A3").split(","); SIG0 = [float(x) for x in os.environ.get("S2_SIG0", "0.5").split(",")]
S2_ARMS = os.environ.get("S2_ARMS", "iaaft_ctx,ar,hold,panda,R,R_proj,W2,W2_proj,W2s,RC,RC_proj,RCmean,h4R_iaaft,h4R_W2").split(","); S2_TAG = os.environ.get("S2_TAG", "s2")
OUT2 = os.path.join(OUT, S2_TAG); os.makedirs(OUT2, exist_ok=True)
def iaaft_project(x, ctx, n_iter=20):
    out = np.empty(x.shape, np.float32); T = x.shape[1]; fr = np.linspace(0.0, 0.5, T // 2 + 1)
    for i in range(x.shape[0]):
        for d in range(x.shape[2]):
            c = ctx[i, :, d].astype(np.float64); g_ = x[i, :, d].astype(np.float64); fc, Pc = welch(c, nperseg=128, noverlap=64)
            amp = np.sqrt(np.interp(fr, fc, Pc) + 1e-12); amp[0] = 0.0; q = np.quantile(c, (np.arange(T) + 0.5) / T); y = g_.copy()
            for _ in range(n_iter):
                y = q[np.argsort(np.argsort(y))]; Y = np.fft.rfft(y - y.mean()); y = np.fft.irfft(amp * np.exp(1j * np.angle(Y)), n=T)
            out[i, :, d] = q[np.argsort(np.argsort(y))]
    return out
def sample_from(m, hist, init, sigma0, steps=18, smin=0.01, rho=7.0, seed=0):
    """surrogate-started sampling: x = init(chunk, context-normalised units) + sigma0 noise, then Heun from sigma0 down to smin with the W2 net (no forecast)."""
    B = len(hist); ctx, fct, _, st = m.prep(hist.astype(np.float32), np.zeros((B, 128), np.float32)); has_t = torch.zeros(B); g = torch.Generator().manual_seed(seed)
    sg = (sigma0 ** (1 / rho) + np.arange(steps) / (steps - 1) * (smin ** (1 / rho) - sigma0 ** (1 / rho))) ** rho; sg = np.append(sg, 0.0)
    x = torch.from_numpy((init - st["last"]).astype(np.float32)) + torch.randn(B, 128, generator=g) * sg[0]
    with torch.no_grad():
        for i in range(steps):
            s0, s1 = float(sg[i]), float(sg[i + 1]); d, _ = m._D(m.ema, ctx, x, fct, has_t, torch.full((B,), s0)); d0 = (x - d) / s0; xn = x + (s1 - s0) * d0
            if s1 > 0: d2, _ = m._D(m.ema, ctx, xn, fct, has_t, torch.full((B,), s1)); xn = x + (s1 - s0) * 0.5 * (d0 + (xn - d2) / s1)
            x = xn
    return np.clip(np.nan_to_num(m.unprep(x.numpy(), st), nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3)
def chain(step_fn, ctx):
    traj = ctx.copy().astype(np.float32)
    for k in range(K2):
        ch = np.clip(np.nan_to_num(step_fn(traj[:, -512:], k).astype(np.float32), nan=0.0, posinf=1e3, neginf=-1e3), -1e3, 1e3); traj = np.concatenate([traj, ch], 1)
    return traj[:, 512:]
_pl = {}
def panda_step(h, k):
    if "pp" not in _pl:
        import corrpanda as cp; sys.path.insert(0, "./panda"); from panda.patchtst.pipeline import PatchTSTPipeline
        pl = PatchTSTPipeline.from_pretrained(mode="predict", pretrain_path="GilpinLab/panda", device_map="cpu"); conv, ok, det, sec = cp.probe_panda(pl, 128, 512); assert ok
        _pl["pp"] = cp.PandaPredictor(pl, 128, 512, convention=conv)
    return _pl["pp"].predict_batch(h[:, :, None])[:, :, 0]
def load_models(tag):
    R_ = V4Reg(whiten=False, probs=dict(none=1.0), d=96, layers=3, seed=0).load(os.path.join(OUT, "ck_s1", f"REG_{tag}_s0.pt"))
    W_ = v4.V4(whiten=False, probs=dict(none=1.0), d=96, layers=3, seed=0).load(os.path.join(OUT, "ck_s1", f"W2_{tag}_s0.pt"))
    f = os.path.join(OUT, "ck_" + os.environ.get("S2_RC_TAG", "rc"), f"PFRES_{tag}_s0.pt"); C_ = V4P(whiten=False, probs=ZP, d=96, layers=3, seed=0).load(f) if os.path.exists(f) else None
    return R_, W_, C_
def series_of(nm):
    ser = np.concatenate([HELD[nm][lv][:, :, 0] for lv in sorted(HELD[nm])], 0); lv = np.concatenate([[lv] * len(HELD[nm][lv]) for lv in sorted(HELD[nm])])
    if NSER: sel = np.linspace(0, len(ser) - 1, NSER).astype(int); ser, lv = ser[sel], lv[sel]
    mu, sd = ser[:, :512].mean(1, keepdims=True), ser[:, :512].std(1, keepdims=True); sd = np.where(sd < 1e-6, 1.0, sd)
    n = ((ser[:, :512 + TT] - mu) / sd).astype(np.float32); return n[:, :512], n[:, 512:512 + TT], lv
def metrics_for(x, ctx, fut):
    rows = []
    for i in range(len(fut)):
        try:
            cd, rad = corr_dim(fut[i, -TAIL_:, None]); rows.append(std_metrics(_clean(x[i][:, None]), fut[i][:, None], ctx[i][:, None], None, None, None, (rad, cd)))
        except Exception as e: print("   metric fail:", repr(e)[:120], flush=True); rows.append(None)
    ok = [r for r in rows if r is not None]; keys = ok[0].keys() if ok else []
    return {k: np.array([r[k] if r is not None else np.nan for r in rows], float) for k in keys}
RES = {}
for ti, tag in enumerate(["A1", "A2", "A3"]):
    if tag not in S2_SYS: continue
    nm = SYS[ti]; ctx, fut, lv = series_of(nm); R_, W_, C_ = load_models(tag); t0 = time.time(); ROLL = {}
    sur = c7.iaaft_ctx_rollout(ctx[:, :, None], TT, seed=0)[:, :, 0]
    def get(arm):
        if arm in ROLL: return ROLL[arm]
        f = os.path.join(OUT2, f"roll_{arm}__{nm}.npy")
        if os.path.exists(f): ROLL[arm] = np.load(f); return ROLL[arm]
        if arm == "iaaft_ctx": x = sur
        elif arm == "ar": x = chain(lambda h, k: v4.fc_ar(h.astype(np.float64)), ctx)
        elif arm == "hold": x = chain(lambda h, k: np.repeat(h[:, -1:], 128, 1), ctx)
        elif arm == "panda": x = chain(panda_step, ctx)
        elif arm == "R": x = chain(lambda h, k: R_.predict(h), ctx)
        elif arm == "W2": x = chain(lambda h, k: W_.sample(h, None, n=1, seed=100 + k)[0], ctx)
        elif arm.startswith("W2s"): s0 = float(arm[3:]) if len(arm) > 3 else SIG0[0]; x = chain(lambda h, k: sample_from(W_, h, sur_chunk(k), s0, seed=100 + k), ctx)
        elif arm == "RC": x = chain(lambda h, k: C_.sample_res(h, R_.predict(h), n=1, seed=100 + k)[0], ctx)
        elif arm == "RCmean": x = chain(lambda h, k: C_.predict_mean(h, R_.predict(h)), ctx)
        elif arm.endswith("_proj"): x = iaaft_project(get(arm[:-5])[:, :, None], ctx[:, :, None])[:, :, 0]
        elif arm == "h4R_iaaft": x = np.concatenate([get("R")[:, :512], sur[:, 512:]], 1)
        elif arm == "h4R_W2": x = chain(lambda h, k: R_.predict(h) if k < 4 else W_.sample(h, None, n=1, seed=100 + k)[0], ctx)
        else: raise ValueError(arm)
        x = x[:, :TT].astype(np.float32); np.save(f, x); ROLL[arm] = x; return x
    def sur_chunk(k): return sur[:, k * 128:(k + 1) * 128]
    arms_here = []
    for a in S2_ARMS:
        if a == "W2s": arms_here += [f"W2s{s}" for s in SIG0]
        elif a.startswith("RC") and C_ is None: print(f"  [{tag}] RC checkpoint missing -> skip {a}", flush=True)
        else: arms_here.append(a)
    for a in arms_here:
        f = os.path.join(OUT2, f"met_{a}__{nm}.pkl")
        if os.path.exists(f): RES[(a, nm)] = pickle.load(open(f, "rb")); continue
        try: x = get(a); per = metrics_for(x, ctx, fut); per["lv"] = lv; pickle.dump(per, open(f, "wb")); RES[(a, nm)] = per
        except Exception as e: print(f"  FAILED {a} on {nm}: {repr(e)[:200]}", flush=True); continue
        print(f"  [{tag} {nm}] {a:10s} D_stsp {np.nanmedian(per['D_stsp']):6.2f} D_H {np.nanmedian(per['D_H']):.3f} kl_rg {np.nanmedian(per['kl_rg']):6.2f} cd_err {np.nanmedian(per['cd_err']):.2f} vpt {np.nanmedian(per['vpt']):5.0f} nrmse128 {np.nanmedian(per['nrmse128']):.2f} ({time.time() - t0:.0f}s)", flush=True)
# ---------------- MAE at h16/h32/h128 on the EV windows (single-step, no chaining), Panda reference from panda_ref_EV.npz ----------------
PREF = np.load(os.path.join(OUT, "panda_ref_EV.npz")); mrows = []
for ti, tag in enumerate(["A1", "A2", "A3"]):
    if tag not in S2_SYS: continue
    nm = SYS[ti]; h, t, lv_e = EV[nm]; R_, W_, C_ = load_models(tag); pf = PREF[nm + "|panda"]; rf = R_.predict(h); arf = v4.fc_ar(h.astype(np.float64)); hold = v4.fc_hold(h)
    srcs = {"panda": pf, "R": rf, "ar": arf, "hold": hold, "W2mean": W_.sample(h, None, n=5, seed=1).mean(0)}
    if C_ is not None: srcs["RCmean"] = C_.predict_mean(h, rf); srcs["RCsamp5"] = C_.sample_res(h, rf, n=5).mean(0)
    for sname, P in srcs.items():
        for hz in (16, 32, 128): mrows.append(dict(system=nm, src=sname, h=hz, mae=float(np.median(np.abs(P[:, :hz] - t[:, :hz]).mean(1))), n=len(t)))
M = pd.DataFrame(mrows); M.to_csv(os.path.join(OUT2, "mae_ev.csv"), index=False)
print("\n===== MAE on EV windows (median over 24 windows; ratio to Panda in brackets) =====")
for nm in M.system.unique():
    for hz in (32, 128):
        q = M[(M.system == nm) & (M.h == hz)].set_index("src").mae; print(f"  {nm:12s} h{hz}: " + "  ".join(f"{k} {v:.3f} ({v / q['panda']:.2f}x)" for k, v in q.items()), flush=True)
# ---------------- read-out against the pre-stated rules ----------------
rowsT = []
for (a, nm), per in RES.items(): rowsT.append(dict(arm=a, system=nm, **{k: float(np.nanmedian(per[k])) for k in ("D_stsp", "D_H", "kl_rg", "psd_hel2", "cd_err", "vpt", "nrmse128", "mae128", "copy") if k in per}))
T = pd.DataFrame(rowsT); T.to_csv(os.path.join(OUT2, "s2_summary.csv"), index=False); print("\n===== medians per arm per system =====\n", T.round(3).to_string(), flush=True)
def sysmed(a, k): return {nm: float(T[(T.arm == a) & (T.system == nm)][k].iloc[0]) for nm in T.system.unique() if len(T[(T.arm == a) & (T.system == nm)])}
if "iaaft_ctx" in T.arm.values:
    nsys = T.system.nunique(); print("\n----- L1: arm beats iaaft_ctx on D_stsp AND D_H AND kl_rg (system medians) -----")
    for a in T.arm.unique():
        if a in ("iaaft_ctx", "ar", "hold", "panda"): continue
        wins = [nm for nm in T.system.unique() if all(sysmed(a, k).get(nm, np.inf) < sysmed("iaaft_ctx", k)[nm] for k in ("D_stsp", "D_H", "kl_rg"))]; print(f"  {a:10s} beats the bar on {len(wins)} of {nsys}: {wins}")
    if "R_proj" in T.arm.values:
        print("----- L3: denoiser arms vs R_proj (D_stsp lower by >= 0.5 nat on how many systems) -----")
        for a in [x for x in T.arm.unique() if x.startswith(("W2", "RC")) and not x.endswith("_proj")]:
            d = [sysmed("R_proj", "D_stsp")[nm] - sysmed(a, "D_stsp")[nm] for nm in T.system.unique() if nm in sysmed(a, "D_stsp")]; print(f"  {a:10s} lower by >= 0.5 on {sum(x >= 0.5 for x in d)} of {len(d)}  (diffs {np.round(d, 2).tolist()})")
print("s2 done", flush=True)
