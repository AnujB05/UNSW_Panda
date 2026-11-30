import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell_panda.txt').read().replace("N_SERIES","N_TEST")
md("""# confirm7: metrics a linear surrogate cannot satisfy, stronger baselines, validity checks, Halvorsen audit
Panda only. Needs `confirm7.py` and the earlier files; reuses corrector checkpoints (`results_confirm/`) and the sigma0 choices saved by confirm4 (`results_confirm4/`), so no retraining for the 8 old systems. Halvorsen is replaced by `halvorsen14` (a=1.4), which needs a new corrector (5000 steps) and a new sigma0 selection. Expect about 45 to 75 min on CPU.

**Why:** confirm6 showed an AR(24) fit on the context matches the corrector on PSD / ACF / W1 for linear-stochastic series. Those are second-order statistics. Here we add metrics sensitive to nonlinear structure and, before trusting any of them, CHECK on each system whether the metric separates a linear surrogate from the real series.

**New metrics** (all computed by us; compare arms to each other, not to published numbers): `kl_rg` state-space KL(real || generated); `sig_mmd` MMD between depth-3 path signatures; `dc_ratio` one-step consistency under a kNN model fitted on real train series (1 = as consistent as real); `irrev` time-reversal asymmetry; `sf_half` structure-function (variogram-type) distance, not a proper scoring rule; `lyap_ratio` Rosenstein lambda1 ratio (chaos only, noisy); `copy` copy ratio (about 0 = copies the context).
**New arms:** `ar`, `iaaft_ctx` (IAAFT surrogates of the context, crude block concatenation), `knn` (analog forecaster fitted on train windows, run closed loop), `recipe` (arm with the best validation score2 among panda, v1, v2, ar).""")
code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB = False
USE_CHRONOS = False
EDM_STEPS = 5000; N_TRAIN, N_VAL, N_TEST = 24, 6, 8      # unchanged, so checkpoints, selections and test series are reused
NONCHAOS = ["sine_clean", "sine_noisy", "ar2_stochastic_cycle", "lorenz_obs_noise", "quasi_periodic", "ar1_slow"]
CHAOS = ["lorenz63", "rossler", "halvorsen14"]
SYSTEMS = None                        # e.g. ["sine_noisy", "lorenz63"] to run a subset
CK_DIR, C4, OUT = "results_confirm", "results_confirm4", "results_confirm7"
os.makedirs(OUT, exist_ok=True); os.makedirs(CK_DIR, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm7 as c7, corrlib as cl, lhlib as lh
lh.register_extra_systems()
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data (same seeds as before) and the Halvorsen audit
train, val, test = cf.split_data(N_TRAIN, N_VAL, N_TEST, types=NONCHAOS)
for nm in CHAOS:
    train[nm] = cl.simulate(nm, N_TRAIN, dg.NSTEP, 100); val[nm] = cl.simulate(nm, N_VAL, dg.NSTEP, 200); test[nm] = cl.simulate(nm, N_TEST, dg.NSTEP, 0)
names = [n for n in NONCHAOS + CHAOS if not SYSTEMS or n in SYSTEMS]
LAM, DT = {}, {}
print("Lyapunov audit (Benettin, per time unit) and parrot MSE (a chaotic series should NOT be copyable):")
for nm in ["lorenz63", "rossler", "halvorsen", "halvorsen14"]:
    lam, sd = lh.lyap_benettin(nm, n_ic=4); LAM[nm] = lam; DT[nm] = cl.parse_system(nm)[1]
    arr = cl.simulate(nm, 4, dg.NSTEP, 0); c_, f_ = cl.make_test_set(arr, dg.K, dg.L); pm = float(((lh.parrot_batch(c_, dg.K * dg.L, 48) - f_) ** 2).mean())
    print(f"   {nm:12s} lambda1 {lam:6.3f} +- {sd:.3f}   parrot MSE {pm:.2f}")
print({n: test[n].shape for n in names})
''')
code('''
# CELL 4 -- VALIDITY: does each metric separate linear surrogates from the REAL series?  (no forecaster; about 5 min)
V = {}
for nm in names:
    V[nm] = c7.validity(nm, test[nm], train[nm], dt=DT.get(nm), lam=LAM.get(nm) if nm in CHAOS else None, log=lambda *a: None)
vt = pd.DataFrame(c7.validity_table(V)); vt.to_csv(f"{OUT}/c7_validity.csv", index=False)
piv = vt.pivot(index="system", columns="metric", values="iaaft_over_floor").round(1); pa = vt.pivot(index="system", columns="metric", values="ar_over_floor").round(1)
pd.set_option("display.width", 220)
print("IAAFT surrogate of the real tail vs floor (x floor; >3 = metric can detect destroyed nonlinear structure):"); print(piv.to_string())
print("\\nAR(24) fitted on the real tail vs floor (x floor):"); print(pa.to_string())
print("\\nraw levels floor / iaaft / ar:"); print(vt.assign(lv=lambda d: d.floor.round(3).astype(str) + " / " + d.iaaft_real.round(3).astype(str) + " / " + d.ar_real.round(3).astype(str)).pivot(index="system", columns="metric", values="lv").to_string())
''')
code('''
# CELL 5 -- run (resumable per system)
t0 = time.time(); R = {}
for nm in names:
    R[nm] = c7.run_system(nm, predictors["panda"], train, val, test, EDM_STEPS, CK_DIR, OUT, C4, dt=DT.get(nm), lam=LAM.get(nm) if nm in CHAOS else None)
print(f"done in {(time.time() - t0) / 60:.1f} min")
''')
code('''
# CELL 6 -- tables
rows, pair = c7.table(R)
df = pd.DataFrame(rows); df.to_csv(f"{OUT}/c7_metrics.csv", index=False)
print(df.round(3).to_string(index=False))
pf = pd.DataFrame(pair); pf.to_csv(f"{OUT}/c7_paired.csv", index=False)
print("\\nPaired (win = first-named arm better; z = mean diff / se, negative diff = first arm better):"); print(pf.round(2).to_string(index=False))
for nm, o in R.items(): print(f"{nm:22s} recipe -> {o['recipe']:6s} val score2 { {k: round(v, 2) for k, v in o['recipe_scores'].items()} }  sigma0 {o['sel']}")
''')
code('''
# CELL 7 -- plots: validity heatmap and state-space views for the chaotic systems
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))
for a, (p, t) in zip(ax, ((piv, "IAAFT-of-real / floor"), (pa, "AR-of-real / floor"))):
    cols = [c for c in ["kl_rg", "sig_mmd", "dc_ratio", "irrev", "sf_half", "psd_hel2", "acf_dist", "w1"] if c in p.columns]
    im = a.imshow(np.log10(p[cols].clip(lower=0.1).values), cmap="viridis", aspect="auto", vmin=-1, vmax=2)
    a.set_xticks(range(len(cols))); a.set_xticklabels(cols, rotation=40, ha="right"); a.set_yticks(range(len(p))); a.set_yticklabels(p.index, fontsize=8); a.set_title(t + "  (colour = log10)")
    for i in range(p.shape[0]):
        for j, c in enumerate(cols): a.text(j, i, f"{p[c].values[i]:.0f}" if abs(p[c].values[i]) >= 10 else f"{p[c].values[i]:.1f}", ha="center", va="center", color="w", fontsize=7)
