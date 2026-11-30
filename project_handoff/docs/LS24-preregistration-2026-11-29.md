# LS24 pre-registration (before any LS24 number), 2026-11-29

## Question
Can a runtime rule (context only, no truth for the forecast horizon) choose or weight the four forecasters {panda, ridge, seasonal mean, net} as well as the dataset-level best member (needs history) or the stack? How much headroom exists (hindsight oracle)?

## Arms (all: head = cell BASE steps 1-384; tail 385-768 mixed with projection a=0.4; cell = dataset x base; 6 datasets x 4 bases = 24 cells; fit/sel windows = LS22 seed 1)
EQ mean of four; MED median of four; BT inverse-squared 128-step padded backtest MAE weights (LS15 rule); FB: d = mean_k mean|F_k - median|/std(context); if d > tau use seasonal member else BT; tau = median of d over ETT+weather windows (frozen before test datasets are seen);
Reference: BEST1 (member with lowest MAE on LS22 sel windows, dataset level, uses history); COMB (L1 stack, LS22 fit); ORACLE (per-window best member in hindsight on tail MAE; not deployable).

## Readings (median over 24 cells; c, Q vs cell BASE)
R1 a runtime rule PASSES if median c <= median c(BEST1) - 0.02 and median Q <= Q(BEST1) + 0.05.
R2 HEADROOM: if median c(ORACLE) > median c(BEST1) - 0.02, no member router can help and v1 = best fixed member (or average) + projection.
R3 non-inferiority: EQ is "good enough as runtime default" if median c(EQ) <= median c(BEST1) + 0.01 and Q within +0.05.
R4 report share of oracle gap closed = (c_BEST1 - c_rule)/(c_BEST1 - c_ORACLE) per rule.
Decision: R1 true -> adopt simplest passing rule; R1 false, R2 headroom exists -> routing signals insufficient, say so; R2 no headroom -> fixed member/average. Differences <3% = noise. ETT/weather windows dev-reused. No changes after seeing results; deviations will be listed.
