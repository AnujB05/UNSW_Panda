# LS9c findings: transfer to new real datasets (2026-11-29)
Pre-registration: claude/LS9c-preregistration-2026-11-29 (no deviations). Code ls9/ls9c_run.py, ls9c_analyze.py; output ls9c/out/ls9c_analysis.txt. Nets RO_S_E_s0 / RO_S_W_s0 and alphas (E 0.2, W 0.4) frozen from LS9b; nothing tuned on the new data. 20 series x 8 windows per dataset (exchange 8 series). One seed.

## Observations (assigned net; geometric means over series; PIPE = reshaped + mixed net)
| dataset (net) | PIPE / Panda MAE (95% CI) | PIPE / seasonal mean | c vs own BASE | Q vs BASE | P-INC / P-AC | Panda / seasonal |
|---|---|---|---|---|---|---|
| electricity (E) | 0.703 [0.634, 0.769] | 1.165 | -0.013 | 0.726 | 0.87 / 0.83 | 1.656 |
| traffic (E) | 0.783 [0.752, 0.816] | 1.122 | -0.029 | 0.695 | 0.85 / 0.79 | 1.432 |
| solar (W) | 0.639 [0.621, 0.656] | 1.331 | -0.062 | 0.549 | 0.62 / 0.70 | 2.084 |
| exchange (E) | 1.000 [0.972, 1.031] | 1.001 | -0.000 | 0.658 | 0.77 / 0.31 | 1.000 |
The unassigned net is much worse on all three seasonal datasets (MAE 1.7-2.3x the assigned net); on exchange the two nets are within 1.4%.

## Pre-registered readings
- T1 (beats Panda, CI < 1): electricity, traffic, solar TRUE; exchange FALSE (tie at 1.000).
- T2 (cost c <= 0.02, temporal <= 1.10): TRUE on all four (the blend slightly improves MAE on three).
- T3 (Q <= 0.80): TRUE on all four.
- T4 (pipeline <= seasonal mean): FALSE on all three applicable datasets (1.12, 1.17, 1.33 times the seasonal mean MAE).
- Transfer count (T1 and T2 and T3): 3 of 4 -> "transfer claim supported (dev-grade, one seed)" under the pre-registered rule.

## Interpretation and critique
- Observed: the ETT/weather-trained nets transfer in the sense that they beat Panda by 20-36% and the projection/mix costs no MAE and cuts PSD ratio to ~0.4-0.55.
- The prior-registered T4 failing everywhere is the more important result. Panda is 1.4-2.1x worse than the seasonal mean on these datasets, so "beats Panda" is a weak bar here; our nets also lose to a 3-period seasonal mean by 12-33%. On ETT the pipeline beat it (0.949) and on weather it tied (1.005), so the net's edge over the seasonal mean did not carry over. Explanations (not separated): (1) the nets learned ETT/weather seasonal shapes but extrapolate seasonal structure less well than direct period averaging on strongly periodic series (electricity, traffic, solar); (2) per-window normalisation plus a 512 context leaves 20 hourly cycles that the seasonal mean averages out, and the nets' MAE-trained rollouts regress to a smoother mean; (3) dataset shift (zero-inflated solar, spiky traffic). No ablation here distinguishes them. Medium confidence that the projection/mix part transfers (cost and realism hold on 4/4); low confidence that the forecaster part is competitive outside ETT/weather.
- Exchange: all arms and the seasonal baseline coincide (~persistence), so the test has no power for T1; the corrector leaves MAE unchanged and lowers Q anyway (0.66), consistent with "projection is harmless on a random-walk series" but not informative about accuracy.
- Routing: the interval-based assignment was right on all three seasonal datasets (assigned net 1.7-2.3x better), a small supportive observation (3 datasets, the E net also dominates traffic/electricity trivially). Not a router validation: only two classes, assignment made by sampling interval.
- Series within a dataset are correlated (electricity, traffic columns), so the CI widths overstate the effective sample.
## Next
Add a stronger/shifted baseline into the claim (seasonal mean is the bar); decide whether the claim for the report is "corrector transfers, forecaster does not beat a seasonal mean". Seeds (item 3) and published correctors (item 4) remain.
