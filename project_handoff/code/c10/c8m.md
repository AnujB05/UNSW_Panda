# P1: three cheap diagnostics (dev systems, cached rollouts; fixed before any result)

**Cell 8** caches the full 3584-step rollouts per system (panda, parrot, iaaft seed 0, dynamix, hold = repeat last context value; plus the stored `acal_ref`/`v2_ref` rollouts where they exist). Panda is the slow part (guess: about 30 s per system on CPU). **Cell 9** is analysis only (no model calls). **Cell 10** evaluates Panda-prefix hybrids with the shared estimators from cell 5.

**Cell 9, part A: why is our corrector's D_H (0.49) the worst of all arms?** D_H^2 = 0.5 * sum((sqrt p - sqrt q)^2) over the smoothed, normalised spectra, so it splits exactly by frequency band: B0 period > 179 steps, B1 36-179, B2 9-36, B3 < 9. Hypotheses: A1 broadband noise injected per chunk; A2 chunk-seam discontinuities (27 seams at multiples of 128; control = the same seam-smoothing applied to the TRUE series); A3 dominant frequency lost or drifted.
- A1 supported if, for `acal_ref` (medians over systems): B3 holds >= 40% of its D_H^2 AND its B3 power share is >= 2x the truth's.
- A2 supported if D_H after smoothing the seams is <= 0.8 x the original AND the operation's own effect on the truth (D_H of smoothed truth vs truth) is <= 0.02.
- A3 supported if the spectral peak (smoothed) is more than 20 bins from the true peak in >= 50% of series for `acal_ref` while iaaft's rate is <= 20%.
- None supported: unexplained, next step is a per-system look. More than one can hold. These thresholds are my choice, not derived.

**Cell 9, part B: why is Panda not clearly best at MASE10?** MASE_h = mean |gen - true| over the first h steps / mean |one-step change of the truth| (the authors' formula, h in 1, 2, 5, 10, 20, 50, 128). Reference arm `hold` = last context value repeated.
- B1 (anchoring): Panda's first-step offset |gen[0] - last context value| / mean one-step change is >= 2x the median of dynamix and parrot, AND Panda is worse than `hold` at h=1, AND better than `hold` at h=20.
- B2 (horizon too short): Panda is best of {panda, dynamix, parrot, hold} on >= 60% of systems at h=20 and h=50 but not at h <= 10.
- If neither: E2 failed for a reason not examined here.

**Cell 10: Panda prefix + IAAFT-of-context tail ("hybrid"), k in {1, 2, 4} chunks of Panda, and k=1 with a parrot tail.** The tail is the cached IAAFT rollout with its first k*128 steps replaced by Panda's; no smoothing at the splice (reported as a splice-jump column). By construction a hybrid equals Panda for t < 128k, so nrmse128 and MASE10 are identical to Panda's; the informative columns are D_stsp, D_H, kl_rg, cd_err, nrmse512, vpt, splice jump.
- C1 (free Pareto baseline exists): some k satisfies: D_stsp and kl_rg lower than Panda's on >= 70% of systems; median D_stsp within +0.5 nat and median kl_rg within x1.25 of IAAFT's; median vpt >= 90% of Panda's. If k=1 does, every later trained method must beat hybrid_1, not Panda, for a Pareto claim.
- C2 (cost of the prefix): median D_stsp rises with k by more than 1 nat from k=1 to k=4 -> Panda's collapsed segment hurts the distribution; a gating rule (not a fixed k) would be needed.
- Parrot-tail hybrid is a copy arm; report only.
**Not tested:** splice smoothing, hybrids with the corrector tail, other seeds, the test split.
