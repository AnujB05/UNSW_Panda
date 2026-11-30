# Denoiser bottleneck diagnostics P1-P3 findings (2026-11-26)

Pre-registration: Denoiser-bottleneck-diagnostics-and-D3-preregistration-2026-11-26. Script dn_diag.py, rows results_confirm13/dn_diag/diag_rows.csv. D1 seeds 0,1; chaotic dev; no training.

## P2 - loss by noise level (normalised EDM loss; D1 vs Wiener-only = network output zeroed)
| sigma bin | held-out Wiener | held-out D1 (s0/s1) | held-out improvement | train improvement |
|---|---|---|---|---|
| 0.02-0.1 | 0.965 | 0.652/0.648 | +32% | +33% |
| 0.1-0.3 | 0.806 | 0.556/0.554 | +31% | +53% |
| 0.3-1 | 0.675 | 0.619/0.610 | +8% to +10% | +61% |
| 1-3 | 0.672 | 0.744/0.740 | -10% to -11% | +60% |
| 3-10 | 0.677 | 0.755/0.760 | -12% | +55% |
Observation: at sigma >= 1 D1 is WORSE than a diagonal-Gaussian denoiser on held-out chunks while 55-60% better on its own training chunks: strong overfitting exactly in the high-noise regime that noise-start sampling (sigma 6) uses. Low-noise bins (sigma < 0.3) generalise (+31-33%), but there the noisy input already contains the answer, so this says little about generating chunks. Reading: H3/overfit supported; high-noise denoising is not learned in a way that generalises.

## P1 - Wiener-only sampler (teacher-forced chunks 3-6, mean over systems)
| arm | marg | MAE | spread |
|---|---|---|---|
| D1_A s0/s1 | 0.875/0.859 | 1.25 | 1.18 |
| Wiener-only A | 0.957/0.943 | 1.40 | 1.27 |
| D1_A0 | 0.30 | 0.58 | 0.99 |
| Wiener-only A0 | 0.307 | 0.625 | 1.03 |
| D1_RF | 0.262 | 0.419 | 0.83 |
Reading: D1_A is within ~9% of the Wiener-only sampler on marg and ~10.5% on MAE: borderline P1-EMPTY (the pre-registered rule said within 10% on both; MAE misses by 0.5 point). D1_A improves only slightly on a Gaussian-prior sampler. A0 is also close to Wiener-only A0 (the anchor to B does most of the work).

## P3 - continuity (|first chunk step - last context value|, step roughness), chunks 1 / 3
| arm | first-step offset | roughness |
|---|---|---|
| truth | 0.248 / 0.197 | 0.215 |
| B | 0.256 / 0.212 | 0.174 |
| D1_RF | 0.277 / 0.231 | 0.199 |
| D1_A0 | 0.485 / 0.447 | 0.249 |
| D1_A | 0.751 / 0.736 | 0.296 |
| Wiener-only A | 1.079 / 1.067 | 0.392 |
Reading: P3-UNANCHORED holds for D1_A (3.0x and 3.7x truth's offset); A0 about 2x; RF anchored (1.1x). Noise-start samples do not begin near the current state.

## Interpretation (hypotheses; not causal evidence)
H1 (learned little beyond Gaussian prior): partly supported at high noise (P1 borderline, P2 negative improvement).
H3 (noise range) refined: the problem is overfitting at sigma >= 1 more than a missing training range; not tested whether more data fixes it.
H4 (unanchored): supported for A and A0.
H2 (low-sigma roles cannot add variance): consistent (RF/A0 stay close to B and to the Wiener-only variants) but not directly isolated.
Alternatives not excluded: architecture (MLP on DCT) cannot represent attractor structure at any data size; chunk formulation.
Consequence: D3 (36000 real chunks, known prefix + inpainting) targets exactly data scale (P2) and anchoring (P3). Priors stated before these results are in the pre-registration.
