import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell_panda.txt').read().replace("N_SERIES","N_TEST")
md("""# confirm8: does the corrector have a niche against the analog (kNN) forecaster?
Panda only. Needs `confirm8.py` and the earlier files, plus the confirm7 outputs (`results_confirm7/c7_*.pkl`) and corrector checkpoints (`results_confirm/`). Each section is resumable and can be run on its own (set `SECTIONS`).

confirm7 found that a kNN analog forecaster fitted on the SAME train series (no Panda) matches or beats Panda+corrector on every metric that passed the validity check. Four questions that could explain or reverse that:
- **A data efficiency:** corrector vs kNN with only 1, 3, 6 train series (24 = confirm7). Hypothesis for a niche: kNN needs a dense library, the corrector does not. Competing: both degrade alike, or kNN stays better.
- **B base ablation:** corrector on Panda vs on a dumb base (persistence) vs on the kNN forecaster; sigma0 re-selected per base. Asks whether Panda adds anything in-system, and whether the corrector improves the analog forecaster.
- **C fairness:** 12000-step corrector (confirm7: 5000) and sigma0 selected with `score3` = old score + log1p(state-space KL) so the selection no longer favours linear surrogates. Tests whether the confirm7 gap was training length or selection.
- **D higher dimension:** Lorenz-96, 10 variables, where analogs should suffer from dimensionality. Needs Panda to accept 10 channels; the notebook checks first.

Rough CPU times (guess, depends on your machine): A 40 to 70 min, B 40 min, C 40 to 90 min (12000 steps), D 40 min.""")
code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB = False
USE_CHRONOS = False
SECTIONS = ["A", "B", "C", "D"]            # run a subset, e.g. ["A"]
EDM_STEPS, STEPS_LONG = 5000, 12000
SEEDS = (0,)                               # corrector training seeds for section C; add 1, 2 for intervals (costly)
SIZES = (1, 3, 6)
N_TRAIN, N_VAL, N_TEST = 24, 6, 8          # unchanged, so the confirm7 test series are reused
CHAOS = ["lorenz63", "rossler", "halvorsen14"]
EFF_SYSTEMS = CHAOS + ["lorenz_obs_noise", "quasi_periodic"]
CK_DIR, C7, OUT = "results_confirm", "results_confirm7", "results_confirm8"
os.makedirs(OUT, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm7 as c7, confirm8 as c8, corrlib as cl, lhlib as lh
lh.register_extra_systems()
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data (same seeds as confirm7) and Lyapunov values
types = [t for t in ["lorenz_obs_noise", "quasi_periodic"] if t in EFF_SYSTEMS]
train, val, test = cf.split_data(N_TRAIN, N_VAL, N_TEST, types=types)
for nm in CHAOS:
    train[nm] = cl.simulate(nm, N_TRAIN, dg.NSTEP, 100); val[nm] = cl.simulate(nm, N_VAL, dg.NSTEP, 200); test[nm] = cl.simulate(nm, N_TEST, dg.NSTEP, 0)
LAM = {nm: lh.lyap_benettin(nm, n_ic=4)[0] for nm in CHAOS}; DT = {nm: cl.parse_system(nm)[1] for nm in CHAOS}
print({k: round(v, 3) for k, v in LAM.items()})
lam_of = lambda nm: LAM.get(nm) if nm in CHAOS else None
pd.set_option("display.width", 240)
''')
code('''
# CELL 4 -- A: data efficiency
if "A" in SECTIONS:
    t0 = time.time(); RA = {}
    for nm in EFF_SYSTEMS:
        RA[nm] = c8.run_efficiency(nm, predictors["panda"], train, val, test, EDM_STEPS, CK_DIR, OUT, C7, SIZES, dt=DT.get(nm), lam=lam_of(nm))
    print(f"A done in {(time.time() - t0) / 60:.1f} min")
    rows, pair = c8.eff_table(RA); dA = pd.DataFrame(rows); dA.to_csv(f"{OUT}/c8A_metrics.csv", index=False); print(dA.round(3).to_string(index=False))
    pA = pd.DataFrame(pair); pA.to_csv(f"{OUT}/c8A_paired.csv", index=False); print("\\nPaired (win = corrector better than knn at the same n; z<0 favours the corrector):"); print(pA.round(2).to_string(index=False))
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, len(RA), figsize=(3.2 * len(RA), 6), squeeze=False)
    for j, nm in enumerate(RA):
        d = dA[dA.system == nm]
        for r, (col, lab) in enumerate((("kl_med", "state-space KL (median)"), ("dc_abs", "|log dc_ratio|"))):
            for a in ("v1", "v2", "knn"):
                s = d[d.arm == a].sort_values("n_train"); ax[r, j].plot(s.n_train, s[col], "o-", label=a)
            ax[r, j].set_xscale("log"); ax[r, j].set_xlabel("train series"); ax[r, j].set_title(nm if r == 0 else "", fontsize=9); ax[r, j].set_ylabel(lab, fontsize=8)
            if col == "kl_med": ax[r, j].set_yscale("log")
    ax[0, 0].legend(fontsize=7); plt.tight_layout(); plt.savefig(f"{OUT}/c8A_efficiency.png", dpi=150); plt.show()
