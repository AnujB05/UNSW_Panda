import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell_panda.txt').read().replace("N_SERIES","N_TEST")
md("""# Frequency-split correction, failure-mode rule, and a context-spectrum surrogate baseline
Panda only. Needs `confirm6.py` and the earlier files; reuses corrector checkpoints in `results_confirm/` (no retraining) and, if present, the baselines saved in `results_confirm4/` (panda, v1, v2, parrot) and `results_confirm5/` (rescale) for the SAME test series. About 30 min on CPU.

- **1. Frequency-split correction (v1s, v2s):** during the ODE, bands where Panda is reliable (teacher-forced error/real energy < 0.3 on validation series) are held at Panda's values; only the other bands are regenerated.
- **2. Failure-mode rule ('auto'):** from validation only. Untrusted bands where Panda has much LESS energy than real (median ratio < 0.5) => 'missing' => start from noise (v2s); much MORE (> 2) => 'rough' => start from Panda's chunk (v1s).
- **3. Surrogate baselines:** `ar` = AR(24) fitted on the real context and sampled; `ar+panda` = Panda's trusted bands + AR-sample untrusted bands. If these match the corrector, a trained denoiser is not needed.""")
code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB = False
USE_CHRONOS = False
EDM_STEPS = 5000; N_TRAIN, N_VAL, N_TEST = 24, 6, 8      # unchanged, so checkpoints and test series are reused
NONCHAOS = ["sine_clean", "sine_noisy", "ar2_stochastic_cycle", "lorenz_obs_noise", "quasi_periodic", "ar1_slow"]
CHAOS = ["lorenz63", "rossler"]
SYSTEMS = None
CK_DIR, C4, C5, OUT = "results_confirm", "results_confirm4", "results_confirm5", "results_confirm6"; os.makedirs(OUT, exist_ok=True); os.makedirs(CK_DIR, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm6 as c6, corrlib as cl
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data (same seeds as before)
train, val, test = cf.split_data(N_TRAIN, N_VAL, N_TEST, types=NONCHAOS)
for nm in CHAOS:
    train[nm] = cl.simulate(nm, N_TRAIN, dg.NSTEP, 100); val[nm] = cl.simulate(nm, N_VAL, dg.NSTEP, 200); test[nm] = cl.simulate(nm, N_TEST, dg.NSTEP, 0)
names = [n for n in NONCHAOS + CHAOS if not SYSTEMS or n in SYSTEMS]
print({n: test[n].shape for n in names})
''')
code('''
# CELL 4 -- run (resumable per system)
t0 = time.time(); R = {}
for nm in names: R[nm] = c6.run_system(nm, predictors["panda"], train, val, test, EDM_STEPS, CK_DIR, OUT, C4, C5)
print(f"done in {(time.time() - t0) / 60:.1f} min")
''')
code('''
# CELL 5 -- tables
pd.set_option("display.width", 220)
rows, pair = c6.table(R)
df = pd.DataFrame(rows); df.to_csv(f"{OUT}/c6_metrics.csv", index=False); print(df.round(3).to_string(index=False))
pf = pd.DataFrame(pair); pf.to_csv(f"{OUT}/c6_paired.csv", index=False); print("\\nPaired (win = second arm better):"); print(pf.round(3).to_string(index=False))
for nm, o in R.items(): print(f"{nm:22s} trusted bands {o['trusted'].astype(int)} | untrusted median Panda/real {o['med']:.2f} -> mode {o['mode']} | sigma0 {o['sel']}")
''')
code('''
# CELL 6 -- plot: PSD and W1 for the main arms
import matplotlib.pyplot as plt
arms = [a for a in ["panda", "rescale", "v1", "v2", "v1s", "v2s", "auto", "ar", "ar+panda", "parrot"] if all(a in R[n]["per"] for n in R)]
fig, ax = plt.subplots(3, 1, figsize=(1.9 * len(R) + 3, 9), sharex=True); x = np.arange(len(R)); w = 0.8 / len(arms)
for r, (key, lab) in enumerate((("psd_hel2", "PSD Hellinger^2"), ("w1", "marginal W1"), ("mse_all", "MSE (all chunks)"))):
    for i, a in enumerate(arms): ax[r].bar(x + i * w, [R[n]["per"][a][key].mean() for n in R], w, label=a)
    ax[r].set_ylabel(lab)
ax[0].set_yscale("log"); ax[0].legend(fontsize=6, ncol=5); ax[2].set_ylim(0, 3); ax[2].set_xticks(x + 0.4); ax[2].set_xticklabels(list(R), rotation=30, ha="right", fontsize=8)
plt.tight_layout(); plt.savefig(f"{OUT}/c6_overview.png", dpi=150); plt.show()
''')
md("""## Read-out rules (fixed in advance)
- **Split helps** if v1s/v2s beat v1/v2 on PSD/ACF/W1 on at least the series where Panda's low bands are good (`sine_noisy`, `lorenz_obs_noise`, `ar1_slow`) with paired wins >= 6/8, without raising MSE much. If v2s is not better than v2, the trusted-band projection adds nothing and the plain corrector stays.
- **Rule works** if `auto` is within noise of the better of v1s/v2s on every system, using validation information only. Check the printed mode per system against the series type (stochastic should be 'missing', chaos/smooth 'rough' or 'mixed').
- **Surrogate**: if `ar` or `ar+panda` is within ~1.5x of v2s on PSD/ACF/W1 on stochastic series, a trained denoiser is not demonstrated to be necessary there and the claim must be restricted. On chaos the AR surrogate cannot capture coupling (independent channels), so a win there for the corrector is expected and weak evidence.
- Caveats: 8 test series, one seed, same grid and selection rule as confirm4, bands of 16 coefficients, theta=0.3 and the 0.5/2 mode thresholds are fixed by me before seeing results, AR order 24 fixed, halvorsen excluded.""")
nb.cells = C; nbf.write(nb, "confirm6.ipynb")
