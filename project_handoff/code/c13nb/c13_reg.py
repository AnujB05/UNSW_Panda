# OBJECTIVE SWAP -- is the DENOISING objective the limit?  (cells 1-3 must have run.)  Same data, same level-matched duplicate-free split as single2 (3 systems: Bouali, Rabinovich, SprottH; held-out = level1 traj5, level3 trajs 9-11, level9 traj5), same net (d=96, 3 layers, 0.25M), same 4000 steps, but the net is trained by DIRECT next-chunk regression (L1 loss, target tokens fed zeros, no noise, no sampler) and read out as a point forecast.
# Metric = MAE of the point forecast (median over held-out series).  NOT comparable with CRPS-vs-surrogate numbers.  Baselines on the same series: shuffled context of another series (the net with context rolled), ridge-AR(16) on the context, hold-last (persistence), zero (the context mean, units are context-normalised) and the analog oracle (mean of 8 nearest-neighbour futures from the same system's training trajectories).
# Pre-stated readings (before any result):
#   O1  the denoising objective is the limit if, in-system at step 4000, h32 MAE(true)/MAE(shuffled) <= 0.85 AND MAE(true)/MAE(AR16) <= 0.95 on >= 2 of 3 systems (context is used AND it beats a trivial linear predictor).
#   O2  the objective is NOT the limit if MAE(true)/MAE(AR16) >= 1.0 and MAE(true)/MAE(shuffled) >= 0.95 on all three systems.
#   O3  anything in between = inconclusive/partial (report per level).
#   O4  gap to the oracle: report MAE(true)/MAE(oracle) at h32/h128 (expected >1; the size of the gap, not a pass/fail).
# Expectations stated now: O1 medium-low (regression usually learns persistence/AR-like structure quickly, but at 0.25M and 4000 steps beating AR16 on held-out trajectories is not guaranteed); O2 medium-low.  Caveats: one seed, ~24 held-out series per system, per-level subsets tiny, MAE of a point forecast favours conditional means over samples, L1 -> conditional median.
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
def analog(nm, K=8, QL=16, stride=3, offset=False):
    lib_v, lib_f = [], []
    for s in TRAIN[nm]:
        z = (s[:, 0] - s[:, 0].mean()) / max(float(s[:, 0].std()), 1e-6)
        for t0 in range(QL, len(z) - 128, stride): lib_v.append(z[t0 - QL:t0]); lib_f.append(z[t0:t0 + 128])
    lv_, lf_ = np.array(lib_v, np.float32), np.array(lib_f, np.float32); h = EV[nm][0]; q = h[:, -QL:]
    d = (q ** 2).sum(1)[:, None] + (lv_ ** 2).sum(1)[None] - 2 * q @ lv_.T; idx = np.argsort(d, 1)[:, :K]; fut = lf_[idx]   # [B,K,128]
    if offset: fut = fut - lv_[idx][:, :, -1:] + q[:, None, -1:]
    return fut.transpose(1, 0, 2)

ARMS_RUN = os.environ.get("REG_ARMS", "A1,A2,A3,P3").split(",")
HZC = (16, 32, 128)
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
def mae(p, t, hz): return np.abs(p[:, :hz] - t[:, :hz]).mean(1)
def summ(a_arr, lv): return {"all": a_arr, **{int(l): a_arr[lv == l] for l in np.unique(lv)}}
BASE = {}
for nm, (h, t, lv) in EV.items():
    ar = v4.fc_ar(h.astype(np.float64)); hold = v4.fc_hold(h); orc = analog(nm).mean(0)
    BASE[nm] = {hz: dict(ar=mae(ar, t, hz), hold=mae(hold, t, hz), zero=np.abs(t[:, :hz]).mean(1), oracle=mae(orc, t, hz)) for hz in HZC}
def evalr(m):
    res = {}
    for nm, (h, t, lv) in EV.items():
        P_ = m.predict(h); Ps = m.predict(np.roll(h, 1, 0))
        for hz in HZC:
            cols = dict(true=mae(P_, t, hz), shuf=mae(Ps, t, hz), **BASE[nm][hz])
            keys = ["all"] + [int(l) for l in np.unique(lv)]
            for k in keys: res[(nm, hz, k)] = {c: float(np.median(v[np.ones(len(lv), bool) if k == "all" else lv == k])) for c, v in cols.items()}
    return res
csv_path = os.path.join(OUT, f"reg_s{SEED}_{'-'.join(ARMS_RUN)}.csv"); t_start = time.time()
rows_all = pd.read_csv(csv_path).to_dict("records") if os.path.exists(csv_path) else []
def arm_done(tag): return any(r["arm"] == tag and r["step"] >= max(SN) for r in rows_all)
print("resume: arms already complete in csv:", [t for t in ["A1", "A2", "A3", "P3"] if arm_done(t)], flush=True)
def record(tag, tr, it, loss, r):
    for (nm, hz, k), c in r.items(): rows_all.append(dict(arm=tag, trained_on="+".join(tr), seed=SEED, step=it, train_l1=loss, eval_sys=nm, in_system=nm in tr, level=k, h=hz, **{"mae_" + a: v for a, v in c.items()}, r_shuf=c["true"] / c["shuf"], r_ar=c["true"] / c["ar"], r_hold=c["true"] / c["hold"], r_zero=c["true"] / c["zero"], r_oracle=c["true"] / c["oracle"]))
    pd.DataFrame(rows_all).to_csv(csv_path, index=False)
for tag, tr in [(f"A{i + 1}", [nm]) for i, nm in enumerate(SYS)] + [("P3", list(SYS))]:
    if tag not in ARMS_RUN or arm_done(tag): continue
    rows_all = [r for r in rows_all if r["arm"] != tag]
    bank = cl.Windows(np.concatenate([TRAIN[s_] for s_ in tr], 0), c9.L, v4.C_LEN, 128, 6)
    m = V4Reg(whiten=False, probs=dict(none=1.0), d=96, layers=3, seed=SEED); print(f"[reg arm {tag} seed {SEED}] train on {tr} | params {m.n_params()} steps {STEPS}", flush=True)
    def cb(it, loss, tag=tag, tr=tr, m=m):
        t0 = time.time(); r = evalr(m); record(tag, tr, it, loss, r)
        print(f"[reg snapshot {tag} s{SEED} step {it}] L1 {loss:.4f} | h32 all-level in-system: " + " | ".join(f"{nm}: true/shuf {r[(nm, 32, 'all')]['true'] / r[(nm, 32, 'all')]['shuf']:.3f} true/AR {r[(nm, 32, 'all')]['true'] / r[(nm, 32, 'all')]['ar']:.3f} true/hold {r[(nm, 32, 'all')]['true'] / r[(nm, 32, 'all')]['hold']:.3f} true/orc {r[(nm, 32, 'all')]['true'] / r[(nm, 32, 'all')]['oracle']:.3f}" for nm in tr) + f"  (eval {time.time() - t0:.0f}s, elapsed {time.time() - t_start:.0f}s)", flush=True)
    m.fit(bank, steps=STEPS, bs=128, seed=SEED, log_every=1000, callback=cb, cb_steps=set(SN))
print("reg done", flush=True)