''')
code('''
# CELL 5 -- B: base ablation (Panda vs persistence vs kNN as the base; corrector on top)
if "B" in SECTIONS:
    t0 = time.time(); RB = {}
    for nm in CHAOS + ["lorenz_obs_noise"]:
        RB[nm] = c8.run_base(nm, predictors["panda"], train, val, test, EDM_STEPS, CK_DIR, OUT, dt=DT.get(nm), lam=lam_of(nm))
    print(f"B done in {(time.time() - t0) / 60:.1f} min")
    rows, pair = c8.base_table(RB); dB = pd.DataFrame(rows); dB.to_csv(f"{OUT}/c8B_metrics.csv", index=False); print(dB.round(3).to_string(index=False))
    pB = pd.DataFrame(pair); pB.to_csv(f"{OUT}/c8B_paired.csv", index=False); print("\\nPaired (win = second-named better; z<0 favours the first-named):"); print(pB.round(2).to_string(index=False))
    for nm, o in RB.items(): print(nm, o["sel"])
''')
code('''
# CELL 6 -- C: fairness (12000-step corrector, score3 selection, optional seeds)
if "C" in SECTIONS:
    t0 = time.time(); RC = {}
    for nm in CHAOS:
        RC[nm] = c8.run_fair(nm, predictors["panda"], train, val, test, STEPS_LONG, CK_DIR, OUT, C7, SEEDS, dt=DT.get(nm), lam=lam_of(nm))
    print(f"C done in {(time.time() - t0) / 60:.1f} min")
    rows, pair = c8.fair_table(RC); dC = pd.DataFrame(rows); dC.to_csv(f"{OUT}/c8C_metrics.csv", index=False); print(dC.round(3).to_string(index=False))
    pC = pd.DataFrame(pair); pC.to_csv(f"{OUT}/c8C_paired.csv", index=False); print("\\nPaired vs knn (z<0 favours the corrector):"); print(pC.round(2).to_string(index=False))
''')
code('''
# CELL 7 -- D: Lorenz-96 (10 variables).  Checks that Panda accepts 10 channels first.
if "D" in SECTIONS:
    n96 = c8.register_l96(10, 8.0, 0.02)
    ok = True
    try:
        _x = np.random.randn(2, 512, 10).astype(np.float32); _o = predictors["panda"](_x); assert _o.shape == (2, dg.L, 10), _o.shape
    except Exception as e:
        ok = False; print("Panda does not accept 10 channels here:", repr(e)[:300], "-> skip D or use a channel-independent wrapper")
    if ok:
        lam96, sd96 = lh.lyap_benettin(n96, n_ic=4); print(f"{n96}: lambda1 {lam96:.3f} +- {sd96:.3f} per time unit; chunk = {lam96 * dg.L * 0.02:.2f} Lyapunov times")
        tr96 = {n96: cl.simulate(n96, N_TRAIN, dg.NSTEP, 100)}; va96 = {n96: cl.simulate(n96, N_VAL, dg.NSTEP, 200)}; te96 = {n96: cl.simulate(n96, N_TEST, dg.NSTEP, 0)}
        V96 = c7.validity(n96, te96[n96], tr96[n96], dt=0.02, lam=lam96, log=lambda *a: None)
        print("validity (floor / IAAFT-of-real / AR-of-real):", {k: tuple(round(x, 3) for x in v) for k, v in V96.items()})
        R96 = {n96: c7.run_system(n96, predictors["panda"], tr96, va96, te96, EDM_STEPS, CK_DIR, OUT, None, dt=0.02, lam=lam96)}
        rows, pair = c7.table(R96); d96 = pd.DataFrame(rows); d96.to_csv(f"{OUT}/c8D_metrics.csv", index=False); print(d96.round(3).to_string(index=False))
        p96 = pd.DataFrame(pair); p96.to_csv(f"{OUT}/c8D_paired.csv", index=False); print(p96.round(2).to_string(index=False))
''')
md("""## Read-out rules (fixed in advance)
- **Same judge as confirm7.** A metric counts only where the confirm7 validity gate passed (IAAFT-of-real and AR-of-real both >= 3x floor): `kl_rg` and `dc_abs` on the chaotic systems. For Lorenz-96 the gate is re-run in cell 7 first; if it fails there, no claim from D.
- **A (niche):** the corrector has a data-efficiency niche only if, at n = 1 and 3 on at least 2 of the 5 systems, v1 or v2 beats kNN on `kl_rg` AND `dc_abs` (paired wins >= 6/8 and |z| >= 2), while kNN is still better at n = 24. If kNN is better or tied at every n, there is no niche.
- **B (Panda necessary?):** Panda is useful in-system only if Panda+corrector beats flat+corrector and knn+corrector on `kl_rg` and `dc_abs` with the same criterion. If flat+corrector or knn+corrector is within |z| < 2, Panda adds nothing there. Also record whether knn+corrector beats knn alone (does the corrector improve an analog forecaster?).
- **C (fairness):** if the 12000-step, score3-selected corrector reaches knn (no |z| >= 2 gap in knn's favour on both metrics) on at least 2 of 3 chaotic systems, the confirm7 gap was training or selection. If knn still wins, the gap stands. With one seed, treat a close call as undecided.
- **D (higher dimension):** report kNN's degradation relative to Lorenz-63 and whether the corrector beats it on `kl_rg` and `dc_abs`.
- Report medians as well as means for KL (a few series can dominate).

## Caveats written in advance
8 test series (3 seeds only if you add them), synthetic data, Panda only. kNN uses the same train series as the corrector, but a per-system in-distribution library; the persistence base is deliberately uninformative. `score3` (selection) is new and was chosen by me after seeing that score2 favours linear surrogates; the corrector arms in C and B are tuned with it, kNN is not tuned. Selection uses 6 validation series. In D the Lyapunov-based chunk length and the 10-D state-space KL are noisy; kNN and corrector hyperparameters were not tuned for 10 dimensions. The one-step consistency model (`dc`) is a kNN model, so it is partly circular for the kNN arm; `kl_rg`, PSD and W1 are not.""")
nb.cells = C; nbf.write(nb, "confirm8.ipynb")
