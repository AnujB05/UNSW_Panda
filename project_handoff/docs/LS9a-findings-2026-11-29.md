# LS9a findings: untouched chaotic test systems (2026-11-29). Pre-reg: claude/LS9a-preregistration-2026-11-29.md. Script ls9/ls9a_run.py, ls9a_analyze.py, out/ls9a_analysis.txt. Checkpointed.
Data: 29 'test' systems (348 windows), never used for selection, training or stopping in this pipeline. R = net RP_S_C seed 0 (as on dev), Panda recomputed in the cloud (chunk-1 MAE vs truth 0.3914 vs 0.3913 stored; per-window forecasts not bit-identical). Frozen weights from dev: a = 0.5 / 0.7 / 0.9.
## Observations (test, ratios to BASE = R)
| a | cap | c | Q | P-INC | P-AC |
|---|---|---|---|---|---|
| 0.5 | 0.05 | +0.047 | 0.608 | 0.57 | 0.18 |
| 0.7 | 0.10 | +0.088 | 0.488 | 0.41 | 0.16 |
| 0.9 | 0.15 | +0.141 | 0.371 | 0.30 | 0.16 |
a=0.7: Q 95% CI over systems [0.412, 0.570], c [+0.075, +0.101]; Q improved on 29/29 systems. Full projection (a=1): c +0.171, Q 0.316. R/Panda MAE ratio (series-level) 0.994 (h336), 1.001 (h720); dev 1.0145 / 1.002. Dev (LS7a) at a=0.7: c +0.060, Q 0.502.
## Pre-registered readings
- U1 TRANSFER: TRUE (all three caps: c <= cap+0.01, temporal ratios <= 1.10).
- U2 GAIN REPRODUCES: TRUE (Q 0.488 <= 0.60; |0.488 - 0.502| = 0.014).
- U3 R SANITY: TRUE (within 0.03 of dev values at both horizons).
- U4 FRONTIER ORDER: TRUE (Q falls, c rises monotonically in a).
## Inference and caveats
- The chaotic reshape-and-mix result holds on untouched systems: realism gain reproduces (Q 0.49 vs 0.50). The accuracy cost is larger than on dev (+8.8% vs +6.0%; still inside the cap + 0.01 rule). This is consistent with the dev cost being slightly optimistic, or with system difficulty; not separated.
- The blend is 9% worse than Panda alone at 720 steps (BLEND/PANDA 1.09): the mix buys realism with MAE, as before. U-readings say nothing about whether this trade is wanted.
- Alternatives for the agreement: (1) the dev set was representative, so there is no selection overfit; (2) the blend strength is insensitive (Q varies smoothly in a), so frozen weights transfer easily; (3) both dev and test come from one dysts-derived pool and Panda's own pretraining may overlap these systems (no contamination check). Confidence: High that the result is not a dev-selection artefact for chaotic; Medium that it carries to other chaotic pools; not applicable to ETT/weather.
- One seed, 29 systems, Panda base only; cloud Panda numerics differ slightly from the laptop run.
## Still open
ETT/weather have no untouched segment (stage 2, new real datasets, separate pre-registration); reshaping the plain rollout net on ETT/weather (the combination the report's ETT/weather claim needs) is untested.
