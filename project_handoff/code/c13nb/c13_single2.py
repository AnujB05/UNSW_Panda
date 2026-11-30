# SINGLE-SYSTEM CONTROL v2 (level-matched split) + ORACLE-HEADROOM (analog forecast).  Fixes the v1 confound: v1 held out the last 5 trajectories = all sampling-level 9, whereas training was mostly levels 1/3 (dt shift for Rabinovich, SprottH).
# Held-out here = 5 trajectories spread over the levels (level1: 1 of 6, level3: 3 of 12, level9: 1 of 6); results are also reported per level.  Train = the other 19.  Same 3 systems as v1 (same rng).
# Pre-stated readings (before any v2 result):
#   R1  context use is learnable in-system on a system if, at step 4000, h32 ratios true/surr <= 0.90 AND true/shuf <= 0.90 (all-level median).  'Learnable at this size/budget' is supported if >= 2 of 3 systems satisfy it.
#   R2  the v1 A2/A3 failure was the dt shift if A2/A3 in-system ratios are >= 0.10 lower than in v1 (A2 1.077/0.939, A3 0.910/0.964); it was the system if they stay within 0.05 of the v1 values.
#   R3  headroom: ORACLE (analog forecast from the SAME system's training trajectories, K=8 neighbours, no net) ratio true/surr <= 0.90 at h32 means a gain over the surrogate is attainable on that system; >= 0.97 means little headroom there with this oracle (a weak oracle, so low weight).
#   R4  pooling cost (P3 vs matching single arm, in-system, all-level median): >= 0.05 higher on >= 2 of 3 systems -> pooling hurts at 3 systems.
# Expectations stated now: R1 medium-low supported; R2 medium that part of the A2/A3 gap was dt shift; R3 uncertain.  Caveats: one seed per arm unless SINGLE_SEED differs, ~15 held-out series per system, EMA weights, analog oracle is a crude proxy (normalisation mismatch between library and query).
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
csv_path = os.path.join(OUT, f"single2_s{SEED}_{'-'.join(ARMS_RUN)}.csv"); t_start = time.time()
rows_all = pd.read_csv(csv_path).to_dict("records") if os.path.exists(csv_path) else []
def arm_done(tag): return any(r["arm"] == tag and r["step"] >= max(SN) for r in rows_all)
print("resume: arms already complete in csv:", [t for t in ["ORACLE", "A1", "A2", "A3", "P3"] if arm_done(t)], flush=True)
def record(tag, tr, it, loss, r):
    for (nm, hz), per in r.items():
        for lvl, (a, b, c) in per.items(): rows_all.append(dict(arm=tag, trained_on="+".join(tr), seed=SEED, step=it, train_loss=loss, eval_sys=nm, in_system=nm in tr, level=lvl, h=hz, crps_true=a, crps_shuf=b, crps_surr=c, ratio_true_surr=a / c, ratio_true_shuf=a / b if b == b else float("nan")))
    pd.DataFrame(rows_all).to_csv(csv_path, index=False)
if "ORACLE" in ARMS_RUN and not any(r["arm"] == "ORACLE_off" for r in rows_all):
    for off in (False, True):
        r = {}
        for nm in SYS:
            h, t, lv = EV[nm]; sam = analog(nm, offset=off)
            for hz in HZC: r[(nm, hz)] = summarise(v4.crps_fair(sam[:, :, :hz], t[:, :hz]), None, SURR[nm][hz], lv)
        record("ORACLE_off" if off else "ORACLE", [], 0, float("nan"), r)
        print(f"[oracle{'+offset' if off else ''}] h32 all-level true/surr " + " | ".join(f"{nm} {r[(nm, 32)]['all'][0] / r[(nm, 32)]['all'][2]:.3f}" for nm in SYS) + " ; h128 " + " | ".join(f"{nm} {r[(nm, 128)]['all'][0] / r[(nm, 128)]['all'][2]:.3f}" for nm in SYS), flush=True)
for tag, tr in [(f"A{i + 1}", [nm]) for i, nm in enumerate(SYS)] + [("P3", list(SYS))]:
    if tag not in ARMS_RUN or arm_done(tag): continue
    rows_all = [r for r in rows_all if r["arm"] != tag]   # drop a partial earlier attempt of this arm
    bank = cl.Windows(np.concatenate([TRAIN[s] for s in tr], 0), c9.L, v4.C_LEN, 128, 6)
    m = v4.V4(whiten=False, probs=dict(none=1.0), d=96, layers=3, seed=SEED); print(f"[arm {tag} seed {SEED}] train on {tr} | params {m.n_params()} steps {STEPS}", flush=True)
    def cb(it, loss, tag=tag, tr=tr, m=m):
        t0 = time.time(); r = evalm(m); record(tag, tr, it, loss, r)
        ins = [r[(nm, 32)]["all"] for nm in tr]; outs = [r[(nm, 32)]["all"] for nm in SYS if nm not in tr]
        f = lambda L: (np.median([x[0] / x[2] for x in L]), np.median([x[0] / x[1] for x in L])) if L else (float("nan"),) * 2
        print(f"[snapshot {tag} s{SEED} step {it}] loss {loss:.4f} | h32 in-system true/surr {f(ins)[0]:.3f} true/shuf {f(ins)[1]:.3f} | cross-system true/surr {f(outs)[0]:.3f} true/shuf {f(outs)[1]:.3f}  (eval {time.time() - t0:.0f}s, elapsed {time.time() - t_start:.0f}s)", flush=True)
    m.fit(bank, steps=STEPS, bs=128, seed=SEED, log_every=1000, callback=cb, cb_steps=set(SN))
print("single2 done", flush=True)
