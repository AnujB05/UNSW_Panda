# Denoiser on chaotic (T1 dev, 42 systems, 504 windows): findings - 2026-11-26

Design/readings: Unified-regression-plus-denoiser-design-and-readout-rules-2026-11-26 (incl. implementation addendum). Script dn_chaos.py; rows results_confirm13/dn_chaos/dn_rows.csv. B = RP_S_C seed 0. 2 D seeds. Ratios to B, series-level geometric mean; CI = 2000-resample bootstrap. Roles/hyperparameters were fixed before any number and not tuned.

| arm (single-sample unless _med) | h96 | h192 | h336 | h720 | psd [CI] | marg [CI] | spread (truth 1) | vpt |
|---|---|---|---|---|---|---|---|---|
| B | 1 | 1 | 1 | 1 | 1 | 1 | 0.36 | 140 |
| residual bootstrap | 2.67 | 2.26 | 2.04 | 1.76 | 0.98 [0.79,1.19] | 1.05 [0.91,1.21] | 0.97 | 16 |
| hand-off B 384 + IAAFT | 1.00 | 1.00 | 1.00 | 1.29 | 0.62 [0.46,0.83] | 0.23 [0.20,0.27] | 0.98 | 120 |
| D_RF s0/s1 | 1.09/1.10 | 1.07 | 1.05 | 1.03 | 0.97 [0.85,1.09] | 0.99-1.00 [0.94,1.03] | 0.37 | 127-129 |
| D_A0 s0/s1 | 1.76/1.75 | 1.57 | 1.46 | 1.30 | 0.87 [0.72,1.03] | 0.98 [0.88,1.10] | 0.47 | 28 |
| D_A s0/s1 | 4.12/4.09 | 3.3 | 3.0 | 2.75 | 0.91 [0.7,1.14] | 3.1-3.2 [2.7,3.7] | 1.12 | 1 |
| D_A unconditioned s0/s1 | 4.33/4.31 | 3.4 | 3.1 | 2.87 | 0.91 | 3.3-3.35 | 1.13 | 1 |
| _med trajectories: D_RF 1.04/1.02/1.01/0.99; D_A0 1.27/1.23/1.21/1.14 (marg 1.27); D_A 3.3/2.6/2.2/1.9 (marg 1.8-1.9) | | | | | | | | |

## Observations
- Seeds agree closely for every arm (D_A0 almost identical across seeds): seed noise is not the story.
- DN2 (psd <= 0.8 x B AND marg <= 0.8 x B, spread in [0.6,1.6]): no D arm passes. Best D psd is 0.87 (A0, CI includes 1) with marg 0.98. Only the hand-off (control) clearly moves psd (0.62) and marg (0.23).
- D_RF is a null: distribution unchanged, MAE +3 to +10% (single sample), ~0 to +4% for the median trajectory.
- D_A (noise start) restores spread (1.12) but the marginal distance is 3x B's and MAE is 3-4x B: the samples are wrong, not just noisy. vpt ~1.
- D_A0 moves psd slightly (CI includes 1) at +30-76% MAE.
- DN5: D_A / D_Aunc at h96 = 0.95 [0.94,0.96] in both seeds: conditioning on B's forecast gives a real but small gain (about 5%); misses the 0.97 target only on the stated side of the CI? it passes the pre-registered 0.97 threshold, but both arms are 3-4x worse than B, so it says little.
- DN3 fails for A, A0 (>3% at h96); RF fails at h96 (1.09-1.10) single-sample. DN4: no D arm beats the hand-off on distribution.
- DN1 (B do-no-harm) holds at h336/h720; h96 was 1.03-1.04 (borderline, as before).

## Reading
None of A, A0, RF passes DN2-DN4 on the chaotic type. This is a result about THIS denoiser (chunk-level, 6000 in-sample-conditioned training chunks, untuned sampler settings), not about denoising in general.

## Why not stronger conclusions (alternatives; none tested)
1. D overfit: train loss ~0.5 vs held-out ~0.63 flat from step 3000 (6000 triples from 2000 windows). Medium confidence this limits sample quality.
2. Compounding: single samples chained over 6 chunks; first-chunk sample quality was not measured separately.
3. Chunk formulation: 128 steps may be the wrong unit for attractor-level statistics; a block-level model might behave differently.
4. B-conditioning in training used in-sample B forecasts (small correction, so likely minor); conditioning gain is only ~5%.
5. Sampler hyperparameters (sigma_max 6, 8/6/2 steps) fixed in advance: not tuned, so a better setting could change A0/RF.
Not established: whether any D would beat the hand-off; the hand-off alone already gives spread 0.98 and marg 0.23 x B at +29% h720 MAE.

## Not done
First-chunk (non-chained) sample-quality test; more training data / longer block / closed-loop training; non-chaotic type; chaotic ridge/blend controls.
