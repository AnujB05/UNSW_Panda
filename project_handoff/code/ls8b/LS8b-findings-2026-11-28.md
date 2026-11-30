# LS8b findings (2026-11-28)
Pre-reg: LS8b-preregistration + amendment A1 (degenerate-window fix; first B/C run discarded; Part A unaffected). One seed, dev data, E/W eval sets are NOT clean held-out (read repeatedly LS5-LS8). Oracle arms use the true future (leak) by design.

## Part A: which target component carries the oracle gain (OBSERVATION)
Replication of LS8a oracle POR passed on C/E/W. Oracle-all Q / ctx Q: C 0.251/0.339, E 0.127/0.463, W 0.219/0.868.
Single-component oracle gain as % of total Q gain (L=level, S=scale, M=marginal shape, P=spectrum):
- C: L 10, S 2, M 11, P 9 (no single carrier; L+S+M jointly 92%)
- E: L 38 (also c: 0.043 -> -0.046), S -1, M 0, P 4; L+S+M 85%
- W: L 31 (c 0.027 -> -0.088), S 7, M 1, P -2; L+S+M 96%
Interaction |total - sum singles|/total = 0.68 / 0.59 / 0.63 -> flagged on all types (components are not separable).
Smooth (9-bin) oracle targets recover 80% / 96% / 99% of exact-oracle gain -> gain is population-level shape, not fine spectral detail (C borderline).
Phase vs amplitude: R amplitude + true phase gives c -0.10 on all types (MAE) but Q ~0.85-0.95; true amplitude + R phase gives psd 0.13-0.61 but c +0.08..+0.15. So psd deficit is amplitude; MAE information is phase/level. 

## Part B: can the components be predicted from context? (OBSERVATION)
Gate: stop error <= 0.9 x min(ctx, R, const baselines). Gated components: C none; E none; W shape, spectrum. Level and scale are not predictable better than ctx/const on any type. E shape/spec beat the ctx baseline but not the dataset-constant baseline by 10%.

## Part C: does a predicted target beat the plain blend? (OBSERVATION)
C, E: NO-PREDICTABLE-COMPONENT, so C-BEATS cannot be satisfied.
W (cap 0.01, selected on stop): BLEND8 test Q 0.810; PRED_M 0.817; PRED_P 0.833; PRED_all 0.832. dQ vs blend +0.007/+0.023/+0.022 (needs <= -0.03) -> C-BEATS FAIL. Recovery rho at alpha=1: -0.016/-0.040/-0.052 (negative: predicted targets are worse than context targets).

## Readings
- Bottleneck is real in oracle terms (gap Q C 0.09, E 0.34, W 0.65) but it is mostly the unobservable-from-context level plus joint marginal; the part that is predictable from context is small (confidence Medium; one seed, small number of series per type).
- Alternatives for the null: (1) level/scale of the future are genuinely unpredictable beyond context (fundamental); (2) predictors underpowered (few series, context-only features, small MLP/Ridge); (3) oracle gain largely tautological leak (true marginal makes marg ~ trivially good), so the gap overstates what is achievable; (4) selection on stop pool noisy with one cap for E/W.
- Not established: that no information source could predict the target; only that these features/predictors did not.
- Falsifier of reading (1): a predictor using a different information source (cross-series pretraining, covariates, forecaster hidden states) beating const baseline on level.
