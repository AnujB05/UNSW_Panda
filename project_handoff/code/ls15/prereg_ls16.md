# LS16 pre-registration: base-quality router for projection dose (2026-11-29; before any LS16 number)
## Observation motivating it (LS12, LS14, LS15)
The remaining cost of the pipeline is concentrated where the tail being projected is already an accurate forecast (seasonal-mean bases; LS15: electricity +5.3%, solar +6.6% after selection, where selection alone cost +0.4%/+11.8% and the projection added the rest on electricity). A spread-based gate (LS12) failed; backtest selection (LS15) fixed accuracy but not this. Hypotheses: H-quality (the in-context backtest error of the selected forecast, normalised by series scale, predicts how much the projection costs, so a dose that falls when that error is low saves cost without losing much realism); H-flat (any such router is just a smaller average dose); H-wrong-feature (projection cost depends on something else, e.g. phase accuracy, not captured by short-horizon backtest error).
## Router (context-only; no truth)
Per window: selector tail T from LS15 (inverse-squared-backtest-MAE weights over BASE, RIDGE, SEAS, NET; padded 128-step backtest). Feature e = min_k m_k / std(context) (best member's backtest MAE over context std; floor std at 1e-3). Dose a_i = a_max * min(1, e/tau). Output (1-a_i) T + a_i projection(T).
## Selection (frozen now)
Dev = ETT + weather (8 cells: bases B1 panda, B2 seasonal, B3 ridge, B4 net). Test = electricity, traffic, solar (12 cells). Grid: a_max in {0.4, 0.6}, tau in {0.05, 0.1, 0.2, 0.4}. Rule: among grid points with dev mean c <= 0 and dev max c <= +0.03, lowest dev mean Q; if none, lowest dev mean c. Selected setting evaluated once on test; no re-selection. Chronos, exchange, chaotic not covered.
## Readings (test, 12 cells)
G1 COST: router c <= +0.02 in >= 11/12 cells and max c <= +0.04. Prior 45%.
G2 REALISM: Q <= 0.80 in >= 85% of cells and mean Q <= (fixed a=0.4 SELPROJ mean Q on the same cells) + 0.05. Prior 65%.
G3 FEATURE INFORMATIVE (diagnostic using truth): Spearman across test windows between e and the per-window log MAE ratio of projection(a=0.4) vs T (positive = projection costs more when e is large; we expect NEGATIVE correlation for H-quality: low e -> larger cost). Pass if rho <= -0.2. Prior 55%.
G4 BEATS FIXED a=0.4 (same selector): router mean c lower by >= 0.01 and G2 holds. Prior 40%.
G5 BEATS MATCHED-COST FIXED a (test of H-flat): in >= 60% of cells router Q is lower than the fixed-a frontier (a in {0.1..1.0} on the same T, interpolated at the router's cell c) by >= 0.02. Prior 30%.
## Decision rules
G1,G2,G5 true: adopt router as pipeline default. G1,G2 true, G5 false: H-flat; drop router, keep fixed a. G1 false: say which cells still fail; H-wrong-feature if G3 also fails; H-quality partly supported if G3 passes but G1 fails (feature informative but dose map inadequate). G2 false: router removes realism with the cost.
## Caveats
Selection on 8 dev cells; thresholds tau on a context-scale feature; backtest padded and short; one seed; per-window dose; Chronos excluded; windows reused.
