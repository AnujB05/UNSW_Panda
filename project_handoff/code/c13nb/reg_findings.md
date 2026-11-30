# Objective swap (direct regression) findings, 2026-11-23

Companion to claude/Curve-and-single-system-findings-2026-11-23.md (section numbers refer to that doc).

## 7. Objective swap: direct regression (added 2026-11-23, one seed)
Setup: same net (0.25M), same v2 split, L1 loss on next-patch point forecast, 4000 steps, EMA weights. Readout is MAE of the point forecast (not CRPS), so NOT directly comparable to sections 1b. Baselines: shuffled context, recursive ridge-AR(16), hold-last, analog-oracle mean.

### 7a. Observation (h32, all-level in-system, step 4000; ratios MAE(true)/MAE(baseline), below 1 = corrector better)
- A1 Bouali: shuf 0.094, AR 0.127, hold 0.089, oracle 2.164.
- A2 Rabinovich: shuf 0.262, AR 0.395, hold 0.345, oracle 0.677.
- A3 SprottH: shuf 0.106, AR 0.153, hold 0.104, oracle 0.828. Per level for AR: 0.110 / 0.095 / 0.719 (levels 1/3/9).
- P3 pooled, per system: Bouali 0.238 / 0.318 / 0.222 / 5.396; Rabinovich 0.310 / 0.437 / 0.381 / 0.748; SprottH 0.320 / 0.408 / 0.277 / 2.203.
- h128 (A1, A3 only so far): A1 0.114 / 0.160 / 0.123 / 0.888; A3 0.506 / 0.618 / 0.451 / 0.938.
- Step 2000 -> 4000 gains are small for A2 (shuf 0.277 -> 0.262), larger for A1/A3.

### 7b. Pre-stated readings
- O1 MET on the letter: true/shuf <= 0.85 and true/AR <= 0.95 on 3 of 3 systems (A1, A2, A3). O2 not met. 
- O4: gap to the analog oracle is mixed: the corrector is better than the oracle mean on Rabinovich/SprottH at h32 (0.68/0.83) and worse on Bouali (2.16); the oracle is a crude proxy, so this says little about headroom.

### 7c. Inference and confidence
- Inference: with a regression objective the same net uses the context far more than with denoising (true/shuf 0.09-0.26 vs 0.77-1.02 in 1b), on every system. Medium confidence that the denoising objective/readout is part of why the denoising arms looked null; low confidence that this is "objective only".
- Alternatives: (1) the metrics differ (MAE of a point forecast vs CRPS of samples), so the ratios are not comparable; (2) shuffled context is anchored to the wrong last value and hold-last/AR(16) are weak at h32 on smooth chaotic data, so ratios of ~0.1 mostly show the net learned persistence-plus-dynamics, not strong skill; (3) high-noise starvation in the EDM sigma schedule (tested by W0/W1/W2, not yet read).
- Not established: any comparison against Panda or IAAFT-level baselines; that regression keeps the long-horizon statistics (not evaluated); one seed; ~24 held-out series per system.

### 7d. Next
W0 (standard denoise, MAE-of-sample-mean readout) vs W1/W2 (wider noise) will give the like-for-like comparison; W1 and W2 launched 2026-11-23 ~03:15Z, W0 after.
