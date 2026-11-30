# SINGLE-SYSTEM CONTROL -- is the null a POOLING / diversity problem?  (cells 1-3 must have run.)
# Question: if the same context-only net (d=96, 3 layers) is trained on ONE chaotic system, does it use its context on HELD-OUT trajectories of that system (beat the IAAFT surrogate of the context, and beat shuffled context)?
# Arms: A1,A2,A3 = trained on one system each (3 systems drawn at random from the pretraining set, D<=3, fixed seed); P3 = pooled on those same 3 systems.  Held-out = last 20% of the trajectories of each system (never in the training bank); eval windows = random offsets, normalised by the first 512 samples, k=1.
# Each model is evaluated on its own system (in-system, held-out trajectories) and on the other two (cross-system).
# Pre-stated readings (before any result):
#   S1  context use is LEARNABLE at this size/budget if, in-system, ratio CRPS(true)/CRPS(surrogate) at h=32 <= 0.90 AND CRPS(true)/CRPS(shuffled) <= 0.90 for >= 2 of the 3 single-system models.  Together with the pooled null (ratio ~0.88 at h32 only via scale, true/shuf ~0.92) this would point to pooling/diversity (or objective for the pooled case) as the limit.
#   S2  NOT learnable here if in-system ratios stay >= 0.95 for all three: then the limit is the objective/architecture/budget, not pooling; or this metric cannot see dynamics at h=32 (oracle-headroom check needed).
#   S3  pooling cost: P3 in-system ratio is >= 0.05 higher than the matching single-system model on >= 2 of 3 systems -> pooling hurts already at 3 systems.
#   S4  cross-system ratio (model on another system) >= 0.95 -> whatever is learned is system-specific, not transferable.
# Expectations (stated now): S1 medium-low (the toy control learned on a narrow set, but those were much simpler); S3 medium-low; S4 medium.  Caveats: one seed per arm, 4000 steps, EMA weights, true/surrogate < 1 can arise from scale/anchoring, so the true/shuffled ratio is the primary check.
import csv
NS_C = int(os.environ.get("CURVE_NS", "5")); NSER = int(os.environ.get("CURVE_NSER", "24")); STEPS = int(os.environ.get("SINGLE_STEPS", "4000")); NSYS = int(os.environ.get("SINGLE_NSYS", "3"))
SN = tuple(int(x) for x in os.environ.get("SINGLE_SNAPS", "1000,2000,4000").split(","))
torch.set_num_threads(2)
rng_s = np.random.default_rng(77)
cand = [s for s in sorted(PSYS) if PSYS[s]["D"] <= 3 and PSYS[s]["X"].shape[0] >= int(os.environ.get("SINGLE_MINN", "10")) and PSYS[s]["X"].shape[1] >= 1300]
print("candidates:", len(cand), [(s, PSYS[s]["X"].shape) for s in sorted(PSYS)][:6], flush=True)
SYS = [cand[i] for i in np.sort(rng_s.choice(len(cand), NSYS, replace=False))]
print("systems:", SYS, "| trajectories x T x D:", [PSYS[s]["X"].shape for s in SYS], flush=True)
def split(nm):
    X = PSYS[nm]["X"].astype(np.float64); n = len(X); k = max(1, int(round(0.8 * n))); return X[:k], X[k:]
def chan(X): return np.concatenate([X[:, :, c:c + 1] for c in range(X.shape[2])], 0)
TRAIN = {}; HELD = {}
for nm in SYS: a, b = split(nm); TRAIN[nm] = chan(a).astype(np.float32); HELD[nm] = chan(b)
print("train/held series:", {nm: (len(TRAIN[nm]), len(HELD[nm])) for nm in SYS}, flush=True)
rng_e = np.random.default_rng(2025); EV = {}
for nm in SYS:
    X = HELD[nm]; H_, T_ = [], []
    for j in rng_e.choice(len(X), NSER, replace=True):
        s0 = int(rng_e.integers(0, X.shape[1] - 640)); w = X[j, s0:s0 + 640, 0]; mu, sd = w[:512].mean(), w[:512].std(); sd = sd if sd > 1e-6 else 1.0; H_.append((w[:512] - mu) / sd); T_.append((w[512:] - mu) / sd)
    EV[nm] = (np.array(H_, np.float32), np.array(T_, np.float32))
HZC = (16, 32, 128); SURR = {}
for nm, (h, t) in EV.items():
    sam = np.stack([c7.iaaft_ctx_rollout(h[:, :, None], 128, seed=1000 * s)[:, :, 0] for s in range(NS_C)]); SURR[nm] = {hz: v4.crps_fair(sam[:, :, :hz], t[:, :hz]) for hz in HZC}
def evalm(m):
    out = {}
    for nm, (h, t) in EV.items():
        S_ = m.sample(h, None, n=NS_C, seed=1); Ss = m.sample(np.roll(h, 1, 0), None, n=NS_C, seed=1)
        for hz in HZC:
            a = float(np.median(v4.crps_fair(S_[:, :, :hz], t[:, :hz]))); b = float(np.median(v4.crps_fair(Ss[:, :, :hz], t[:, :hz]))); c = float(np.median(SURR[nm][hz])); out[(nm, hz)] = (a, b, c)
    return out
ARMS = [(f"A{i + 1}", [nm]) for i, nm in enumerate(SYS)] + [("P3", list(SYS))]
rows_all = []; csv_path = os.path.join(OUT, "single.csv"); t_start = time.time()
for tag, tr in ARMS:
    bank = cl.Windows(np.concatenate([TRAIN[s] for s in tr], 0), c9.L, v4.C_LEN, 128, 6)
    m = v4.V4(whiten=False, probs=dict(none=1.0), d=96, layers=3, seed=0); print(f"[arm {tag}] train on {tr} | params {m.n_params()} steps {STEPS}", flush=True)
    def cb(it, loss, tag=tag, tr=tr, m=m):
        t0 = time.time(); r = evalm(m)
        for (nm, hz), (a, b, c) in r.items(): rows_all.append(dict(arm=tag, trained_on="+".join(tr), step=it, train_loss=loss, eval_sys=nm, in_system=nm in tr, h=hz, crps_true=a, crps_shuf=b, crps_surr=c, ratio_true_surr=a / c, ratio_true_shuf=a / b))
        pd.DataFrame(rows_all).to_csv(csv_path, index=False)
        ins = [r[(nm, 32)] for nm in tr]; outs = [r[(nm, 32)] for nm in SYS if nm not in tr]
        f = lambda L: (np.median([x[0] / x[2] for x in L]), np.median([x[0] / x[1] for x in L])) if L else (float("nan"),) * 2
        print(f"[snapshot {tag} step {it}] loss {loss:.4f} | h32 in-system true/surr {f(ins)[0]:.3f} true/shuf {f(ins)[1]:.3f} | cross-system true/surr {f(outs)[0]:.3f} true/shuf {f(outs)[1]:.3f}  (eval {time.time() - t0:.0f}s, elapsed {time.time() - t_start:.0f}s)", flush=True)
    m.fit(bank, steps=STEPS, bs=128, seed=0, log_every=1000, callback=cb, cb_steps=set(SN))
print("single done", flush=True)
