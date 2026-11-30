# P0 results: standard metrics on dev systems (2026-11-20), two runs of 12 systems

Setup: confirm10.ipynb, protocol in claude/P0-standard-metrics-protocol-and-plan-2026-11-20.md. 512 context, 3584-step rollouts, one run per system, Panda/DynaMix/parrot deterministic, IAAFT 3 seeds. Run 1 and run 2 use DIFFERENT 12-system subsets (only AnishchenkoAstakhov, Bouali2, Chua are in both). Run 2 = the 10 systems with stored corrector rollouts (v2_ref, acal_ref) + ConsecutiveReactionCSTR + Lorenz96 (so corrector arms have n=10 there).

# RUN 2 (valid corrector arms; use this section first)

## P0a gate: PASS on all four metrics (floor vs controls, medians)
D_stsp floor 1.78, iaaft_real 7.26, gauss_cov 9.06 (11/12 resolve; fails only Bouali2, floor 8.80); D_H 0.021 / 0.002 / 0.722 (12/12); kl_rg 0.056 / 1.08 / 2.03 (11/12); cd_err 0.025 / 0.48 / 1.02 (11/12). Run 1's narrow failure was a property of that system sample (3 high-floor systems); Bouali2 is the only high-floor system in both. The floor-adjusted exploratory ranking equals the raw ranking (bar ranks identical), so the floor problem did not change any conclusion.

## Observations (medians over systems where the arm ran; corrector arms n=10, others n=12, so cross-n comparisons need the paired lines)
- D_stsp: iaaft 7.18, parrot 8.99, acal 8.88, dynamix 9.15, v2 10.86, knn 10.56, panda 11.69. kl_rg: parrot 0.345, iaaft 1.14, acal 1.69, v2 2.63, knn 4.39, dynamix 4.87, panda 59.7. D_H: parrot 0.049, iaaft 0.067, panda 0.219, dynamix 0.256, knn 0.298, acal 0.492, v2 0.497 (our corrector is the WORST arm, ~gauss_cov level 0.72). cd_err: parrot 0.067, iaaft 0.49, acal 0.63, dynamix 0.27, v2 1.16, panda 1.60.
- Corrector vs Panda (paired, n=10): D_stsp v2 wins 9/10 (CI [-2.06, -0.64]); kl_rg 10/10 (CI [-60, -41]); D_H 0/10 (worse, CI [+0.15, +0.36]); MASE10 0/10 (worse). acal vs panda D_stsp (from the per-system table) 9/10.
- Corrector vs IAAFT (D_stsp per-system table, 10 systems): acal beats iaaft on 1/10 (Bouali2, by 0.10, within noise); median acal minus iaaft about +1 nat. v2 is worse still. No arm of ours is below the oracle surrogate iaaft_real on any of the 10 systems.
- Beating the oracle surrogate (iaaft_real = IAAFT of the real continuation, the information-richest structure-free control): DynaMix on 3/12 (Chua 4.14 vs 8.29, Anishchenko 5.92 vs 6.81, CarrollRossler 9.22 vs 10.29), parrot on 4/12 (copying), corrector 0/10, iaaft-of-context at the level of iaaft_real (7.18 vs 7.26 median).
- DynaMix vs IAAFT: D_stsp IAAFT better (DynaMix wins 3/12, p=0.064, CI [+0.14, +3.31]); D_H, kl_rg IAAFT better (p=0.001); MASE10 DynaMix better (12/12). Run 1 showed a D_stsp tie; across both runs DynaMix does not beat IAAFT on state-space divergence; it is bimodal (good on Chua, Anishchenko; poor elsewhere, including all D=4/6 systems via the forced channel split).
- Panda: best at short horizon (nrmse128 0.514, vpt 28 steps vs 19 parrot, 10 dynamix) but MASE10 is not clearly best (Panda best on 6/12 here, 7/12 in run 1: E2 violated twice, about half); beaten by IAAFT/parrot on distribution metrics on 11-12/12 systems in both runs.
- Panda-corrector structure: no stored per-system D_stsp supports a gain over IAAFT; corrector-over-Panda gains are on state-space metrics only and cost spectrum (D_H) and short-horizon skill.

