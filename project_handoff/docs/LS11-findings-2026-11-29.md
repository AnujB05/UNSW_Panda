# LS11 findings: parallel bridge vs sequential reshape-and-mix (2026-11-29)
Pre-registration: claude/LS11-preregistration-2026-11-29 (no amendments). Code ls9/ls11_run.py, ls11_analyze.py; output ls11/out/ls11_analysis.txt. Stored chains of LS10: B1 Panda, B2 seasonal mean, B3 ridge, B4 rollout net s0, B5 Chronos (8-series subset); 25 real-data cells; same Q and cost definitions and a-grid; matched cost c = +0.02. One seed for surrogates, K = 8 draws, windows reused.

## Observations
- Mean matched-cost Q over the 25 cells: SEQ 0.517; PAR1 0.718; PAR2 (ramped) 0.724; SEQR (ramped sequential) 0.578. At a = 0.4 (mean over cells, c / Q): SEQ +0.002 / 0.54; PAR1 +0.088 / 0.61; PAR2 +0.026 / 0.77; SEQR -0.003 / 0.74.
- SEQ is lower than PAR1 by >= 0.03 in 84% of cells (same for PAR2) and lower than SEQR in 76%; PAR1 or PAR2 is lower than SEQ in 0-4% of cells.
- Where parallel is close to sequential: weather (all five bases within 0.04) and ETT with Panda or Chronos (0.41 vs 0.44, 0.35 vs 0.31 PAR1 vs SEQ). Where it is far worse: electricity, traffic, solar with ridge, rollout net, seasonal mean (differences 0.2-0.5 in Q at matched cost).
- Ensemble (K = 8, a = 0.4): energy CRPS / base MAE 0.78-0.99, below 0.97 in 24 of 25 cells; median-of-members MAE / base MAE 0.90-1.28, within 1.02 in 13 of 25 cells; worst on seasonal, ridge and rollout-net bases in electricity and traffic (1.10-1.28).
- Downstream at a = 0.4 (median over cells, ratio to base): SEQ peak 0.69, exceedance 0.94, ramp 0.66, timing F1 0.92; PAR1 0.83 / 0.98 / 0.81 / 0.69; PAR2 0.91 / 0.99 / 0.95 / 0.86.

## Pre-registered readings
- P1 PARALLEL BEATS SEQUENTIAL: FALSE (PAR1 0%, PAR2 4% of cells; prior 25%).
- P2 RAMP HELPS: FALSE (0% of cells; prior 40%).
- P3 ENSEMBLE USEFUL (CRPS <= 0.97 x base MAE in >= 60% of cells AND median-member MAE <= 1.02 x in >= 60%): FALSE as registered. The CRPS condition holds in 96% of cells; the median-MAE condition in 52% only (prior 45% for the joint reading).
- P4 descriptive: parallel gives smaller peak/ramp gains and a larger timing loss than sequential.
- Decision rule: keep SEQ as is; no support for the registered ensemble claim.

## Interpretation
- Observed: independent surrogate draws bridge worse than a projection of R itself at equal MAE cost, on four of five bases. The ramp hurts rather than helps.
- One explanation (not isolated): R's phases carry timing information that an independent random-phase surrogate throws away, so the mix pays MAE for realism; it fits the pattern that parallel is close only where R's own phases are weak (weather, Panda/Chronos on ETT). Alternatives: (1) the surrogate's target spectrum uses the context's raw periodogram, which is noisier than the projection's use of R's phases; (2) a ramp starts at zero so the early tail stays smooth (collapsed), costing PSD/marginal; (3) the mixing of two paths at different phases adds destructive interference (spread shrinks), which would also explain the large cost at a = 0.4. Not separated.
- The ensemble result is mixed: the set is better than the deterministic base on energy-CRPS in 96% of cells, but the median member loses accuracy on good bases. This is a reportable secondary observation (the surrogate set carries useful uncertainty), not a claim under the registered rule; I did not change the rule after seeing it. CRPS here is an energy-form estimate on one window per series draw, with a deterministic base counted as a one-member set.
## Caveats
One seed of surrogates; Chronos cells on 8 series; one operator family; windows reused; a is not tuned per base.
