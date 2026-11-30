import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))

md("""# Diagnostic: is there a long-horizon rollout gap outside chaos?
No corrector here. We only measure frozen forecasters (Panda, optionally Chronos) in closed-loop rollouts of 3584 steps (28 chunks of 128, 512 context)
on series that are periodic, quasi-periodic, noise-driven and noisy-chaotic.

Hypotheses: **H1** collapse is general to MSE-trained foundation models | **H2** it is specific to chaos | **H3** a different failure appears (phase or amplitude drift).
Put `corrlib.py`, `lhlib.py`, `corrpanda.py`, `diag_nonchaos.py` in the notebook folder (same folder as the earlier long-horizon notebook).
Set `USE_STUB=True` first for a pipeline check (no models needed).""")

code('''
# CELL 1 -- config
import os, sys, time, json
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB    = False        # True = tiny stand-in predictors, no model download (pipeline check only)
USE_CHRONOS = True         # also roll out amazon/chronos-t5-small
N_SERIES    = 12           # series per type (each = 512 context + 3584 real continuation)
ONLY        = None         # e.g. ["sine_noisy", "ar2_stochastic_cycle"] to run a subset
REAL_CSVS   = {}           # optional real series, e.g. {"ETTh1": "ETTh1.csv", "Weather": "weather.csv"}; windows overlap (not independent)
OUT = "results_diag_nonchaos"; os.makedirs(OUT, exist_ok=True)
import diag_nonchaos as dg
print("config ok")
''')

code('''
# CELL 2 -- predictors
import torch
device = "cuda" if torch.cuda.is_available() else "cpu"
torch.set_num_threads(max(1, os.cpu_count() or 1))
predictors = {}
if USE_STUB:
    predictors["panda"] = lambda ctx: (0.6 * (ctx[:, -dg.L:, :] - ctx.mean(1, keepdims=True)) + ctx.mean(1, keepdims=True)).astype(np.float32)   # shrinks: should be flagged
else:
    import corrpanda as cp, lhlib as lh
    sys.path.insert(0, "./panda")
    from panda.patchtst.pipeline import PatchTSTPipeline
    pl = PatchTSTPipeline.from_pretrained(mode="predict", pretrain_path="GilpinLab/panda", device_map=device)
    conv, ok, det, sec = cp.probe_panda(pl, dg.L, 512)
    assert ok, "Panda probe failed: do not trust downstream numbers"
    predictors["panda"] = cp.PandaPredictor(pl, dg.L, 512, convention=conv).predict_batch
    if USE_CHRONOS:
        from chronos import ChronosPipeline
        cpipe = ChronosPipeline.from_pretrained("amazon/chronos-t5-small", device_map=device, torch_dtype=torch.float32)
        chr_ad = dg.ChronosAdapter(cpipe, dg.L, 512, num_samples=8)
        predictors["chronos"] = chr_ad.predict_batch
print("predictors:", list(predictors))
# speed test: one call per model on a realistic batch (N_SERIES series x 1 channel); a full arm = 28 such calls per series type
_x = (np.sin(np.arange(512) / 8.0)[None, :, None] + 0.1 * np.random.randn(N_SERIES, 512, 1)).astype(np.float32)
for _nm, _fn in predictors.items():
    _t0 = time.time(); _o = _fn(_x); _dt = time.time() - _t0
    print(f"{_nm}: one call {_dt:.1f}s -> one arm on one series type ~ {_dt * dg.K / 60:.1f} min; 7 series types ~ {_dt * dg.K * 7 / 60:.0f} min")
if "chronos" in predictors: print("Chronos call mode:", chr_ad.mode)
''')

code('''
# CELL 3 -- series suite (+ optional real series)
suite = dg.make_suite(N_SERIES, seed=0)
for nm, path in REAL_CSVS.items():
    try: suite[nm] = dg.load_real_csv(path, n_series=N_SERIES)
    except Exception as e: print("skip", nm, e)
print({k: v.shape for k, v in suite.items()})
''')

code('''
# CELL 4 -- run, resumable per series type (Panda ~0.1 s/call; roughly 10-30 min on CPU for the full suite with Chronos)
t0 = time.time()
rows, extras = dg.run_suite(suite, predictors, names=ONLY, cache_dir=f"{OUT}/cache")   # finished systems are saved; rerun this cell to resume
print(f"done in {(time.time() - t0) / 60:.1f} min")
df = pd.DataFrame(rows); df.to_csv(f"{OUT}/metrics.csv", index=False)
import pickle; pickle.dump(extras, open(f"{OUT}/extras.pkl", "wb"))
''')

code('''
# CELL 5 -- table + mechanical flags (a flag is not a conclusion)
pd.set_option("display.width", 200)
print(df.round(3).to_string(index=False))
print()
for sysn, arm, low_std, high_psd in dg.verdict(rows):
    print(f"{sysn:22s} {arm:8s} collapse-flag(std ratio<0.7): {low_std!s:5s} | spectrum-flag(PSD Hel2 > 3x floor): {high_psd}")
''')

code('''
# CELL 6 -- plots: (a) std ratio per chunk (when does collapse start), (b) DCT band energy ratio (which frequencies are lost), (c) MSE per chunk
import matplotlib.pyplot as plt
names = list(extras); arms = [a for a in extras[names[0]]]
fig, ax = plt.subplots(3, len(names), figsize=(3.2 * len(names), 8), squeeze=False)
for j, nm in enumerate(names):
    for a in arms:
        ax[0, j].plot(extras[nm][a]["chunk_std_ratio"], label=a)
        ax[1, j].plot(extras[nm][a]["band_ratio"], marker="o", label=a)
        ax[2, j].plot(extras[nm][a]["chunk_mse"], label=a)
    ax[0, j].axhline(1, c="k", lw=.5); ax[1, j].axhline(1, c="k", lw=.5)
    ax[0, j].set_title(nm, fontsize=8); ax[0, j].set_ylim(0, 1.6)
    ax[1, j].set_yscale("log")
ax[0, 0].set_ylabel("std ratio per chunk\\n(arm / real)"); ax[1, 0].set_ylabel("DCT band energy ratio\\n(low -> high freq)"); ax[2, 0].set_ylabel("MSE per chunk")
ax[0, 0].legend(fontsize=7); plt.tight_layout(); plt.savefig(f"{OUT}/diag_overview.png", dpi=150); plt.show()
''')

md("""## How to read this (decide before looking)
- **H1 supported** if Panda/Chronos tail std ratio < 0.7 or PSD Hellinger^2 > 3x floor on most non-chaotic types.
- **H2 supported** if the flags fire only on `lorenz_obs_noise` and the models track the periodic, stochastic and real series.
- **H3** if std ratio is near 1 but MSE per chunk grows and ACF distance is high, i.e. amplitude is kept but phase or period drifts.
- The DCT band plot says whether the lost energy is in high-frequency bands (supports a band-limited corrector) or everywhere.
- Compare against `parrot` (context copying), which is hard to beat on periodic data. A model that loses to parrot on a periodic series has a problem a corrector cannot fix.
- Caveats: 12 series per type, one seed, synthetic series, Chronos median forecasts only (probabilistic sampling not tested), no corrector yet.""")

nb.cells = C
nbf.write(nb, "diagnostic_nonchaos.ipynb")
