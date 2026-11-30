import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell.txt').read().replace("N_SERIES","N_TEST").replace("7 series types ~ {_dt * dg.K * 7 / 60:.0f} min","4 series types ~ {_dt * dg.K * 4 / 60:.0f} min")

md("""# Fast confirmation: collapse mechanism, sample paths, and the existing corrector outside chaos
Questions (decided before looking):
- **E1** Is the Panda std shrinkage present with REAL history (teacher-forced)? If yes: a property of the one-step model (consistent with an MSE-optimal mean). If it only appears closed-loop: feedback. Either outcome is informative.
- **E2** Does Chronos with one sampled path (not the median of 8) keep variance?
- **E3** The existing corrector, trained per type on fresh series from the same generator family; sigma0 picked on a separate validation set by *PSD Hellinger^2 + ACF distance of the tail* (distribution only). Report distribution metrics AND MSE. `sine_clean` = do-no-harm check.

Same folder as before (`corrlib.py lhlib.py corrpanda.py diag_nonchaos.py confirm_nonchaos.py`). `USE_STUB=True` for a pipeline check.""")

code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB    = False
USE_CHRONOS = True       # adds the single-sample Chronos arm (and Chronos+corrector). Set False to run Panda only (fast).
CORR_ON_CHRONOS = True
EDM_STEPS   = 5000       # corrector training steps per series type (earlier real runs used more; this is a speed setting)
N_TRAIN, N_VAL, N_TEST = 24, 6, 8
SIGMA_GRID  = (1.0, 1.5, 2.0, 3.0)
SYSTEMS     = None       # or a subset of ["sine_clean","sine_noisy","ar2_stochastic_cycle","lorenz_obs_noise"]
OUT = "results_confirm"; os.makedirs(OUT, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data (train / val / test use different seeds; test = same seed as the diagnostic)
train, val, test = cf.split_data(N_TRAIN, N_VAL, N_TEST)
print({k: v.shape for k, v in test.items()})
''')
code('''
# CELL 4 -- E1 teacher-forced vs closed-loop std ratio per chunk (Panda only; cheap)
e1 = cf.e1_teacher_vs_closed(predictors["panda"], test, systems=SYSTEMS, n=N_TEST)
pickle.dump(e1, open(f"{OUT}/e1.pkl", "wb"))
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, len(e1), figsize=(3.4 * len(e1), 3), squeeze=False)
for j, (nm, r) in enumerate(e1.items()):
    ax[0, j].plot(r["tf_std"], label="teacher-forced"); ax[0, j].plot(r["cl_std"], label="closed-loop"); ax[0, j].axhline(1, c="k", lw=.5)
    ax[0, j].set_title(nm, fontsize=8); ax[0, j].set_ylim(0, 1.5)
ax[0, 0].set_ylabel("pred std / real std"); ax[0, 0].legend(fontsize=7); plt.tight_layout(); plt.savefig(f"{OUT}/e1.png", dpi=150); plt.show()
''')
code('''
# CELL 5 -- E2 + E3: arms per series type = panda, panda+corr, chronos1 (one sampled path), chronos1+corr, parrot, zero. Resumable per series type.
t0 = time.time()
con = ("panda", "chronos1") if CORR_ON_CHRONOS else ("panda",)
res = cf.run_e3(predictors, train, val, test, EDM_STEPS, OUT, grid=SIGMA_GRID, systems=SYSTEMS, corrector_on=con)
print(f"done in {(time.time() - t0) / 60:.1f} min")
''')
code('''
# CELL 6 -- tables
pd.set_option("display.width", 220)
rows, pair = cf.e3_table(res)
df = pd.DataFrame(rows); df.to_csv(f"{OUT}/e3_metrics.csv", index=False)
show = ["system", "arm", "std_ratio", "psd_hel2", "acf_dist", "w1", "mse_c1", "mse_all"]
print(df[show].round(3).to_string(index=False))
print("\\nPaired: corrector vs its base (panda). win = fraction of series where the corrector is better (smaller). diff = corr - base, +/- s.e.")
pf = pd.DataFrame(pair); pf.to_csv(f"{OUT}/e3_paired.csv", index=False)
print(pf[["system", "sigma0", "n"] + [c for c in pf.columns if c.endswith("_win") or c.endswith("_diff")]].round(3).to_string(index=False))
print("\\nFlags (fixed: spectrum flag needs PSD Hel2 > max(3x floor, 0.02); seasonal_trend skipped):")
for s, a, c, h in cf.verdict2(rows): print(f"{s:22s} {a:16s} collapse {c!s:5s} spectrum {h}")
''')
code('''
# CELL 7 -- sigma0 table (validation) and re-flagging of the earlier diagnostic with the fixed flags (no recompute)
for nm, o in res.items(): print(nm, "chosen sigma0", o["sigma0"], {k: round(v["score"], 3) for k, v in o["sigma_table"].items()})
try:
    old = pd.read_csv("results_diag_nonchaos/metrics.csv"); orows = old.to_dict("records")
    print("\\nOld diagnostic, fixed flags:")
    for s, a, c, h in cf.verdict2(orows): print(f"{s:22s} {a:8s} collapse {c!s:5s} spectrum {h}")
except Exception as e: print("old metrics not found:", e)
''')
md("""## Read-out rules (fixed in advance)
- **E1**: teacher-forced std ratio << 1 on `sine_noisy`/`ar2`/`lorenz_obs_noise` => shrinkage is a one-step property (MSE-optimal-mean story supported; feedback not needed). Teacher-forced ~ 1 and closed-loop << 1 => feedback loop. Mixed => both.
- **E2**: `chronos1` std ratio near 1 with high MSE => sampling avoids collapse but pays in MSE; still << 1 => collapse is not only a median artefact.
- **E3**: corrector helps if PSD/ACF improve in most paired series (win > 0.5) with the difference larger than ~2 s.e.; harm if MSE rises: report it, do not hide it. On `sine_clean` it must not hurt (else a gate is needed).
- Caveats: 8 test series, one seed, one sigma0 criterion, corrector trained 5000 steps, synthetic data, per-type training on the same generator family (no distribution shift), `zero` arm shows the MSE of predicting the context mean.""")
nb.cells = C
nbf.write(nb, "confirm_nonchaos.ipynb")