## Reading (confidence)
- Replicated across two partly independent samples: Panda raw is far from the bar on distribution metrics; IAAFT-of-context and parrot beat it. High confidence in the observation (two runs, 24 system-slots, p<0.01), medium for generality (dev systems, one seed).
- Our pooled corrector family beats raw Panda on D_stsp/kl_rg but is worse than IAAFT-of-context on D_stsp (about 9/10), D_H (all arms of ours worst), cd_err. Medium-high confidence for these 10 systems.
- The corrector's D_H of 0.49 is a new, diagnosable defect. Candidates, none tested: (1) broadband noise injected per chunk, (2) chunk-seam discontinuities contribute broadband power at the chunk rate, (3) the dominant frequency drifts or is lost after Panda collapses. Distinguishing test needs only stored rollouts: D_H by frequency band, with and without smoothing the 27 seams.
- No method here shows geometry beyond marginal+spectrum except DynaMix on a few systems; whether that is real structure or luck across 12 systems is not established.

## Caveats
Medians across arms with different n are not paired; use the paired lines. One run per system for deterministic arms; no seed variation for the corrector (never replicated). Dev systems only, 3584-step rollouts (not 10,000), 12 series per system or fewer. 24 unadjusted tests printed. Parrot is excluded from baseline wins under the earlier fixed rule (copy ratio >= 0.5; parrot is 0.000), so the bar for a method claim is IAAFT-of-context, not the rank-1 parrot the notebook prints.

# RUN 1 (first 12 systems; corrector arms invalid there except 3 systems)

## DATA-QUALITY NOTE (bug in the first readout, fixed in the notebook)
The first cell-7 readout imputed arms that were not run (v2_ref, acal_ref on 9 systems) with the worst value of the system, which made them equal Panda's D_stsp. Every acal_ref / v2_ref median and every "v2_ref vs panda" test in that output is INVALID. Valid corrector numbers existed only for AnishchenkoAstakhov, Bouali2, Chua (n=3).

## P0a gate: FAIL for D_stsp and kl_rg (9/12 resolve, needed >= 80%); PASS for D_H (12/12), cd_err (11/12)
Floor vs controls, medians: D_stsp 1.84 / 6.53 / 7.72; D_H 0.019 / 0.002 / 0.776; kl_rg 0.10 / 1.23 / 1.66; cd_err 0.029 / 0.60 / 0.89. Failures driven by 3 high-floor systems: Bouali2 (9.07 > gauss_cov 6.73), HyperXu (D=4, 12 bins), MultiChua. D_H cannot see nonlinear structure (iaaft_real 0.002 < floor 0.019).

## Observations
- Panda raw worst or near worst on distribution metrics (D_stsp 11.76, kl_rg 62.7, std ratio 0.023) and best at short horizon (nrmse128 0.59). IAAFT beat Panda on D_stsp, D_H, kl_rg 12/12; parrot 11/12, 11/12, 12/12.
- DynaMix vs IAAFT: D_stsp tie (7.36 vs 7.03, CI [-1.3, +2.9]); IAAFT better on D_H, kl_rg; DynaMix better on MASE10. Bimodal on D_stsp.
- Parrot best on D_H, kl_rg, cd_err; 4th of 5 on D_stsp (512-step context does not cover the support); copy ratio 0.000.
- E1 held; E2 violated narrowly (7/12 = 58% vs 60%).

## Not established
Whether D_stsp / kl_rg are unusable (run 2 passes the gate on a different sample). Parrot's advantage as metric gaming vs real property (the metrics do not penalise copying). 10,000-step rollouts, other seeds, the test split.
