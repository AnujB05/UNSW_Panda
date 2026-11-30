# LS17 findings: base-relative router (2026-11-29)
Pre-reg: claude/LS17-preregistration-2026-11-29.md. Code ls17_run.py / ls17_analyze.py. Dev = ETT+weather (8 cells), test = electricity, traffic, solar (12 cells); bases panda, seasonal, ridge, net.
## Feature and dev selection
rho = m_base / min_k m_k from the LS15 padded backtest. Dev rho quantiles: 10% 1.00, 50% 1.08, 90% 2.28; kappa grid from dev quantiles (0.081, 0.424, 1.279). All six settings qualified; the rule picked a_max 0.6, kappa 0.081 (dev c -0.018, max +0.015, Q 0.658).
## Test (12 cells)
ROUTER: c <= +0.02 in 10/12, worst +0.052, mean c -0.0715, mean Q 0.570, Q<=0.80 in 83%. Fixed a=0.4 on the same tail: mean c -0.0782, mean Q 0.498.
- G1 COST: FALSE (10/12 < 11; worst +0.052 > 0.04).
- G2 REALISM: FALSE (83% < 85%; mean Q 0.570 > 0.498+0.05).
- G3 FEATURE INFORMATIVE: TRUE. Spearman(rho, per-window log MAE ratio of projection vs tail) = -0.552 on test windows (cost falls as rho rises, as H-base-rel predicts). Caveat: dev windows give -0.079, so the strong correlation is a test-set pattern, partly confounded by dataset and by base structure (rho=1 whenever the base member is the best one).
- G4 BEATS FIXED a: FALSE (mean c +0.007 worse, Q +0.07 worse).
- G5 BEATS MATCHED-COST FIXED a: FALSE (1/12). At the router's own cost the fixed-a frontier on the same tail has lower Q in most cells (e.g. solar/net Q 0.69 vs 0.72 frontier is close; electricity/seasonal 0.90 vs 0.77).
- G6 SEASONAL-BASE CELLS: FALSE (electricity +0.020, solar +0.052, traffic +0.007; two of three within +0.02 but solar misses and Q hits 1.00 there).
## Reading (decision rule: G1 false and G3 true)
Observation: the feature carries information about where projection costs MAE (large negative correlation on test), but the dose map built from it gives up more realism than it saves cost; at equal cost it is dominated by a plain smaller fixed dose in 11/12 cells. Where it works, it works by lowering the average dose: electricity/seasonal c +0.053 -> +0.020 but Q 0.62 -> 0.90.
Hypotheses after LS17: H-base-rel partly supported as a diagnostic (G3) but not as an operational gain (G5); H-flat favoured for the operator. Solar/seasonal remains unfixed because the selector tail itself costs +11.8% there.
Alternatives: (1) correlation reflects dataset and base-identity confounding, not a window-level mechanism (dev -0.08 vs test -0.55); (2) a different dose map (nonlinear, or not zero at rho=1) could do better; (3) the failure region is irreducible for strongly periodic bases.
Confidence: high that the LS17 router fails its operational readings; low-to-medium that rho is informative at window level (one split, confounded).
## Decision
Stop router attempts: spread gate (LS12), backtest selection (LS15, accuracy only), base-quality routers (LS16, LS17) all fail to beat a plain fixed dose at matched cost. Report the fixed-dose frontier and the seasonal-base failure region as the honest limitation.