plt.tight_layout(); plt.savefig(f"{OUT}/c7_validity.png", dpi=150); plt.show()
ch = [n for n in CHAOS if n in R]
if ch:
    arms_ = ["real", "panda", "v1", "v2", "ar", "knn", "iaaft_ctx", "parrot"]
    fig, ax = plt.subplots(len(ch), len(arms_), figsize=(2.1 * len(arms_), 2.2 * len(ch)), squeeze=False)
    for r, nm in enumerate(ch):
        for c, a in enumerate(arms_):
            x = R[nm]["example_real"] if a == "real" else R[nm]["example"][a]
            ax[r, c].plot(x[:, 0], x[:, -1], lw=0.3); ax[r, c].set_xticks([]); ax[r, c].set_yticks([]); ax[r, c].set_title(a if r == 0 else "", fontsize=8)
        ax[r, 0].set_ylabel(nm, fontsize=8)
    plt.tight_layout(); plt.savefig(f"{OUT}/c7_state_space.png", dpi=150); plt.show()
''')
code('''
# CELL 8 -- OPTIONAL: longer rollouts (about 10,000 steps) for the chaotic systems.  Set LONG = True to run (extra 20-40 min on CPU).
LONG = False
if LONG:
    LR = {}
    for nm in [n for n in CHAOS if n in R]:
        cor = cf.train_corrector(train[nm], EDM_STEPS, ck_path=os.path.join(CK_DIR, f"edm_{nm}_{EDM_STEPS}.pt"))
        LR[nm] = c7.run_long(nm, predictors["panda"], cor, R[nm]["sel"], n=4, K_long=78, dt=DT.get(nm), lam=LAM.get(nm))
    pickle.dump(LR, open(f"{OUT}/c7_long.pkl", "wb"))
''')
md("""## Read-out rules (fixed in advance; written before seeing results)
1. **Usable metric:** a metric can support a claim on a system only if, in the validity table, BOTH the IAAFT-of-real and the AR-of-real levels are at least 3x the floor there. Where they are not, the metric is satisfiable by a linear surrogate and we make no corrector claim from it on that system.
2. **Corrector claim (per system, per usable metric):** v1, v2 or recipe must beat `ar`, `iaaft_ctx` and `knn` with paired wins >= 6/8 and |z| >= 2 in the favourable direction. Then also check `copy` > 0.5 (not copying the context) and the MSE cost.
3. **Chaotic systems:** also require `lyap_ratio` within 0.7 to 1.3 (noisy estimator; treat as supporting evidence only).
4. **Recipe:** report which arm it picked per system; it counts only if it is within noise of the best fixed arm on the usable metrics.
5. **If `knn` or `ar` ties the corrector on every usable metric** the corrector is not demonstrated to be needed on that system, and the claim must be narrowed accordingly.
6. **Halvorsen:** `halvorsen` (a=1.89) should show lambda1 near 0 and parrot MSE near 0.1 (periodic, so excluded earlier); `halvorsen14` should show lambda1 about 0.7 and parrot MSE near 2.

## Caveats written in advance
8 test series per system, one seed, synthetic data, Panda only. The AR arm fitted on 512 samples under-shoots amplitude on some series (see confirm6), so some AR losses are fitting weakness, not model class. `iaaft_ctx` joins independent 512-step surrogates without smoothing. `dc_ratio` is circular to the extent the kNN one-step model is itself nonlinear and fitted on the same generator family; it is large for parroting-free but off-manifold series by design, and near 1 for anything copied from real data. `sig_mmd` and `sf_half` thresholds were not tuned. DynaBase is excluded (diverged in a stub test). Sigma0 was selected with the old score2, which includes PSD / ACF / W1, so the corrector arms are tuned to metrics that favour linear surrogates; this works against the corrector on the new metrics, not for it.""")
nb.cells = C; nbf.write(nb, "confirm7.ipynb")
