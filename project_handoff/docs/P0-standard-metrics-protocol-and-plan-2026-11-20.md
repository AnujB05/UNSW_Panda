# P0: standard-metric protocol and baselines, plus the staged plan (2026-11-20)

Status: confirm10.ipynb written and dry-run on a toy Lorenz system (stub Panda, random-weight DynaMix; numbers meaningless). No real result yet.

## Why
V3W showed dc_abs saturates and is amplitude sensitive; kl_rg is not numerically comparable to published numbers. A paper has to be judged on field metrics, computed by one shared implementation for every arm.

## Compute (measured 2026-11-20, user's CPU)
Real Panda: about 83 ms per D=3 window, linear in n from 16 to 1024. 20k windows about 0.5 h, 100k about 2.3 h. Assumes linear in channels (only D=3 tested) and excludes Panda forecasts from generated contexts (needed only if the corrector is put in the loop, stage P3). The first timing run printed 0.0 s because it hit the stub or an instant path; the corrected run is the valid one.

## Metrics (primary, field protocol)
- DynaMix authors' code, loaded from their repo (DurstewitzLab/DynaMix-python, src/dynamix/metrics/metrics.py): D_stsp (KL true||gen, binned, Laplace smoothing 1e-5, 30 bins/dim for D<=3), D_H (Hellinger of Gaussian-smoothed power spectra, sigma=20), MASE over 10 steps.
- Paper protocol (arXiv 2505.13192): T=10,000-step rollouts, contexts 512 to 4000, m=30 bins (3D), m=5 for 6-D Lorenz-96, m=20 for empirical series. Epsilon/empty-bin handling not stated in the paper text; the repo code uses Laplace alpha=1e-5.
- Panda-style: GMM-KL (kl_rg, our implementation), correlation dimension error (our Grassberger-Procaccia), max-Lyapunov error (our Rosenstein), NRMSE/MAE/sMAPE at 128/256/512, valid prediction time (ours: first step with RMS error above 0.5 sd).
- Secondary, never used to pick winners: dc_abs, irrev, sig_mmd, copy, std ratio.
- Deviations: 3584-step rollouts (28 chunks, 512 context), D_stsp/D_H on the full 3584 steps; D_H smoothing is in bin units so its scale differs from published; D=4 uses 12 bins (our choice). Compare arms to each other, not to published numbers.
- Quirk kept for fidelity: the authors' histogram drops points in the lowest bin of each dimension (coordinates > 0).

## Pre-stated readings
- P0a: controls floor (other real trajectory), iaaft_real, gauss_cov. A metric resolves on a system if gauss_cov >= 2x floor. PASS if D_stsp, D_H, kl_rg, cd_err each resolve on >= 80% of systems; failing metrics are dropped.
- P0b expectations: E1 iaaft beats panda on kl_rg and D_stsp in >= 70% of systems; E2 panda has best MASE10 on >= 60% of systems. Violation means check estimators first.
- Bar for later stages: best non-control baseline by median rank over D_stsp, D_H, kl_rg; differences below the floor noise are ties.

## DynaMix handling
Weights: huggingface.co/DurstewitzLab/dynamix, loaded by name `dynamix-3d-alrnn-v1.0` (3-D model). Defaults of the authors' DSR example: standardize=True, pos_embedding; zero_embedding for D=2; for D>3 the forecaster splits channels into separate 1-D series itself (their warning: possible degradation). Untuned; we state this. Not verified: whether the weights load on the user's machine (the sandbox cannot reach Hugging Face).

## Staged plan (gates pre-stated; if P1 or P2 fails the paper is the diagnostic one)
P0 (about 1 wk) metrics and baselines. P1 (about 1 wk) no-training diagnostics: Panda residual structure, PIT calibration, stochastic-Panda baseline. P2 (about 2 wk) Panda-conditioned residual diffusion with whitened noise on a mixed chaotic+regular bank; must beat the P0 bar and stochastic-Panda on D_stsp/kl across >= 3 seeds without worse NRMSE than Panda. P3 (1-2 wk) rollout-level MMD/calibration objective only if miscalibrated. P4 (1-2 wk) non-chaotic harness. P5 (about 1 wk) test split once, writing.
Confidence that the redesign beats IAAFT-class baselines on standard metrics: medium-low. Theory gives bounds, preconditions and falsifiers, not guarantees.
Open: Toan's accumulated-error definition (parked by user).
