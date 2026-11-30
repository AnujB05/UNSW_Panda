# LS15 findings: backtest-weighted selection + projection (2026-11-29)
Pre-reg: claude/LS15-preregistration-2026-11-29.md. Code ls15_run.py / ls15_analyze.py. Implementation amendment (bug, found before any reading): first run produced NaN on traffic/weather because weights divided by eps=0 on constant-context windows; eps changed to 1e-6*max(std,1e-3)+1e-12 and NaN backtest errors set large; rerun from scratch; no threshold changed. 20 cells (B1 panda, B2 seasonal, B3 ridge, B4 net x 5 datasets); Chronos excluded.
## Readings
- F1 COST: FALSE. SELPROJ c<=+0.02 in 16/20 (count met) but worst cell +0.066 (> 0.05 cap). Mean c -0.056.
- F2 REGRET: FALSE. SEL within +0.02 of the best-member oracle in 13/20 (65%; need 70%). Mean c SEL -0.062 vs oracle -0.089.
- F3 REALISM: TRUE. Q <= 0.80 in 95% of cells, mean Q 0.517.
- F4 BEATS EQUAL WEIGHTS: TRUE. SEL mean c -0.0621 vs EQ -0.0456 (diff 0.0165). But on Q SEL (accuracy only) is 0.82 vs EQ 0.85, i.e. neither is realistic before projection.
- F5 BACKTEST INFORMATIVE: Spearman between backtest rank and long-horizon rank of the four members, mean 0.227 (< 0.3). Weak positive signal; supports H1 only weakly.
- F6 SEASONAL-BASE CELLS: FALSE. SELPROJ c: electricity +0.053, solar +0.066, traffic +0.024.
Members (mean c vs base across the 20 cells): seasonal -0.084, net -0.019, base 0, ridge +0.024.
## What this shows (observation vs inference)
Observation: the selector improves accuracy over equal weights (+1.7 points) and over the base in most cells, but is 2.7 points short of the oracle best member, and it does not prevent the seasonal-base failure. Solar/seasonal: SEL alone costs +0.118, i.e. the backtest chose worse members than the seasonal base (padded-window backtest misleads where the seasonal rule is perfect on strongly periodic series). On electricity/traffic seasonal bases SEL is fine (+0.004, -0.019) but the projection then adds +0.049/+0.043: the cost is caused by the projection when the tail is already an accurate forecast.
Inference (medium): the remaining cost is a projection cost on accurate-but-flat tails, not a partner-selection cost. LS12's spread-based gate did not fix it; a quality-based gate (when the selector's own backtest error is low relative to the series scale) is untested.
Alternatives: (1) backtest horizon (128) is too short and padded; (2) per-window weights are too noisy; series-level weights untested; (3) quadratic weights too sharp or too flat (not tuned, by design).
Confidence: high that F1/F2/F6 fail as specified; medium on the cause; low that weights are the right selector form.
## Decision rule
F1 false and F3, F4 true: report the pipeline as "selector helps accuracy, projection composes on 17/20 cells, remains unsafe on the strong-MAE seasonal base". Not a claim of a universally safe corrector.
## Caveats
Left-padded backtest; horizon mismatch; Chronos excluded; windows reused; one seed; per-window weights.
