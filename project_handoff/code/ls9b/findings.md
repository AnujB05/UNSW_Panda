# LS9b findings: reshape-and-mix on the plain rollout net, ETT and weather (2026-11-29)
Pre-registration: claude/LS9b-preregistration-2026-11-29. Run: ls9/ls9b_run.py (checkpointed chains in ls9b/out/ck), analysis ls9b/out/ls9b_analysis.txt. One seed, dev data, E/W eval sets reused (not clean held-out). No deviations from the registration.

## Observations (test = eval sets; ratios are geometric means over series; BASE = chained plain RO net)
| | selected a (stop) | c vs BASE | Q vs BASE | P-INC / P-AC | MAE vs Panda (95% CI over series) | MAE vs seasonal mean |
|---|---|---|---|---|---|---|
| ETT (28 series) | 0.20 | +0.004 | 0.688 | 0.86 / 0.83 | 0.877 [0.834, 0.920] (BASE alone 0.873) | 0.949 (Panda alone 1.083) |
| weather (21 series) | 0.40 | -0.003 | 0.630 | 0.68 / 0.76 | 0.869 [0.808, 0.931] (BASE alone 0.872) | 1.005 (Panda alone 1.157) |
Per ETT set: c +0.001 / +0.005 / +0.001 / +0.010 (h1/h2/m1/m2); vs Panda 0.84 / 0.96 / 0.81 / 0.91.
The ETT stop frontier is steeper in cost than for the Panda-anchored net (c +0.010 at a=0.25, +0.040 at a=0.5); weather is flat to a=0.4.

## Pre-registered readings
- V1 COST (c <= 0.02, temporal <= 1.10): TRUE on E and W.
- V2 REALISM (Q <= 0.65 E, <= 0.80 W): E FALSE (0.688, misses by 0.04), W TRUE (0.630).
- V3 ACCURACY: vs Panda, CI entirely below 1 on both: TRUE; vs seasonal mean on E <= 1.00: TRUE (0.949).
- V4 within 0.05 of the RP_S pipeline Q: FALSE on both (E +0.067, W -0.18). Caveat: the Q's are ratios to different bases (RO vs RP_S), so they are not directly comparable; this reading is weak.

## Interpretation (per the pre-registered rules)
- Observed: the realism gain and the accuracy advantage both survive on the plain rollout net. The pipeline loses essentially none of RO's 12-13% MAE edge over Panda, and the PSD ratio falls ~0.45-0.5 on both types.
- Not established: Q on E is a bit short of the LS7a threshold. Two readings: the selected a=0.2 is cautious because the 0.01 cap binds earlier on RO than on RP_S (RO's tail is more accurate, so the projection costs more MAE per unit Q: H-cost, partial); or the stop pool is slightly different from eval (selection noise, one seed). Not separable here.
- On weather the gain is larger than with RP_S, which weakens H-anchor (Panda's spectral content is not needed for realism there). On ETT the data cannot say. Confidence: medium that the claim "reshape + mix on RO keeps accuracy and gives most of the realism" holds on ETT/weather; low that effect sizes would hold on unseen data (reused eval sets, one seed, stop pools overlap RO early-stopping segment).
- Weather vs seasonal mean: 1.005, i.e. no better than the seasonal mean (not pre-registered as a reading; reported as observed).
## Next
Report: the ETT/weather claim can now be stated for the plain rollout net directly. Still open: seeds, new-dataset transfer (item 2 stage 2), published correctors.
