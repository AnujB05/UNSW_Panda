# CURVE ANALYSIS -- is the null result of confirm13 a size / training-length handicap?  (cells 1-3 must have run: needs R1, PSYS, names, v4, cl, c7, c9)
# Question: does the context-only model (L1 type: no forecast) learn to use its context as it is trained longer (steps axis) and made larger (size axis)?  Metric = median-over-systems CRPS (k=1, true history, NS samples) at h = 16/32/128 for
#   TRUE context, SHUFFLED context (context of another series, intervention) and the IAAFT SURROGATE of the context (no-information null), on (a) the 12 DEV systems (never trained on) and (b) 12 SEEN systems (pretraining systems; trajectories were in the training bank, at other time offsets).
# Pre-stated readings (before any curve exists):
#   C1  under-training/size handicap is SUPPORTED if on DEV windows the ratio CRPS(true)/CRPS(surrogate) at h=32 falls by >= 0.10 between the first and last snapshot of the same size AND is <= 0.90 at the end, or the larger net is >= 0.10 lower than the small one at equal steps.
#   C2  TRANSFER failure (not under-training) if the SEEN ratio improves as in C1 but the DEV ratio stays within 0.05 of 1.0.
#   C3  neither axis helps (both ratios within 0.05 of 1.0 for all snapshots and both sizes) -> capacity/steps in this range are not the limit: look at the data (46 systems, 3276 series), the objective or the architecture.
# Expectations (stated now): C1 not supported within this range (medium-low); seen ratio improves more than dev (medium).  Caveats built in: the cosine LR schedule runs to the total step count of each run, so intermediate snapshots are at a higher learning rate than the final one (they look worse than a model trained to that length); EMA weights (0.999) are used; one seed.
import csv
SIZE = os.environ.get("CURVE_SIZE", "S"); NS_C = int(os.environ.get("CURVE_NS", "6")); NSER = int(os.environ.get("CURVE_NSER", "40"))
CFG = {"S": dict(d=96, layers=3, steps=12000, snaps=(500, 1000, 2000, 3000, 4500, 6000, 9000, 12000), threads=2),
       "L": dict(d=192, layers=4, steps=6000, snaps=(500, 1000, 2000, 3000, 4500, 6000), threads=2)}[SIZE]
if "CURVE_STEPS" in os.environ: CFG["steps"] = int(os.environ["CURVE_STEPS"]); CFG["snaps"] = tuple(int(x) for x in os.environ["CURVE_SNAPS"].split(","))
torch.set_num_threads(CFG["threads"])
def ci_(a): return np.concatenate([a[:, :, c] for c in range(a.shape[2])], 0)
# ---- fixed evaluation sets
rng_e = np.random.default_rng(2024); EVS = {"dev": {}, "seen": {}}
for nm in names:
    S_ = R1[nm]; hist = ci_(S_["ctx"]).astype(np.float32); tgt = ci_(S_["fut"][:, :128]).astype(np.float32); sel = np.sort(rng_e.choice(len(hist), min(NSER, len(hist)), replace=False)); EVS["dev"][nm] = (hist[sel], tgt[sel])
seen_names = [s for s in sorted(PSYS) if PSYS[s]["D"] <= 3]; seen_names = [seen_names[i] for i in np.sort(rng_e.choice(len(seen_names), 12, replace=False))]
for nm in seen_names:
    X = np.concatenate([PSYS[nm]["X"][:, :, c:c + 1] for c in range(PSYS[nm]["D"])], 0).astype(np.float64); H_, T_ = [], []
    for j in rng_e.choice(len(X), min(NSER, len(X) * 4), replace=True):
        s0 = int(rng_e.integers(0, X.shape[1] - 640)); w = X[j, s0:s0 + 640, 0]; mu, sd = w[:512].mean(), w[:512].std(); sd = sd if sd > 1e-6 else 1.0; H_.append((w[:512] - mu) / sd); T_.append((w[512:] - mu) / sd)
    EVS["seen"][nm] = (np.array(H_, np.float32), np.array(T_, np.float32))
HZC = (16, 32, 128)
def eval_curve(m):
    rows = {}
    for k, d in EVS.items():
        for hz in HZC:
            tr, sh, su = [], [], []
            for nm, (h, t) in d.items():
                S_ = m.sample(h, None, n=NS_C, seed=1); Ss = m.sample(np.roll(h, 1, 0), None, n=NS_C, seed=1)
                tr.append(np.median(v4.crps_fair(S_[:, :, :hz], t[:, :hz]))); sh.append(np.median(v4.crps_fair(Ss[:, :, :hz], t[:, :hz])))
                su.append(np.median(SURR_h[k][hz][nm]))
            rows[(k, hz)] = (float(np.median(tr)), float(np.median(sh)), float(np.median(su)))
    return rows
# surrogate CRPS per horizon (recomputed per horizon from the stored samples is not possible: recompute once here)
SURR_h = {k: {hz: {} for hz in HZC} for k in EVS}
for k, d in EVS.items():
    for nm, (h, t) in d.items():
        sam = np.stack([c7.iaaft_ctx_rollout(h[:, :, None], 128, seed=1000 * s)[:, :, 0] for s in range(NS_C)])
        for hz in HZC: SURR_h[k][hz][nm] = v4.crps_fair(sam[:, :, :hz], t[:, :hz])
bank = cl.Windows(np.concatenate([np.concatenate([PSYS[s]["X"][:, :, c:c + 1] for c in range(PSYS[s]["D"])], 0) for s in sorted(PSYS) if PSYS[s]["D"] <= 3], 0).astype(np.float32), c9.L, v4.C_LEN, 128, 6)
m = v4.V4(whiten=False, probs=dict(none=1.0), d=CFG["d"], layers=CFG["layers"], seed=0); print(f"curve {SIZE}: d={CFG['d']} layers={CFG['layers']} params={m.n_params()} steps={CFG['steps']} snaps={CFG['snaps']} threads={CFG['threads']}", flush=True)
csv_path = os.path.join(OUT, f"curve_{SIZE}.csv"); rows_all = []; t_start = time.time()
def cb(it, loss):
    t0 = time.time(); r = eval_curve(m)
    for (k, hz), (a, b, c) in r.items(): rows_all.append(dict(size=SIZE, params=m.n_params(), step=it, train_loss=loss, set=k, h=hz, crps_true=a, crps_shuf=b, crps_surr=c, ratio_true_surr=a / c, ratio_true_shuf=a / b))
    pd.DataFrame(rows_all).to_csv(csv_path, index=False)
    print(f"[snapshot {SIZE} step {it}] loss {loss:.4f} | " + " | ".join(f"{k} h{hz}: true/surr {r[(k, hz)][0] / r[(k, hz)][2]:.3f} true/shuf {r[(k, hz)][0] / r[(k, hz)][1]:.3f}" for k in EVS for hz in (32, 128)) + f"  (eval {time.time() - t0:.0f}s, elapsed {time.time() - t_start:.0f}s)", flush=True)
m.fit(bank, steps=CFG["steps"], bs=128, seed=0, log_every=1000, callback=cb, cb_steps=set(CFG["snaps"]))
print("curve done", flush=True)
