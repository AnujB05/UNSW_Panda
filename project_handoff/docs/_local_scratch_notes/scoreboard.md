# Scoreboard: our methods vs baselines on every metric so far (2026-11-19)
Lower is better everywhere except valid prediction time (VPT) and copy ratio (target >= 0.5). Medians over systems. Tables are on DIFFERENT system sets and metric subsets: do not compare numbers across tables. "-" = not measured. One seed throughout. Dev tables are design-time evidence; the test table is the only test-split evidence and predates the dev iterations.

## Table 1. Test split, confirm9 (v3-lite, validity-gated; n = valid systems per metric)
| Arm | kl_rg (n=24) | sig_mmd (n=10) | irrev (n=21) | dc_abs (n=28) |
|---|---|---|---|---|
| v2 (corrector, sigma0 = 12) | 3.100 | 0.326 | 0.879 | 6.585 |
| IAAFT (context) | 1.228 | 0.112 | 0.908 | 5.641 |
| AR(24) | 7.271 | 0.379 | 0.910 | 5.855 |
| kNN analog, channel-wise | 4.131 | 0.380 | 0.970 | 6.129 |
| parrot (copy; copy ratio 0) | 0.549 | ~0 | 0.079 | 0.409 |
Panda alone: collapses (std ratio about 0); v2 beats it on kl_rg on 24/24 systems and loses on dc_abs 0/24. psd_hel2, w1, acf: 0 valid systems (no discrimination). Pre-stated verdict NO-GO (confirm9).
Copy ratio (8 D=3 test systems): parrot 0.00, AR/IAAFT about 6, kNN 9.1, v2 11.2.

## Table 2. Short-horizon skill and stitching, test split, 8 D=3 systems (F2, exploratory arm v2_anneal)
| Arm | VPT (Lyapunov times) | first-chunk NRMSE | boundary jump (1 = none) |
|---|---|---|---|
| Panda | 0.398 | 0.718 | 1.098 |
| v1 | 0.199 | 0.726 | 1.297 |
| v2 | 0.018 | 1.436 | 1.239 |
| v2_anneal | 0.088 | 0.771 | 1.242 |
| parrot | 0.188 | 1.132 | 1.047 |
| AR | 0.035 | 1.179 | 1.030 |
| IAAFT | 0.000 | 1.439 | 1.575 |
| kNN (cw) | 0.000 | 1.378 | 1.341 |

## Table 3. Dev split, 10 systems (V3D/V3E/V3G), state-space KL and nonlinear metrics
| Arm | kl_rg | dc_abs | irrev | sig_mmd |
|---|---|---|---|---|
| v2 | 2.634 | 6.904 | 0.712 | 0.489 |
| v2 + post-hoc quantile map to context (V3E) | 1.717 | 6.668 | 0.721 | 0.433 |
| v2 + post-hoc map to real future (oracle) | 1.640 | 6.683 | 0.714 | 0.434 |
| v2 + in-loop calibration (V3G) | 1.738 | 6.665 | 0.723 | 0.439 |
| v2 + anneal + in-loop calibration (V3G) | 1.694 | 6.714 | 0.701 | 0.433 |
| A3 corrector v3 (context spectral features) | 3.298 | - | - | - |
| A3 with oracle g (V3D) | 3.216 | - | - | - |
| A3 with wrong g (V3D) | 4.550 | - | - | - |
| IAAFT | 0.875 | 5.672 | 0.746 | 0.072 |
| parrot (copy) | 0.303 | - | - | - |
| Panda alone | about 59 (median of the 7 of these 10 systems that appeared in logs) | - | - | - |
A3 vs v2 (clean dev_ambig, n=8 valid, V3C): kl_rg 0 wins / 4 losses / 4 ties; v3 vs wrong-g control 3 / 2 / 3.
First-chunk NRMSE (dev set of V3C, 9 systems): Panda 0.512, v2 1.437, v3 1.301, v3_anneal 0.563, v2_anneal 0.568, IAAFT 1.423, parrot 0.777.

## Not yet in any table
V3H (IAAFT projection of the calibrated corrector), V3I (accumulated pointwise error vs horizon), VPT and boundary jump on dev, seed replicates, DynaMix, regular and real strata for the calibrated variants, valid-subset sizes for sig_mmd and irrev on dev.
