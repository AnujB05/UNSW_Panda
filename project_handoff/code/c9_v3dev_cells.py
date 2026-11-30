# ======================= CELL V3A (train the A3 corrector, same bank / steps / seed as v2; ~ same time as the original pretraining) =======================
# Needs corr3.py (in c9_code.zip: extract it over the old .py files first).  Uses: bank, sel, ROOT, CK, EDM_STEPS from the earlier cells.
import os, pickle, json, numpy as np, torch, corr3, confirm9 as c9, corrlib as cl
ck = f"{CK}/a3_{EDM_STEPS}.pt"
cor3 = corr3.Corrector3(L=c9.L, h_len=c9.H, hidden=384, depth=3, M=64, seed=0, use_feat=True, use_s=True)
W3 = cl.Windows(bank, c9.L, c9.H, 128, 6)
if os.path.exists(ck): cor3.load(torch.load(ck)); print("a3 loaded")
else:
    cor3.fit(W3, steps=EDM_STEPS, bs=256, seed=0); torch.save(cor3.state(), ck)
print("params v3-lite:", cor.n_params(), " a3:", cor3.n_params())

# sigma0 for a3 on the SAME validation systems / score / grid as v2 (so the comparison is not tuned-vs-untuned)
ctxv, futv = cl.make_test_set(val, c9.K, c9.L); sel3 = {}
for s in c9.SIG2:
    sel3[s] = c9.val_score3(cl.closed_loop(predictors["panda"], ctxv, c9.K, c9.L, h_len=c9.H, correct=corr3.hook3(cor3, ctxv, corr3.const(s))), futv)
s_v3 = min(sel3, key=sel3.get)
print("a3 sigma0 grid (validation score3):", {k: round(v, 2) for k, v in sel3.items()}, "-> picked", s_v3, "| v2 grid:", {k: round(v, 2) for k, v in sel['t2'].items()})
pickle.dump(dict(sel3=sel3, s_v3=s_v3), open(f"{CK}/a3_sel.pkl", "wb"))

