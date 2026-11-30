import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell.txt').read().replace("N_SERIES","N_TEST")
md("""# Method v2 candidate, first gate, and a chaotic regression check
Panda only. Needs `confirm4.py` plus the earlier files (`confirm_nonchaos.py`, `confirm2.py`, `diag_nonchaos.py`, `corrlib.py`, `lhlib.py`, `corrpanda.py`). Reuses corrector checkpoints in `results_confirm/` for the first four types and trains the rest (3 chaotic, 2 more non-chaotic).

Arms: **panda** | **v1** (ODE from the flawed chunk, sigma0 chosen by the amplitude-aware validation score) | **v2** (noise-initialised start, same score) | **v2+gate** (v2 only when the Panda chunk std / reference < tau; tau chosen on validation by a stated do-no-harm rule) | **parrot** | **zero**.

Questions: (1) does v2 beat v1 and Panda on distribution metrics across non-chaotic types? (2) does the gate stop the `sine_clean` / `quasi_periodic` harm without losing the gains? (3) on chaotic systems, does v2 regress relative to v1 (and Panda)?  All selection is on validation series only.""")
code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB = False
EDM_STEPS = 5000; N_TRAIN, N_VAL, N_TEST = 24, 6, 8      # keep EDM_STEPS and the counts so the first four checkpoints are reused
NONCHAOS = ["sine_clean", "sine_noisy", "ar2_stochastic_cycle", "lorenz_obs_noise", "quasi_periodic", "ar1_slow"]
CHAOS = ["lorenz63", "rossler", "halvorsen"]
SYSTEMS = None                                           # or a subset, e.g. ["sine_clean", "lorenz63"]
CK_DIR, OUT = "results_confirm", "results_confirm4"; os.makedirs(OUT, exist_ok=True); os.makedirs(CK_DIR, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm4 as c4, corrlib as cl
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data: non-chaotic (same seeds as before) + chaotic (fresh trajectories, seeds 100 / 200 / 0)
train, val, test = cf.split_data(N_TRAIN, N_VAL, N_TEST, types=NONCHAOS)
for nm in CHAOS:
    train[nm] = cl.simulate(nm, N_TRAIN, dg.NSTEP, 100); val[nm] = cl.simulate(nm, N_VAL, dg.NSTEP, 200); test[nm] = cl.simulate(nm, N_TEST, dg.NSTEP, 0)
names = [n for n in NONCHAOS + CHAOS if not SYSTEMS or n in SYSTEMS]
print({n: test[n].shape for n in names})
''')
code('''
# CELL 4 -- run (resumable per system; roughly 3-8 min per system on CPU plus training of the new correctors)
t0 = time.time(); res = {}
for nm in names:
    res[nm] = c4.run_system(nm, predictors["panda"], train, val, test, EDM_STEPS, CK_DIR, OUT)
print(f"done in {(time.time() - t0) / 60:.1f} min")
''')
code('''
# CELL 5 -- tables
pd.set_option("display.width", 220)
rows, pair = c4.table(res)
df = pd.DataFrame(rows); df.to_csv(f"{OUT}/c4_metrics.csv", index=False)
print(df.round(3).to_string(index=False))
pf = pd.DataFrame(pair); pf.to_csv(f"{OUT}/c4_paired.csv", index=False)
print("\\nPaired (win = second arm better on that metric over series; diff = second - first):")
print(pf.round(3).to_string(index=False))
for nm, o in res.items(): print(nm, "sigma0 v1", o["sel"]["s_v1"], "v2", o["sel"]["s_v2"], "tau", o["sel"]["tau"])
''')
code('''
# CELL 6 -- plot: PSD Hellinger^2 and MSE per system and arm
import matplotlib.pyplot as plt
arms = ["panda", "v1", "v2", "v2+gate", "parrot"]
fig, ax = plt.subplots(2, 1, figsize=(1.6 * len(res) + 3, 7), sharex=True)
x = np.arange(len(res)); w = 0.16
for i, a in enumerate(arms):
    ax[0].bar(x + i * w, [res[n]["per"][a]["psd_hel2"].mean() for n in res], w, label=a)
    ax[1].bar(x + i * w, [res[n]["per"][a]["mse_all"].mean() for n in res], w)
ax[0].set_ylabel("PSD Hellinger^2 (lower better)"); ax[0].set_yscale("log"); ax[1].set_ylabel("MSE (all chunks)")
ax[1].set_xticks(x + 2 * w); ax[1].set_xticklabels(list(res), rotation=30, ha="right", fontsize=8); ax[0].legend(fontsize=7)
plt.tight_layout(); plt.savefig(f"{OUT}/c4_overview.png", dpi=150); plt.show()
''')
md("""## Read-out rules (fixed in advance)
- **v2 vs v1/panda**: v2 is better if PSD/ACF/W1 drop and the median std ratio moves toward 1 on most non-chaotic types with paired win >= 7/8 on at least two metrics; the MSE rise should be about the size predicted for a correct sampler (~ up to 2x the series variance), not more.
- **Gate**: works if on `sine_clean` and `quasi_periodic` (a) the fire rate is low and (b) MSE is within ~5% of panda, while on `sine_noisy`, `ar2`, `lorenz_obs_noise` the metrics stay close to ungated v2. A gate that fires 100% or 0% everywhere is not selective.
- **Chaos regression**: v2 must not be clearly worse than v1 on PSD/ACF/W1 on `lorenz63`, `rossler`, `halvorsen`. If it is, the noise start stays an option for collapsed outputs only (the gate decides). This uses the same non-KL metrics; the earlier tail-KL pipeline is not reproduced here, so it is a regression check, not a replacement for the oracle table.
- Caveats: 8 test series, one seed, synthetic series, chaotic trajectories freshly simulated (not the earlier test sets), 5000 training steps, gate threshold from a coarse grid, reference std from the 4 real context chunks only.""")
nb.cells = C; nbf.write(nb, "confirm4.ipynb")
