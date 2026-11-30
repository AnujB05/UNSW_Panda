# LS10 addendum: Chronos-T5-small as base B5 (2026-11-29)
Pre-registration claude/LS10-preregistration-2026-11-29 plus amendment A1 (8 evenly spaced series per dataset, median of 5 samples, 6 chained chunks; written before any Chronos forecast was scored). Zero-shot, no tuning; operator, strength a = 0.4, competitors and windows as in LS10. 64 windows per group, so Chronos cells have wide CIs. Output: ls10/out/ls10_analysis_b5.txt, chains in ls10/out/ck/chronos.

## Observations: Chronos itself (long-horizon, 8 series per group, ratios of MAE at h720)
Chronos / Panda: weather 0.94, electricity 0.73, traffic 0.71, solar 1.12, ETT 1.07. Chronos / seasonal mean: weather 1.08, electricity 1.09, traffic 0.98, solar 2.32, ETT 1.20. Chronos / rollout net: weather 1.00, electricity 0.94, traffic 0.89, solar 1.64, ETT 1.24.
Spread (std of forecast tail / std of truth tail, geometric mean over series): Chronos 0.14 weather, 0.47 electricity, 0.71 traffic, 0.03 solar, 0.05 ETT (Panda on the same series 0.41, 0.22, 0.24, 0.57, 0.16).

## Observations: the operator on Chronos (a = 0.4, ratios to Chronos's own forecast)
| group | c | Q | peak / exceed / ramp / F1 ratios |
|---|---|---|---|
| weather | +0.002 | 0.715 | 0.80 / 0.96 / 0.64 / 0.54 |
| electricity | +0.010 | 0.569 | 0.75 / 0.98 / 0.80 / 0.96 |
| traffic | +0.035 | 0.621 | 0.67 / 1.00 / 0.80 / 1.03 |
| solar | +0.038 | 0.338 | 0.59 / 0.77 / 0.56 / 0.60 |
| ETT | -0.012 | 0.431 | 0.63 / 0.93 / 0.63 / 1.01 |

## Re-scored readings with B5 (25 real-data cells; thresholds 90% = 23 of 25)
- K1 REALISM: TRUE (24/25; Chronos Q <= 0.72 in all five groups; the one miss is solar x seasonal mean).
- K2 COST: FALSE (18/25 cells c <= 0.02). Chronos adds two misses: traffic +0.035, solar +0.038.
- K3 BEATS CHEAP FIXES: TRUE vs all four (C1 25/25, C2 17/25, C3 19/25, C4 22/25).
- K4 DOWNSTREAM: FALSE (unchanged: peak, ramp improve; exceedance does not; F1 median 0.92). On Chronos, timing F1 drops to 0.54 (weather) and 0.60 (solar).
- K5 SEEDS: unchanged (rollout net only; ETT misses the cap by 0.0001-0.0009).

## Inference and critique
- The long-horizon distribution deficit is not Panda-specific: Chronos-T5-small's tails are also too smooth (spread ratio 0.03-0.71). One Chronos model and a small subset; this is not evidence about other foundation models.
- Chronos is not a stronger accuracy bar here than Panda or the seasonal mean: better than Panda on 3 of 5 groups, worse than the seasonal mean on 4 of 5 (traffic 0.98). So "a strong base" is not what B5 provides, and the cost-of-correction question for a genuinely strong base (e.g. Chronos-2, TimesFM) is untested.
- The cost misses on Chronos are on traffic and solar, where Chronos's spread is 0.71/0.03. Possible explanations (not separated): (1) a nearly flat forecast (solar 0.03) plus context statistics with night zeros makes the reshaped path wrong in timing, costing MAE; (2) Chronos's weaker accuracy on solar leaves less to protect, yet the penalty is positive; (3) the 8-series subset is noisy (CIs wide). Confidence: low on any cause.
- Net statement for the claim: realism gain is base-agnostic across five bases (K1 true); cost at a = 0.4 depends on the base (K2 false: seasonal mean and Chronos on two groups); beating cheap fixes holds on average but the marginal-only remap is close; event-level gains are in peaks and ramps, not timing.
## Caveats
8 series per group for Chronos; one Chronos model; the chains use median of 5 samples (a smoother path than a single draw); eval windows reused from LS9; a fixed at 0.4 for all bases.
