# High-noise (wide) denoising test findings, 2026-11-23

Companion to claude/Curve-and-single-system-findings-2026-11-23.md and claude/Objective-swap-regression-findings-2026-11-23.md. Same net (0.25M), same v2 split, 4000 steps, EMA, seed 0, arms A1 (Bouali) and A3 (SprottH). A2 (Rabinovich) NOT tested with the wide schedule.

## Pre-stated readings (c13_wide.py header)
- H1 starvation is a limit if W1 or W2 lowers h32 all-level in-system true/shuf by >=0.10 AND true/surr by >=0.05 on >=2 of the 3 systems tested.
- H2 not a limit if within +-0.05 on all. H3 in between.
- Variants: W0 = standard lognormal(-1.2,1.2) re-run with the new eval code (control); W1 = lognormal(0,2); W2 = 25% of batch sigma ~ logU(3,50), rest standard.

## 1. Observation (h32, all levels, in-system, step 4000): CRPS true/surr | true/shuf
| Arm | single2 baseline | W0 control | W1 | W2 |
|---|---|---|---|---|
| A1 Bouali | 0.959 / 0.772 | 0.969 / 0.816 | 0.235 / 0.147 | 0.236 / 0.155 |
| A3 SprottH | 1.154 / 0.946 | 1.152 / 0.940 | 0.933 / 0.671 | 0.978 / 0.719 |

MAE-of-sample-mean, h32 (true/shuf, true/AR, true/hold): A1 W0 0.923, 1.116, 0.782; W1 0.212, 0.287, 0.201; W2 0.215, 0.286, 0.200; direct regression 0.094, 0.127, 0.089. A3 W0 0.994, 1.283, 0.871; W1 0.696, 1.013, 0.688; W2 0.720, 1.067, 0.725; direct regression 0.106, 0.153, 0.104.

## 2. Reading
- Control: W0 reproduces the old baseline on both arms (within 0.01-0.04), so the new eval code is not the source of the gain.
- H1 is met on the letter: both tested systems drop by >=0.10 (shuf) and >=0.05 (surr) under W1 and W2. Only two systems were tested, so "2 of 3" is 2 of 2.
- A1 effect is large (surr 0.96 -> 0.24); A3 effect is moderate (1.15 -> 0.93-0.98) and A3 W1/W2 stay near or above AR(16) on MAE-of-mean (1.01-1.07).
- W1 and W2 are indistinguishable.
- High-noise denoising still trails direct regression on MAE-of-mean (A1 0.21 vs 0.09; A3 0.70 vs 0.11), but metrics are not like-for-like (sample mean vs L1 point forecast).

## 3. Inference and confidence
- Medium confidence (A1): the standard EDM sigma schedule under-trains the high-noise region and the denoiser does not learn a context-dependent mean there; widening fixes much of it. Low-medium for A3.
- Not isolated: the gain could come from loss reweighting in general, not the high-noise tail specifically; no ablation separates them.
- Alternatives: (1) general loss-weighting effect; (2) A1-specific property (smooth, easy system); (3) regression stays better for a reason beyond schedule (point target vs sample mean readout).
- Not established: any result on Panda, on long-horizon statistics (D_stsp, D_H, kl_rg), on pooled training, on A2, with more seeds.

## 4. Next
1. A2 under W1 (and a second seed for A1/A3) to see whether the effect generalises across systems.
2. Check long-horizon behavior: does high-noise training keep the tail-statistics gain while keeping short-horizon skill?
3. Then the mean-plus-residual design with Panda as the mean (do-no-harm tolerance +3% MAE vs Panda, steps 1-32).

## 5. Follow-up batch (added 2026-11-23): A2 under W1, second seed for A1/A3
Observation (h32 all-level in-system, step 4000; CRPS true/surr | true/shuf; MAE-of-mean true/shuf, true/AR):
- A2 Rabinovich, W1 seed 0: 0.687 | 0.643; MAE 0.718, 0.972. Baseline (single2): 0.904 | 1.023.
- A3 SprottH, W1 seed 1: 0.949 | 0.655; MAE 0.688, 1.028. Seed 0: 0.933 | 0.671.
- A1 Bouali, W1 seed 1: 0.219 | 0.134; MAE 0.207, 0.282. Seed 0: 0.235 | 0.147.
Reading:
- H1 now met on 3 of 3 systems (drops >=0.10 shuf and >=0.05 surr on A1, A2, A3).
- Seed replication on A1 and A3 within ~0.02: the effect is not a seed fluke on those two.
- Effect size differs by system (A1 ~0.7, A2 ~0.2-0.4, A3 ~0.2); A2/A3 MAE-of-mean true/AR is ~1 (0.97-1.03), i.e. no clear gain over a linear AR(16) forecast on those.
Caveats: no W0 control for A2 (W0 reproduced the baseline on A1, A3 only); A2 has one seed; held-out ~24 series/system; 0.25M net; dev systems only; nothing yet on Panda or long-horizon statistics.
Confidence: medium-high that high-noise training raises context use at h32 on these 3 systems; low that it carries to Panda-level baselines or long-horizon statistics.
Next: test B (Panda forecast as the mean + high-noise horizon-dependent residual), do-no-harm tolerance +3% MAE vs Panda steps 1-32 on 12 dev systems, long-term D_stsp/D_H/kl_rg vs raw Panda then IAAFT.
