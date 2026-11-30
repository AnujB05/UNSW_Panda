import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell_panda.txt').read().replace("N_SERIES","N_TEST")
md("""# Failure anatomy of Panda's long rollouts (no corrector training; Panda only; about 10 min on CPU)
Three questions, decided before looking:
- **A. Which frequencies does Panda lose?** Per-DCT-band energy of Panda chunks vs real chunks (relative to each chunk's start value, as the corrector sees them): teacher-forced, closed-loop early (chunks 0-3), closed-loop late (12-27), plus the teacher-forced ERROR spectrum. An isotropic-Gaussian denoiser assumes the failure looks the same in every band.
- **B. Is the shrinking amplitude-dependent?** Shrink the real context by alpha, predict one chunk, measure output std / input std. Constant in alpha => no amplitude-dependent contraction. Also the closed-loop per-step gain against the amplitude itself.
- **C. Is a plain rescale enough?** After each Panda chunk, rescale its deviations so its std matches the real context chunks. Compare with panda and with v1/v2 (read from `results_confirm4/` if present, no recompute).

Needs `confirm5.py` and the earlier files. Uses the same test series (seed 0, 8 per type) as before.""")
code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB = False
N_TEST = 8
NONCHAOS = ["sine_clean", "sine_noisy", "ar2_stochastic_cycle", "lorenz_obs_noise", "quasi_periodic", "ar1_slow"]
CHAOS = ["lorenz63", "rossler"]                       # halvorsen left out: its test series looked periodic in confirm4
SYSTEMS = None
OUT, C4_DIR = "results_confirm5", "results_confirm4"; os.makedirs(OUT, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm5 as c5, corrlib as cl
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data (same test series as before)
_, _, test = cf.split_data(2, 2, N_TEST, types=NONCHAOS)
for nm in CHAOS: test[nm] = cl.simulate(nm, N_TEST, dg.NSTEP, 0)
names = [n for n in NONCHAOS + CHAOS if not SYSTEMS or n in SYSTEMS]
print({n: test[n].shape for n in names})
''')
code('''
# CELL 4 -- run (resumable)
t0 = time.time(); R = {}
for nm in names: R[nm] = c5.run_system(nm, predictors["panda"], test[nm], OUT, C4_DIR, n=N_TEST)
print(f"done in {(time.time() - t0) / 60:.1f} min")
''')
code('''
# CELL 5 -- plots A: band energy ratio (pred/real) per band; error/real
import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, len(R), figsize=(2.9 * len(R), 6), squeeze=False)
for j, (nm, o) in enumerate(R.items()):
    a = o["an"]; x = np.arange(c5.NB); m = a["real_share"] > 1e-4          # ignore bands with (almost) no real energy
    for key, lab in (("tf", "teacher-forced"), ("cl_early", "closed-loop early"), ("cl_late", "closed-loop late")):
        ax[0, j].plot(x[m], np.where(m, a[key], np.nan)[m], marker="o", ms=3, label=lab)
    ax[0, j].axhline(1, c="k", lw=.5); ax[0, j].set_yscale("log"); ax[0, j].set_title(nm, fontsize=8)
    ax[1, j].plot(x[m], np.where(m, a["err"], np.nan)[m], marker="o", ms=3, c="r"); ax[1, j].axhline(1, c="k", lw=.5); ax[1, j].set_yscale("log")
    ax[1, j].set_xlabel("DCT band (0 = lowest freq)")
ax[0, 0].set_ylabel("band energy pred / real"); ax[1, 0].set_ylabel("teacher-forced error / real"); ax[0, 0].legend(fontsize=6)
plt.tight_layout(); plt.savefig(f"{OUT}/c5_bands.png", dpi=150); plt.show()
''')
code('''
# CELL 6 -- plots B: response curve and closed-loop per-step gain vs amplitude
fig, ax = plt.subplots(2, len(R), figsize=(2.9 * len(R), 6), squeeze=False)
for j, (nm, o) in enumerate(R.items()):
    ax[0, j].plot(o["rc"]["alphas"], o["rc"]["ratio"], marker="o"); ax[0, j].set_title(nm, fontsize=8); ax[0, j].set_xlabel("input amplitude scale alpha")
    amp, gain = o["an"]["gain_pts"]; ok = (amp > 0.02) & np.isfinite(gain)
    ax[1, j].scatter(amp[ok], gain[ok], s=4, alpha=.4); ax[1, j].axhline(1, c="k", lw=.5); ax[1, j].set_ylim(0, 2); ax[1, j].set_xlabel("own amplitude (rel. to real)")
ax[0, 0].set_ylabel("output std / input std"); ax[1, 0].set_ylabel("gain to next chunk")
plt.tight_layout(); plt.savefig(f"{OUT}/c5_response.png", dpi=150); plt.show()
''')
code('''
# CELL 7 -- C: rescale baseline vs panda vs v1 / v2 (v1, v2 from results_confirm4 if present)
rows = []
for nm, o in R.items():
    for a, p in o["per"].items():
        rows.append(dict(system=nm, arm=a, std_med=float(np.median(p["std_ratio"])), psd=float(p["psd_hel2"].mean()), acf=float(p["acf_dist"].mean()),
                         w1=float(p["w1"].mean()), mse_all=float(p["mse_all"].mean())))
df = pd.DataFrame(rows); df.to_csv(f"{OUT}/c5_rescale.csv", index=False); pd.set_option("display.width", 200); print(df.round(3).to_string(index=False))
''')
md("""## Read-out rules (fixed in advance)
- **A**: error/real and the energy ratios roughly FLAT across bands => failure is about isotropic, the isotropic-Gaussian denoiser is a fair model. A clear tilt (for example energy ratio falling toward high bands, or error/real rising with band by an order of magnitude) => frequency-dependent noise or a low-pass degradation model is justified. Ignore bands with real energy below ~1e-4 of the total (greyed out automatically).
- **B**: response curve flat in alpha => no amplitude dependence at the one-step level; falling at small alpha => the model shrinks more when its input is small (state-dependent contraction, supports an amplitude anchor). The closed-loop gain scatter shows whether the per-step gain depends on the amplitude itself.
- **C**: if `rescale` reaches the PSD/ACF/W1 of v2 on `sine_noisy`, `ar2`, `ar1_slow`, the denoiser adds little there beyond amplitude. If it is far behind (or unstable), the learned shape matters. Rescale cannot restore spectral shape, so quasi_periodic and chaos are the interesting cases.
- Caveats: 8 series per type, one seed, Panda only, DCT bands of 16 coefficients each, band ratios are ratios of means (dominated by the high-energy chunks), v1/v2 numbers come from the earlier run.""")
nb.cells = C; nbf.write(nb, "confirm5.ipynb")
