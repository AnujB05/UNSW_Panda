# P1 diagnostics on cached rollouts (confirm10 cells 8-10), 2026-11-20

Setup: the 12 dev systems of P0 run 2 (corrector arms acal_ref / v2_ref on 10 of them), 512 context, 3584-step rollouts, one run. Readings were fixed in the notebook's markdown cell before the run. Details of P0: claude/P0-results-findings-2026-11-20.md.

## A. Why is our corrector's D_H so bad (acal 0.492, v2 0.497; panda 0.219, iaaft 0.067, parrot 0.049)?
Observed (medians over systems):
- Seams are not the cause: smoothing the 27 chunk seams leaves D_H unchanged (0.492 -> 0.492; same operation on the truth 0.011); jump ratio at seams 1.155 vs truth 0.998 vs iaaft 1.177. A2 NOT supported.
- D_H^2 is spread over bands, not concentrated at high frequency: share of D_H^2 in B0 (period > 179) 0.18, B1 (36-179) 0.22, B2 (9-36) 0.41, B3 (< 9) 0.26. A1 (pre-stated: B3 share >= 0.40 and B3 power ratio >= 2x) is NOT supported on the share criterion, although the B3 power-share ratio is 91x (iaaft 3.7x, dynamix 4.6x, panda 1.08x).
- Excess very-low-frequency power: B0 power-share ratio 52x for acal, 63x for v2 (iaaft 1.4x, dynamix 1.3x, panda 1.9x).
- Spectral peak (smoothed argmax) is more than 20 bins from the true peak in the median series of every system for acal and v2 (rate 1.00) vs iaaft 0.00, panda 0.00, parrot 0.00, dynamix 0.5. A3 SUPPORTED as pre-stated.
Inference (not tested): the peak mismatch is confounded with excess low-frequency power (an argmax can be captured by a drift component), so "dominant frequency lost" and "slow wander dominates the spectrum" cannot be separated by this table. One hypothesis consistent with earlier results (V3Q-V3S: history unused in low bands; chunks anchored at the last value): the corrector's level performs a random walk across chunks. Alternatives: (a) slow amplitude/mean drift unrelated to anchoring; (b) a wrong characteristic frequency from the pooled prior; (c) rare divergences inflating the median ratios (ratios of tiny denominators are not robust). Medium-low confidence.
Test not yet run: chunk-mean random-walk diagnostics and D_H/D_stsp after removing slow wander (same operation on the truth).
Note: ratios of band power shares use denominators that are tiny for smooth flows (high band); read them as ordering, not as magnitudes.

## B. Why was Panda not clearly best at MASE10 (E2)?
Observed: Panda's first-step offset 0.93 vs truth's own 0.82, dynamix 0.48, parrot 1.16: Panda is anchored. B1 (anchoring) NOT supported. Share of systems where Panda has the lowest MASE_h among {panda, dynamix, parrot, hold}: h1 0.33, h2 0.17, h5 0.25, h10 0.42, h20 0.58, h50 0.58, h128 0.67. B2 (>= 0.6 at both h=20 and h=50, below 0.6 at h<=10) is NOT supported by 0.02 as pre-stated, but the monotone rise is the pattern. By median, DynaMix has the lowest MASE at h=2 and 5 (0.34, 0.35 vs panda 0.44), Panda at h1 (0.36) and from h10 on (h20 0.71 vs parrot 0.88, dynamix 1.38; h128 1.09 vs parrot 1.31). Reading: Panda's per-system advantage is at 20-128 steps, not 1-10; E2's miss was a horizon mis-specification, not an estimator fault. Medium-high confidence (12 systems, one run). Our corrector acal: MASE_h 0.8 / 1.4 / 1.7 at h = 1 / 20 / 128; v2 about iaaft-like beyond h5.

## C. Panda prefix + IAAFT tail hybrids (k chunks of Panda, tail from the cached IAAFT rollout, no splice smoothing)
Medians over 12 systems:
| arm | D_stsp | D_H | kl_rg | cd_err | MASE10 | nrmse128 | nrmse512 | vpt |
| panda | 11.69 | 0.219 | 59.7 | 1.60 | 0.484 | 0.514 | 0.844 | 28.25 |
| iaaft | 7.18 | 0.067 | 1.14 | 0.49 | 6.25 | 1.39 | 1.41 | 0 |
| h1_iaaft | 6.95 | 0.067 | 1.14 | 0.50 | 0.511 | 0.514 | 1.27 | 28.25 |
| h2_iaaft | 7.03 | 0.067 | 1.15 | 0.50 | 0.511 | 0.514 | 1.14 | 28.25 |
| h4_iaaft | 7.13 | 0.065 | 1.13 | 0.49 | 0.511 | 0.514 | 0.844 | 28.25 |
| h1_parrot | 8.52 | 0.048 | 0.35 | 0.07 | 0.511 | 0.514 | 1.07 | 28.25 |
- C1 PASS for k=1, 2, 4 under the pre-stated rule; C2 (prefix cost > 1 nat) NOT supported (+0.19 nat).
- Hybrids beat Panda on D_stsp 11-12/12 (median diff about -4 nat), D_H 12/12, kl_rg 12/12, cd_err 11/12. Versus IAAFT they tie on D_H, kl_rg, cd_err and are 0.03-0.18 nat lower on D_stsp (10/12 wins for k=1) which is within IAAFT seed-to-seed spread (up to about 0.4 nat on single systems, e.g. MultiChua 8.41-8.82).
- Important by-construction facts: hybrids equal Panda for t < 128k, so nrmse128, MASE10, vpt (28.25) and for k=4 nrmse512 are Panda's by definition; kl_rg and cd_err use only the last 2048 steps, which are surrogate content, so their tie with IAAFT is by construction, not evidence. D_stsp and D_H (full 3584 steps) are the only distribution metrics that see the prefix.
- Splice jump at the Panda/surrogate join is 4.7-6.2 times the typical step (2.4 for the parrot tail): stitched trajectory, not a smooth one; one step out of 3584, no visible effect on the metrics here.
- h1_parrot is a copy arm (copy ratio 0.000); it reports the parrot-tail metrics, not a generator result.

## Consequence (observed comparison; paired test not run, different n)
h4_iaaft, a no-training baseline, matches Panda on every pointwise metric to 512 steps and matches IAAFT on every distribution metric. Compared with our corrector acal on the 10 shared systems by medians (acal D_stsp 8.88, D_H 0.49, kl_rg 1.69, cd_err 0.63, nrmse128 0.58, nrmse512 1.20, vpt 10.8 vs hybrid 7.13 / 0.065 / 1.13 / 0.49 / 0.514 / 0.844 / 28.25) the hybrid is better on all of them. Medium-high confidence that the current corrector is Pareto-dominated by the free hybrid on these dev systems; a paired per-system test is needed before it goes in a paper. Any trained method must beat the hybrid (h1..h4 plus gating), not Panda, and not IAAFT alone.

## Not established
Why the corrector's spectrum is wrong (A: untested mechanisms). Whether the hybrid's D_stsp edge over IAAFT is real (within seed noise). Skill beyond 512 steps (not measured). Anything on 10,000-step rollouts, other seeds, the test split, non-chaotic or real series.
