# LS17 pre-registration: base-relative router (2026-11-29; before any LS17 number)
## Motivation (LS16 observation)
The LS16 feature e = min_k m_k / std(context) was base-blind (median 0.389-0.396 for all four bases) and saturated the dose. Remaining hypothesis (H-base-rel): projection costs most where the base is already the best (or near best) member in the in-context backtest, so the dose should fall as the base's backtest error approaches the best member's. Competing: H-flat (any dose reduction is a smaller average dose), H-phase (cost depends on phase accuracy of the tail, which no backtest-error ratio captures), H-irreducible (cost is a property of strongly periodic series).
## Feature and router (context-only)
Per window: rho = m_base / min_k m_k, from the LS15 padded 128-step backtest (m_base = backtest MAE of the base's predictor; library members ridge, seasonal, net; for B2-B4 the base is the same predictor as the corresponding member, so rho = 1 when that member is the best). rho >= 1. Tail T = LS15 selector blend (inverse-squared backtest MAE weights). Dose a_i = a_max * min(1, (rho_i - 1)/kappa); output (1-a_i)T + a_i projection(T). rho = 1 gives a = 0.
kappa grid is defined on dev only, not by hand: kappa in {q50, q75, q90} of (rho - 1) pooled over dev windows (ETT, weather, all four bases). If a quantile is < 0.01, kappa = 0.01. a_max in {0.4, 0.6}. (6 settings.)
## Selection and test
Dev = ETT + weather (8 cells), test = electricity, traffic, solar (12 cells), same as LS16. Rule: among settings with dev mean c <= 0 and max dev c <= +0.03, take the lowest dev mean Q; if none, the lowest dev mean c. Evaluate the selected setting once on test.
## Readings (test, 12 cells; same as LS16)
G1 COST: c <= +0.02 in >= 11/12 and max c <= +0.04. Prior 40%.
G2 REALISM: Q <= 0.80 in >= 85% of cells and mean Q <= fixed a=0.4 SELPROJ mean Q on the same cells + 0.05. Prior 55%.
G3 FEATURE INFORMATIVE: Spearman across test windows between rho and the per-window log MAE ratio of projection(a=0.4) vs T (truth used for the diagnostic only). H-base-rel predicts rho <= -0.2 (cost falls as rho rises). Prior 40%.
G4 BEATS FIXED a=0.4: router mean c lower by >= 0.01 and G2 true. Prior 35%.
G5 BEATS MATCHED-COST FIXED a (H-flat test): router Q lower than the fixed-a frontier (a in {0.1,...,1.0}, same T, anchored at SEL) at the router's cell c by >= 0.02 in >= 60% of cells. Prior 25%.
G6 SEASONAL-BASE CELLS: c <= +0.02 on each of electricity, traffic, solar with the seasonal base. Prior 35%.
## Decision rules
G1,G2,G5 true: adopt router. G1,G2 true, G5 false: H-flat; drop router. G1 false and G3 true: feature informative, dose map inadequate; G1 false and G3 false: H-base-rel unsupported, treat the failure region as reported cost frontier (stop router attempts). G2 false: the router removes realism where the base is best.
## Caveats
Selection on 8 dev cells; kappa from dev quantiles; backtest padded and short (128 vs 384-768); for B2-B4 the base equals a library member (rho structural); Chronos excluded; one seed.