# ======================= CELL V3B (DEV systems only; never the test split).  Resumable. =======================
import time, pandas as pd, readout9 as r9, confirm7 as c7, lhlib as lh
DEV_OUT = "results_v3dev"; os.makedirs(DEV_OUT, exist_ok=True)
dev = c9.build_dev_registry(ROOT); dev = sorted(dev, key=lambda r: r["name"])
N_DEV = len(dev)            # lower this (e.g. 16) for a quick look; the dev pool is 11 val + up to 42 ambiguous systems
dev = dev[::max(1, len(dev) // N_DEV)][:N_DEV]
print("dev systems:", len(dev), "(val systems are the ones sigma0 was tuned on; read 'dev_ambig' as the clean part)")
G = {}
for r in dev:
    te, _ = c9.load_arrays(r); c0, _ = cl.make_test_set(te, c9.K, c9.L); G[r["name"]] = corr3.to_cw(c0)    # placeholder, features below
Gm = {n: cor3.feats(v).mean(0, keepdims=True) for n, v in G.items()}       # per-system mean g, used only for the shuffled control
names = [r["name"] for r in dev]; wrong = {n: names[(i + 7) % len(names)] for i, n in enumerate(names)}

def nrmse1(x, f):
    sd = f.std(1, keepdims=True) + 1e-9
    return np.sqrt((((x[:, :c9.L] - f[:, :c9.L]) / sd) ** 2).mean((1, 2)))
def run_dev(r):
    tag = f"{r['stratum']}_{r['name']}_L{r['level']}"; path = os.path.join(DEV_OUT, f"v3_{tag}.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge)
    P = predictors["panda"]; K, L, H = c9.K, c9.L, c9.H; t0 = time.time()
    B, _, D = ctx.shape; gw = np.repeat(Gm[wrong[r["name"]]], B * D, 0)
    arms = {"panda": cl.closed_loop(P, ctx, K, L, h_len=H),
            "v2": cl.closed_loop(P, ctx, K, L, h_len=H, correct=c9.cw_correct(cor, sel["s_v2"], True)),
            "v3": cl.closed_loop(P, ctx, K, L, h_len=H, correct=corr3.hook3(cor3, ctx, corr3.const(s_v3))),
            "v3_anneal": cl.closed_loop(P, ctx, K, L, h_len=H, correct=corr3.hook3(cor3, ctx, corr3.anneal(0.5, s_v3, 6))),
            "v3_wrong_g": cl.closed_loop(P, ctx, K, L, h_len=H, correct=corr3.hook3(cor3, ctx, corr3.const(s_v3), g_override=gw)),
            "v2_anneal": cl.closed_loop(P, ctx, K, L, h_len=H, correct=lambda fl, hist, k: c9.cw_correct(cor, 0.5 + (sel["s_v2"] - 0.5) * min(1.0, k / 6), True)(fl, hist, k)),
            "parrot": lh.parrot_batch(ctx, K * L, 48), "iaaft_ctx": c7.iaaft_ctx_rollout(ctx, K * L),
            "knn_cw": cl.closed_loop(c9.cw_predict(knn_cw.predict_batch), ctx, K, L, h_len=H)}
    per = {a: c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"]) for a, x in arms.items()}
    for a, x in arms.items(): per[a]["nrmse1"] = nrmse1(x, fut)
    out = dict(reg={k: v for k, v in r.items() if k != "path"}, per=per, n=len(test), D=D, secs=time.time() - t0)
    try: out["valid"] = c7.validity(tag, test, judge, r["dt"], r["lam"], log=lambda *_: None)
    except Exception as e: out["valid_err"] = str(e)[:100]
    pickle.dump(out, open(path + ".tmp", "wb")); os.replace(path + ".tmp", path)
    print(f"{tag:40s} {out['secs']:.0f}s kl_rg " + " ".join(f"{a}:{np.median(p['kl_rg']):.2f}" for a, p in per.items()), flush=True)
    return out
for r in dev:
    try: run_dev(r)
    except Exception as e: print("FAILED", r["name"], repr(e)[:150])

# ======================= CELL V3C (read-out; pre-stated before any a3 number exists) =======================
# Gates for a candidate to be worth a TEST run:  (G1) beats v2 on kl_rg in >= 60% of valid dev_ambig systems with sign p<0.05;  (G2) the wrong-g control is WORSE than v3 on kl_rg
# (otherwise the context features are not what helps);  (G3) v3_anneal first-chunk NRMSE median <= 1.1 x panda;  (G4) irreversibility / dc not worse than v2.
# Closing the IAAFT gap is NOT a gate -- it is reported.  Everything is dev-only.
res = [pickle.load(open(p, "rb")) for p in sorted(__import__("glob").glob(f"{DEV_OUT}/v3_*.pkl"))]
def table(stratum_filter):
    rs = [r for r in res if stratum_filter(r["reg"]["stratum"])]; rows = []
    for key in ("kl_rg", "sig_mmd", "irrev", "dc_abs"):
        ok = [r for r in rs if r9.valid(r, key if key != "dc_abs" else "dc_ratio") ] if key != "dc_abs" else rs
        for A, B in (("v3", "v2"), ("v3_anneal", "v2"), ("v3", "v3_wrong_g"), ("v3", "iaaft_ctx"), ("v3", "panda")):
            pr = [r9.paired(r, B, A, key) for r in ok]; pr = [p for p in pr if p]
            if not pr: continue
            w, l = sum(p["win"] for p in pr), sum(p["loss"] for p in pr)
            from scipy.stats import binomtest
            p_ = binomtest(w, w + l, .5).pvalue if w + l else float("nan")
            rows.append(dict(metric=key, cand=A, vs=B, n=len(pr), win=w, loss=l, tie=len(pr) - w - l, sign_p=round(p_, 3), med_logratio=round(float(np.median([p["log_ratio"] for p in pr])), 2)))
    return pd.DataFrame(rows)
for name, f in (("dev_ambig (clean)", lambda s: s == "dev_ambig"), ("val systems (sigma0 was tuned here)", lambda s: s != "dev_ambig")):
    print("\n==", name, "| log_ratio>0 means the candidate is better (kl_base/kl_cand);"); print(table(f).to_string(index=False))
nr = pd.DataFrame({a: [np.median(r["per"][a]["nrmse1"]) for r in res] for a in ("panda", "v2", "v3", "v3_anneal", "v2_anneal", "iaaft_ctx", "parrot")})
print("\nfirst-chunk NRMSE, median over systems (lower better; 1.0 = constant):\n", nr.median().round(3).to_string())

# ======================= CELL V3D (oracle-g check; run AFTER interrupting V3B; reuses finished pickles, adds one arm per system) =======================
# oracle g = the same per-series spectral features, but computed from the REAL FUTURE (3584 steps) instead of the 512-step context.  UPPER BOUND on what A3 could get from perfect per-series spectral info.
#   oracle g also fails to beat v2 / IAAFT  -> this design cannot use spectral information; A3 is dead as built.
#   oracle g helps, real g does not        -> the information matters; the bottleneck is estimating it from 512 steps (or g-as-system-ID overfitting).
import glob
done = [pickle.load(open(p, "rb")) for p in sorted(glob.glob(f"{DEV_OUT}/v3_*.pkl"))]
rows = []
for res_ in done:
    r = [d for d in dev if d["name"] == res_["reg"]["name"]][0]
    path = os.path.join(DEV_OUT, f"oracle_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rows.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge)
    g_or = cor3.feats(corr3.to_cw(fut))
    x = cl.closed_loop(predictors["panda"], ctx, c9.K, c9.L, h_len=c9.H, correct=corr3.hook3(cor3, ctx, corr3.const(s_v3), g_override=g_or))
    m = c7.all_metrics(x, fut, ctx, os_, r["dt"], r["lam"]); P = res_["per"]
    row = dict(system=r["name"], stratum=r["stratum"], **{a: float(np.median(P[a]["kl_rg"])) for a in ("v2", "v3", "v3_wrong_g", "iaaft_ctx", "parrot")}, v3_oracle_g=float(np.median(m["kl_rg"])))
    pickle.dump(row, open(path, "wb")); rows.append(row); print(row, flush=True)
d_or = pd.DataFrame(rows); print(d_or.round(2).to_string(index=False))
print("\nmedians over systems (state-space KL, lower better):\n", d_or[["v2", "v3", "v3_wrong_g", "v3_oracle_g", "iaaft_ctx", "parrot"]].median().round(3).to_string())

# ======================= CELL V3E (what does IAAFT have that v2 lacks?  marginal-distribution check; no training; ~1-2 min per finished dev system) =======================
# Takes the v2 rollout and replaces its amplitude distribution by a REAL one (quantile mapping, exactly IAAFT's last step), keeping v2's temporal ordering.
#   qmap_ctx    : real distribution = the 512-step context (information IAAFT has too)
#   qmap_oracle : real distribution = the real future (upper bound)
# If qmap_oracle / qmap_ctx land near IAAFT -> the gap is the AMPLITUDE DISTRIBUTION, not temporal/dynamical structure.  If they stay near v2 -> the gap is in the dynamics.
def qmap(x, ref):
    """x [B,T,D] generated, ref [B,Tr,D] real reference: per series and channel, map x's ranks onto ref's quantiles (keeps x's temporal order)."""
    out = np.empty_like(x)
    for b in range(x.shape[0]):
        for d in range(x.shape[2]):
            r = np.argsort(np.argsort(x[b, :, d])); q = (r + 0.5) / x.shape[1]
            out[b, :, d] = np.quantile(ref[b, :, d], q)
    return out.astype(np.float32)
rowsE = []
for res_ in [pickle.load(open(p, "rb")) for p in sorted(glob.glob(f"{DEV_OUT}/v3_*.pkl"))]:
    r = [d for d in dev if d["name"] == res_["reg"]["name"]][0]
    path = os.path.join(DEV_OUT, f"qmap_{r['stratum']}_{r['name']}.pkl")
    if os.path.exists(path): rowsE.append(pickle.load(open(path, "rb"))); continue
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge)
    x = cl.closed_loop(predictors["panda"], ctx, c9.K, c9.L, h_len=c9.H, correct=c9.cw_correct(cor, sel["s_v2"], True))
    P = res_["per"]; row = dict(system=r["name"])
    for nm, arm in (("v2", x), ("qmap_ctx", qmap(x, ctx)), ("qmap_oracle", qmap(x, fut))):
        m = c7.all_metrics(arm, fut, ctx, os_, r["dt"], r["lam"])
        for k in ("kl_rg", "dc_abs", "irrev", "sig_mmd"): row[f"{nm}:{k}"] = float(np.median(m[k]))
    for k in ("kl_rg", "dc_abs", "irrev", "sig_mmd"): row[f"iaaft:{k}"] = float(np.median(P["iaaft_ctx"][k]))
    pickle.dump(row, open(path, "wb")); rowsE.append(row); print(row["system"], {k: round(v, 2) for k, v in row.items() if k.endswith("kl_rg")}, flush=True)
dE = pd.DataFrame(rowsE).drop(columns="system")
print("\nmedians over systems (lower better):"); print(dE.median().round(3).unstack(0) if False else pd.DataFrame({m: {a: dE[f"{a}:{m}"].median() for a in ("v2", "qmap_ctx", "qmap_oracle", "iaaft")} for m in ("kl_rg", "dc_abs", "irrev", "sig_mmd")}).round(3).to_string())
