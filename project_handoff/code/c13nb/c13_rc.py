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
import sys, os, pandas as pd
MODE = os.environ.get("PF_MODE", "PFRES"); ARMS_RUN = os.environ.get("PF_ARMS", "A2,A3").split(","); PF_N = int(os.environ.get("PF_N", "6000")); P_PANDA = float(os.environ.get("PF_P", "1.0")); STUB = os.environ.get("PANDA_STUB", "0") == "1"
ZP = dict(none=0.2, hold=0.1, ar=0.3, corrupt=0.2, shifted=0.2)   # non-Panda sources; Panda rows overwrite P_PANDA of the batch
RC_TAG = os.environ.get("RC_TAG", "rc")
RCK = os.path.join(OUT, "ck_s1"); _R = {}
def r_model(nm):
    if nm not in _R:
        tag_ = "A%d" % (SYS.index(nm) + 1); m_ = V4Reg(whiten=False, probs=dict(none=1.0), d=96, layers=3, seed=0); m_.load(os.path.join(RCK, f"REG_{tag_}_s0.pt")); _R[nm] = m_
    return _R[nm]
def panda_fc_for(nm, H): return np.concatenate([r_model(nm).predict(H[i:i + 500].astype(np.float32)) for i in range(0, len(H), 500)]).astype(np.float32)
PANDA = {nm: panda_fc_for(nm, EV[nm][0]) for nm in SYS}   # "panda" condition here = the REGRESSION net's own forecast (source forecaster of this arm)
class PFBank:
    """Pre-drawn training windows with Panda forecasts attached (cached on disk per system)."""
    def __init__(s, nm, base_bank, n, seed=123):
        f = os.path.join(OUT, f"{RC_TAG}cache_{nm}_{n}.npz")
        if os.path.exists(f): z = np.load(f); s.h, s.c, s.p = z["h"], z["c"], z["p"]; print(f"[pfcache {nm}] loaded {len(s.h)} windows", flush=True); return
        rng = np.random.default_rng(seed); b = base_bank.sample(n, rng); s.h, s.c = b["hist"][..., 0].astype(np.float32), b["chunk"][..., 0].astype(np.float32); t0 = time.time(); s.p = panda_fc_for(nm, s.h); print(f"[pfcache {nm}] {n} Panda forecasts in {time.time() - t0:.0f}s", flush=True)
        np.savez_compressed(f, h=s.h, c=s.c, p=s.p)
    def sample(s, bs, rng):
        i = rng.integers(0, len(s.h), bs); return dict(hist=s.h[i][..., None], chunk=s.c[i][..., None], pfc=s.p[i])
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
def mae(p, t, hz): return np.abs(p[:, :hz] - t[:, :hz]).mean(1)
def evalpf(m, nm):
    h, t, lv = EV[nm]; arf = v4.fc_ar(h.astype(np.float64)); pf = PANDA[nm]; hold = v4.fc_hold(h); rows = []
    conds = {"none": None, "ar": arf, "ar_shuf": np.roll(arf, 1, 0), "panda": pf, "panda_shuf": np.roll(pf, 1, 0)}; refs = {hz: dict(panda=mae(pf, t, hz), ar=mae(arf, t, hz), hold=mae(hold, t, hz)) for hz in HZC}
    for cn, fc in conds.items():
        outs = {"mean": m.predict_mean(h, fc)}
        if MODE == "PFRES": outs["samp"] = m.sample_res(h, fc).mean(0)
        for ro, P in outs.items():
            for hz in HZC:
                mt = mae(P, t, hz)
                for k in ["all"] + [int(l) for l in np.unique(lv)]:
                    mk = np.ones(len(lv), bool) if k == "all" else lv == k; r = {c: float(np.median(v[mk])) for c, v in dict(true=mt, **refs[hz]).items()}
                    rows.append(dict(cond=cn, readout=ro, system=nm, h=hz, level=k, mae=r["true"], mae_panda=r["panda"], mae_ar=r["ar"], mae_hold=r["hold"], r_panda=r["true"] / r["panda"], r_ar=r["true"] / r["ar"], r_hold=r["true"] / r["hold"]))
    return rows
OUTCSV = os.path.join(OUT, f"{RC_TAG}_{MODE}_s{SEED}_{'-'.join(ARMS_RUN)}.csv"); t_start = time.time()
rows_all = pd.read_csv(OUTCSV).to_dict("records") if os.path.exists(OUTCSV) else []
def arm_done(tag): return any(r["arm"] == tag and r["step"] >= max(SN) for r in rows_all)
print("pf", MODE, "| resume: arms complete:", [t for t in ["A1", "A2", "A3"] if arm_done(t)], flush=True)
CK = os.path.join(OUT, f"ck_{RC_TAG}"); os.makedirs(CK, exist_ok=True)
for tag, tr in [(f"A{i + 1}", [nm]) for i, nm in enumerate(SYS)]:
    if tag not in ARMS_RUN or arm_done(tag): continue
    rows_all = [r for r in rows_all if r["arm"] != tag]
    base_bank = cl.Windows(np.concatenate([TRAIN[s_] for s_ in tr], 0), c9.L, v4.C_LEN, 128, 6); bank = PFBank(tr[0], base_bank, PF_N)
    if os.environ.get('PF_CACHE_ONLY') == '1': continue
    m = V4P(whiten=False, probs=ZP, d=96, layers=3, seed=SEED); print(f"[{MODE} arm {tag} seed {SEED}] train on {tr} | params {m.n_params()} steps {STEPS} | Panda-forecast share {P_PANDA}", flush=True)
    def cb(it, loss, tag=tag, tr=tr, m=m):
        t0 = time.time(); rr = evalpf(m, tr[0]); rows_all.extend([dict(mode=MODE, arm=tag, seed=SEED, step=it, train_loss=loss, **r) for r in rr]); pd.DataFrame(rows_all).to_csv(OUTCSV, index=False)
        q = {(r["cond"], r["readout"]): r for r in rr if r["h"] == 32 and r["level"] == "all"}
        print(f"[{MODE} snapshot {tag} s{SEED} step {it}] loss {loss:.4f} | h32 MAE / Panda MAE: " + " | ".join(f"{c}/{ro} {q[(c, ro)]['r_panda']:.3f}" for (c, ro) in q) + f"  (eval {time.time() - t0:.0f}s, elapsed {time.time() - t_start:.0f}s)", flush=True)
        if it >= max(SN): m.save(os.path.join(CK, f"{MODE}_{tag}_s{SEED}.pt"))
    m.fit(bank, steps=STEPS, bs=128, seed=SEED, log_every=1000, callback=cb, cb_steps=set(SN))
print("pf done", flush=True)
