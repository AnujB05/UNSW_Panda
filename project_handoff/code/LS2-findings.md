# LS2 findings: proper-scoring-rule corrector D, six loss arms (2026-11-27). One seed, dev data, CPU scale
Pre-registration: Loss-comparison-LS2-proper-scores-preregistration + S0/A1 + A2 + A3. Arms D1 pointwise L1; D2 patch energy (scales 1/16/64/256); D3 CRPS + full-path energy; D4 CRPS + kernel; D5 CRPS + kernel + variogram; D6 hand-set statistics (deterministic). Net 0.69M params, 4000-step cap (A3), K=8 draws in training, K=16 at eval. Ratios to B (steps 1-384 are B's own; only h720 changes); spread is the absolute ratio to truth (ideal 1). Eval: C = 42 chaotic dev systems; E = ETT x4; W = weather (E/W eval windows are the standard final segments, NOT clean held-out, see A2).

## Observations
Single draw (distribution readout):
| type | arm | mae720 | psd | marg | spread | p_inc | p_abs | CRPS sc | vario sc |
|---|---|---|---|---|---|---|---|---|---|
| C | D1 | 1.005 | 1.00 | 1.11 | 0.28 | 1.07 | 0.82 | 0.99 | 1.10 |
| C | D2 | 1.341 | 0.95 | 1.00 | 1.02 | 1.00 | 0.85 | 0.73 | 0.50 |
| C | D3 | 1.337 | 0.96 | 1.08 | 1.03 | 0.93 | 1.16 | 0.73 | 0.58 |
| C | D4 | 1.302 | 1.01 | 1.04 | 0.92 | 0.92 | 1.01 | 0.73 | 0.56 |
| C | D5 | 1.325 | 0.97 | 0.98 | 0.94 | 0.81 | 0.76 | 0.74 | 0.47 |
| C | D6 | 1.123 | 0.77 | 0.80 | 0.70 | 0.75 | 0.75 | 1.19 | 0.82 |
| C | P1_ctx | 1.130 | 0.60 | 0.19 | 0.98 | 0.48 | 0.45 | 1.25 | 0.82 |
| E | D1 | 0.957 | 1.07 | 0.95 | 0.52 | 1.10 | 0.99 | 0.93 | 1.04 |
| E | D2 | 1.181 | 0.51 | 1.09 | 1.25 | 0.89 | 0.81 | 0.70 | 0.85 |
| E | D3 | 1.189 | 0.51 | 1.09 | 1.27 | 1.01 | 1.02 | 0.70 | 0.86 |
| E | D4 | 1.174 | 0.40 | 1.12 | 1.14 | 0.81 | 0.82 | 0.69 | 0.85 |
| E | D5 | 1.142 | 0.41 | 1.09 | 1.06 | 0.73 | 0.72 | 0.71 | 0.80 |
| E | D6 | 1.053 | 0.47 | 0.96 | 0.94 | 0.72 | 0.87 | 1.09 | 1.14 |
| E | P1_ctx | 1.043 | 0.27 | 0.80 | 1.12 | 0.52 | 0.66 | 1.08 | 1.26 |
| W | D1 | 0.947 | 1.01 | 0.92 | 0.66 | 0.99 | 1.05 | 0.91 | 1.10 |
| W | D2 | 1.153 | 1.38 | 1.12 | 1.57 | 2.56 | 1.01 | 0.71 | 0.98 |
| W | D3 | 1.197 | 1.39 | 1.19 | 1.72 | 1.83 | 0.91 | 0.71 | 1.00 |
| W | D4 | 1.189 | 1.04 | 1.18 | 1.51 | 1.67 | 0.83 | 0.70 | 0.93 |
| W | D5 | 1.124 | 1.01 | 1.16 | 1.19 | 1.23 | 0.87 | 0.71 | 0.75 |
| W | D6 | 1.069 | 0.73 | 1.07 | 1.02 | 1.02 | 0.89 | 1.06 | 1.09 |
| W | P1_ctx | 1.027 | 0.90 | 0.84 | 1.42 | 1.14 | 0.69 | 1.05 | 1.16 |
Median of 16 draws (MAE readout), h720 ratio to B [95% CI]: C: D1 1.005 [0.99,1.03], D2 1.047, D3 1.042, D4 1.045, D5 1.057 [1.04,1.09], D6 1.123 (deterministic). E: D1 0.957 [0.94,0.98], D2 0.980, D3 0.978, D4 0.974, D5 0.981, D6 1.053. W: D1 0.947 [0.94,0.96], D2 0.987, D3 0.988, D4 0.982, D5 0.970 [0.95,0.99], D6 1.069.
Reference rows reproduce the earlier L1/NC1 numbers (P1_ctx C 1.13/0.19/0.60, E 1.04/0.27/0.80, W 1.03/0.84/0.90 with spread 1.42), a pipeline sanity check.
Stop-loss best steps: D1 1750, D2 1250, D3 1750, D4 2000, D5 2750, D6 4000 (the cap; its stop loss was still falling). Train/stop gaps small (3-7%) for D2-D5.

## Pre-registered readings
- LS-DIST: C no arm (best marg D6 0.80, D5 0.98; needs <= 0.40). E: D6 only (psd 0.47, marg 0.96). W: none.
- LS-MAE: median readout meets it for D1-D5 on all types; D6 fails on E (1.053) and W (1.069), and on C only because C allows 1.15.
- LS-VS-PROJ: WORSE than P1_ctx for every arm on every type.
- LS-PASS: none. LS-PARTIAL: none (no arm meets DIST+MAE on >= 2 types). LS-NULL: HOLDS (no learned arm TIE with projection on >= 2 types).
- LS-FAMILY: TIE (D5 not >= D6 on probes; counts of types meeting DIST+MAE are 0 for D2-D6). JOINT-WINS not met.
- LS-ENERGY-WEAK: HOLDS (D4 beats D3 on P-ABS by 14% on C and 19% on E).
- LS-STATTERM-NEEDED: HOLDS (D6 beats D1 on marg 28% on C; on psd 23% C, 56% E, 28% W).
- LS-GOODHART: not met (D6 is also better than D5 on the clean probes on C; D5 better on P-ABS on E only).
- LS-COLLAPSE: no (diversity 1.09-1.39 on C and E).
- LS-MAE-COST: single-draw / median h720 = 1.28 (C, D2), 1.16 (E, D5), 1.16 (W, D5): prior (>= 1.10 on E, W) holds.
- LS-MULTISCALE (needs D2 vs the scale-1-only arm): not run (the LS_E1 ablation was dropped in LS2).
- LS-NOTPROJ, LS-CONTEXT, LS-DATA: not run / only partly assessable (D6 hit the cap while still improving).
Priors vs outcome: LS-PASS 20% (no), LS-NULL 30% (yes), LS-ENERGY-WEAK 45% (yes), STATTERM 75% (yes), GOODHART 25% (no).

## Inference (separated from observation)
1. Proper scores and our distribution metrics disagree. D2-D5 are far better than projection by CRPS/energy/kernel/variogram scores (0.70-0.74 vs 1.05-1.25 of B) while projection is far better by marg/psd/spread of a single trajectory. A proper score rewards a calibrated ensemble, a distance to the true tail rewards a realistic single trajectory; the two targets are not the same. This is established arithmetic of the metrics, not a statement about quality. Confidence: high that they diverge; medium that this is the main reason projection looks better on marg.
2. D1's pointwise stage gives the best non-chaotic MAE (E 0.957, W 0.947), better than any stochastic median (0.97-0.99), and the stochastic arms' median does not reach it. Possible explanations: median-of-16 is a noisier estimate than a trained point forecast; the sampling objective spends capacity on spread; D1's gain may partly be B's in-sample optimism (B-shift rule triggered on E) or adaptive overfit of the eval windows. Confidence: low-medium.
3. The variogram term helps dependence structure: D5 beats D4 on both clean probes by 10-25% on C and on p_inc on E and W; this is consistent with S0 (the variogram score was the one that separated the surrogate pairs). One seed; D5 also had the longest stop-loss trajectory. Confidence: medium-low.
4. No loss family brings a learned D near projection on marginal/spectrum. Competing explanations: (a) inductive bias: projection implements sort/rank-remap and spectrum imposition exactly, which a 0.69M transformer trained 4000 steps may not learn (D6, trained directly on these statistics, reaches only marg 0.80 on C, and was still improving at the cap); (b) data/capacity: ~12000 overlapping windows and CPU-scale size; (c) the stationarity prior in projection is simply a very strong correct prior on these data. Small train/stop gaps (3-7%) in D2-D5 argue against plain overfitting. Confidence: medium that the loss family is not the bottleneck; low on which of (a)-(c).
5. Spread is restored by noise (C single 0.92-1.03) but marg stays ~1.0 x B: the variance is right while the value distribution/level is not. Hypothesis, not tested.

## Caveats
One seed; CPU-scale reduction (A1, A3: 0.69M params, 4000 steps, 12000 windows); D6 still improving at the cap (its result is a lower bound); E/W eval windows are not clean held-out and B-shift rule triggered on E (0.89), so a cross-fitted B is required before any claim an arm beats projection (moot here: none does); diversity numbers on W are outliers from near-constant series; no leave-type-out or non-stationary tests; the LS_E1 and context ablations were not run.

## What this does and does not say
It does not show that a learned corrector cannot match projection, nor that the proper-score loss is wrong. It shows that at this scale, with these losses, a learned D (a) gives well-calibrated ensembles and small median MAE gains on non-chaotic series, (b) does not reach projection's single-trajectory distribution, and (c) is not clearly helped by choosing among energy/kernel/variogram, with the variogram term the one that adds dependence structure.
