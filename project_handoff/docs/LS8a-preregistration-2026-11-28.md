# LS8a pre-registration: constrained proximal restoration around R, plus target-distribution diagnostics (written BEFORE any LS8a number)
Date 2026-11-28. Follows LS7a-findings (no cheap operator beat the plain blend). Origin: ChatGPT review (Proposal 1 "constrained proximal projection", Experiment C "is the target distribution wrong?"), plus the perception-distortion framing. Same data, splits, caps, selection rule and noise convention (3%) as LS7a; one seed; dev only; no training.

## Questions
Q1 (operator): is the blend's cost-vs-realism frontier improvable by solving min ||Z-R||_1 subject to/penalised by marginal and spectral distance to the SAME context targets P uses? This isolates the operator (targets identical to P).
Q2 (target): how much of the remaining gap is the target (context statistics as proxy for future statistics) rather than the operator?
Competing hypotheses for any LS7a-style null: H-front (blend already near the frontier), H-target (context stats are the wrong reference for the future), H-info (R does not contain what is needed, so no operator can help). Q1 separates H-front from the others; Q2 separates H-target from H-info.

## Arms (tail steps 385-768; values standardised by context std inside the optimiser)
- DPOPT_l: Z minimises mean|Z-R| + l*(W1_quantile(Z, Qc) + LSD(Z, Sc)), initialised at R, Adam, 300 steps, differentiable sort-based quantile loss, log-amplitude spectral distance on the same band edges as the metric; l in {0.03, 0.1, 0.3, 1, 3}. Qc, Sc = the exact context quantile function and amplitude spectrum used by project2 (no learned offsets).
- DPOPT_oracle_l (diagnostic, uses truth; NOT a corrector): same, but Qc, Sc computed from the true future tail.
- P_oracle (diagnostic): project2 with oracle targets, base phases from R.
- Target variants at one l (chosen on stop pool by the LS7a rule for the C 0.10 / E,W 0.01 caps): ctx-global (default), last-256, last-128 statistics.
- Baselines from LS7a: BLEND grid (finer alpha), all unchanged.
- Extra metrics (report-only, not gates): acf L1 error lags 1-48 vs truth, increment-distribution W1, rolling-variance error, in addition to mae720, psd, marg, spread, probes.

## Selection and tests
Per type and cap (C 0.05/0.10/0.15; E, W 0.01), select l on the stop pools exactly as LS7a (eligible if c <= cap and P-INC, P-AC ratios <= 1.10; minimise Q), report on eval sets. Frontier comparison: a DPOPT point is BELOW the blend frontier if no BLEND arm has both c <= its c and Q <= its Q (+0.03 margin on Q to exceed noise).

## Readings (fixed now)
- DPOPT-BEATS: below the blend frontier by >= 0.03 Q at the cap-matched point on >= 2 of 3 types (C 0.10, E, W).
- DPOPT-EQUAL: within +-0.03 Q of the blend on all three -> consistent with H-front (not proven).
- DPOPT-WORSE: worse than the blend by > 0.03 Q on >= 2 types.
- TEMPORAL-OK: DPOPT P-AC and acf error at matched cost not > 1.10x the blend's.
- TARGET-GAP: oracle-target frontier (DPOPT_oracle or P_oracle, whichever lower) beats the context-target frontier by >= 0.05 Q at equal c on >= 2 types -> context statistics are a material bottleneck (H-target). If < 0.03: target is not the bottleneck on these sets.
- WINDOW-TARGET: last-256 or last-128 targets beat ctx-global by >= 0.03 Q at equal c on >= 2 types.
- NOT-FEASIBLE flag: if DPOPT with l=3 does not reach marg <= 1.3x that of PROJ, the optimiser failed (convergence), and DPOPT readings are void.

## Caveats stated now
Oracle arms use the truth and bound headroom only; one seed; optimiser is nondifferentiable-sort based (convergence and initialisation matter); the L1 anchor and spectral penalty could trade off in ways the composite Q hides, so psd and marg are reported separately; targets are marginal + amplitude spectrum only, so temporal realism beyond acf/increments is untested; Panda base only; E/W eval not clean held-out (LS2 A2).
Falsifiers: DPOPT-BEATS false and TARGET-GAP false would point to H-front or H-info (R lacks the information). It would not show the problem is impossible, only that this operator family is exhausted.
