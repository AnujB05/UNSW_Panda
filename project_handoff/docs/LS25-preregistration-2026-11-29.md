# LS25 pre-registration: does realism improve decisions? (written before any LS25 number), 2026-11-29
Design adapted from an external reviewer-style design (ChatGPT, pasted by the user). Its literature claims are NOT verified by us and are not used as evidence here.

## Question and hypotheses
Does the projection improve capacity decisions beyond variance rescaling? H1 magnitude helps / timing does not; H2 no decision benefit (Q is a metric gain only); H3 structure beyond scale helps. Priors (ours): H1 medium, H2 medium-high, H3 low.

## Data / forecasts
Stored LS22/LS24 eval windows (512 context, 768 horizon; decisions use the tail, steps 385-768, units = context sd). PRIMARY datasets: electricity, traffic, solar. ETTh1, ETTh2, weather reported separately as development sensitivity, not in the pass/fail. Caveat: all of these windows were reused in earlier development (the projection dose a=0.4 and the FB threshold were not tuned on electricity/traffic/solar, but those windows were inspected); this is NOT a confirmatory test.
Forecast tail F per cell, three bases: FB (our v1 runtime default, LS24 rule, tau=0.2644 frozen), Panda tail, seasonal-mean tail.
Arms per base: A = F; C = 0.6F+0.4 projection(F) (deployed); D = variance-matched (mu_A + (sd_C/sd_A)(F-mu_A)); M = max-matched (same form, scale so max equals max of C); N = F + iid Gaussian noise to sd_C; O = truth (oracle).

## Decisions (fixed now)
Task A peak capacity: K = max_t F_t; cost = c_u (P-K)+ + c_o (K-P)+, P = true max, c_o=1, c_u=5 primary (2 and 10 sensitivity).
Task B time-varying reserve (timing-sensitive): K_t = F_t + r, r = 0.5 context-sd; cost = mean_t [c_u (y_t-K_t)+ + c_o (K_t-y_t)+], c_u=5 primary (r in {0,1}, ratios 2 and 10 sensitivity).
Unit of analysis: series (mean over its windows); hierarchical bootstrap (2000 resamples of series within each dataset; statistic = mean over the three datasets of 1 - cost_C/cost_comparator).

## Readings
P1 PRIMARY (Task A, base FB, ratio 5, C vs D): C 'beats' D if mean relative cost reduction >= 5%, 95% CI excludes 0, >= 60% of series favour C, no dataset worse than +5%.
P2 (C vs M, same criteria) tests peak inflation. P3 (C vs A). P4 Task B, base FB, C vs D and C vs A, same criteria. P5 sign consistency at ratios 2 and 10.
Interpretation table (fixed): C beats A but not D => variance-rescaling effect only; C beats D but not M => peak inflation; C wins A not B => magnitude yes timing no (H1); C beats D and M on A and B => structure matters (H3); no C win => H2.
Multiplicity: P1 primary; others secondary, Holm-adjusted intervals reported. No change to thresholds or cost parameters after seeing results; deviations listed.
