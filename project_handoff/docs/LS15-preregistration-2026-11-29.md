# LS15 pre-registration: backtest-weighted partner selection + projection (2026-11-29; before any LS15 number)
## Question
Can a base-agnostic selector, using only the context and the base's own behaviour on an in-context backtest, choose or weight forecasters so that the accuracy side of the corrector is no longer partner-dependent (fixing the seasonal-mean-base failure of LS14), and does the realism projection still compose with it?
Hypotheses: H1 (backtest at horizon 128 is informative about 384-768 quality: weights track long-horizon error); H2 (backtest weights are noise; equal weights do as well); H3 (only the case "base = weak-MAE member" is fixed, other cells unchanged).
Literature note (not verified here): backtest-weighted forecast combination, stacking and FFORMA-style selection exist; no novelty is claimed for the selector. The tested claim is the pipeline: selector (accuracy) then projection (realism).
## Library and backtest
Members per window: BASE (the base chain under test), RIDGE (context-fitted linear net ridge chain), SEAS (seasonal-mean chain), NET (trained rollout net chain, E/W assignment as before). Cells: bases B1 panda, B2 seasonal, B3 ridge, B4 net(s0) x 5 datasets = 20 cells (Chronos excluded: backtest too slow on this machine; exchange and chaotic not covered). Members are distinct only if they differ from the base; on cells where the base equals a member the library has a duplicate (kept; the duplicate gets double weight, a disclosed side effect).
Backtest: for each window pad the first 384 context values on the left with the first value to length 512, forecast 128 steps with each member (BASE via the same predictor that produced its chain: Panda via panda_batch, ridge/net via the net steps, seasonal via the same seasonal rule), compare with context steps 385-512. Per-window backtest MAE m_k. Weights w_k = (1/(m_k+eps))^2 / sum (no tunable constant; eps = 1e-6 of the window's context std). For bases B2-B4 the base member is the same predictor as the corresponding library member, so its backtest forecast is that member's.
Tail: T = sum_k w_k * member_k tail (steps 385-768). Outputs: SEL = T (accuracy only); SELPROJ = (1-a)T + a*projection(T), a = 0.4 (fixed from LS9-LS14; not tuned here).
## Arms and references
EQ = equal-weight blend of the 4 members (+ projection a=0.4 as EQPROJ); BASEPROJ = SEQ(a=0.4) on the base alone; BEST-MEMBER oracle = per cell, the member with lowest mean long-horizon c (descriptive, uses eval data).
## Readings
F1 COST: SELPROJ c <= +0.02 in >= 16/20 cells, none above +0.05. Prior 60%.
F2 REGRET: SEL mean c within +0.02 of the best-member oracle's c in >= 70% of cells. Prior 55%.
F3 REALISM: SELPROJ Q <= 0.80 in >= 85% of cells and mean Q <= 0.60. Prior 70%.
F4 BEATS EQUAL WEIGHTS: SEL mean c lower than EQ mean c by >= 0.01 (over the 20 cells). Prior 45%. (Test of H1 vs H2.)
F5 BACKTEST INFORMATIVE (descriptive): mean per-window Spearman correlation between member ranking by backtest MAE and by long-horizon MAE over the 4 members; >= 0.3 supports H1.
F6 SEASONAL-BASE CELLS: c of SELPROJ on the three seasonal-base cells (electricity, traffic, solar) <= +0.02 each. Prior 50%.
## Decision rules
F1 and F3 true and F4 true: backtest weighting is the accuracy selector in the pipeline. F1,F3 true, F4 false: H2 (any reasonable blend works; keep EQ for simplicity, claim no selector). F1 false: report which cells. F3 false: projection no longer composes after selection.
## Caveats
Left-padding degrades all members on the backtest; horizon mismatch (128 vs 384-768); windows reused; one seed; per-window weights are noisy.
