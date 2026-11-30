# LS14 findings: combined corrector COMBO = partner blend then projection (2026-11-29)
Pre-reg: claude/LS14-preregistration-2026-11-29.md. Code ls14_run.py / ls14_analyze.py (checkpointed). Selection on dev (ETT, weather; 10 cells) by the frozen rule, then evaluated once on test (electricity, traffic, solar; 15 cells).
## Selected recipe (dev)
partner = seasonal mean, w = 0.8, a = 0.4 (28 grid points qualified; dev mean c -0.027, max c +0.026, mean Q 0.526). Top dev picks are all seasonal with a=0.4; w 0.4-0.8 are close in dev (Q 0.526-0.542).
## Test (15 cells)
COMBO: c <= +0.02 in 12/15 cells, mean c -0.091, worst +0.059; mean Q 0.456, Q <= 0.80 in 93% of cells. OURS alone (SEQ 0.4): mean c +0.0015, mean Q 0.526. Partner blend alone: mean c -0.118, mean Q 0.658.
- E1 COST: FALSE (12/15 < 13 required; mean c -0.091 passes). All 3 misses are the seasonal-mean base cells (electricity +0.059, traffic +0.049, solar +0.024), where the partner equals the base so the blend is inert and the cost is the projection's own (same numbers as OURS alone).
- E2 REALISM: TRUE (Q<=0.8 in 93%, mean Q 0.456).
- E3 BEATS COMPONENTS: FALSE on one clause. vs OURS alone: mean c lower by 0.092 and Q lower, true. vs partner alone: mean Q lower by 0.20 (just meets 0.2), but mean c is +0.027 above the partner alone (needed within +0.01), so COMBO gives up ~2.7 points of MAE gain relative to the pure blend to buy realism.
- E4 SAFETY: FALSE (worst c +0.059, seasonal-mean base on electricity).
- E5 downstream COMBO/base medians: ds_peak 0.48, ds_exc 0.78, ds_ramp 0.36, ds_f1 1.02 (LS10 convention; direction to be read against LS10 before quoting).
## Reading
Observation: stacking works on every base except the seasonal-mean base, where it cannot improve MAE (nothing to blend toward) and projection costs 2-6%. On the other 12 test cells c ranges -0.28 to +0.002 with Q 0.26-0.64. Per decision rule E1 false: the cost problem is the "partner no better than the base" case, not the blend.
Alternatives: (1) the failure is a property of the seasonal-mean base only (a deliberately weak-realism, strong-MAE base); (2) selection on ETT/weather picked w too high for datasets where the partner is worse; sensitivity w 0.4-0.6 gives mean c -0.066 to -0.081 and the same worst cell, so not the cause. Not distinguishable without a partner-quality gate (a truth-free check that the partner beats the base is not available; context-fit error of the ridge on a held-out context tail is a candidate).
Confidence: high that COMBO as specified fails E1/E3/E4 by the pre-registered thresholds; high that it gives the largest combined MAE+realism gain observed in the project on the other 12 cells; medium that the seasonal-base cells are the only failure mode (3 datasets).
## Caveats
Dev/test by dataset; one seed; Chronos 8-series subset; the thresholds E3 (partner within +0.01) was strict; chaotic and exchange not covered; partner chains are stand-ins, not the published methods.
