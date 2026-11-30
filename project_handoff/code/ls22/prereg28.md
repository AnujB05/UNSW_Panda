# LS28 pre-registration: final decision-usefulness battery (before any LS28 number), 2026-11-29
Purpose: judge the projection (V0 = deployed) and the level-preserving variant (V1; defined in LS27) on a FIXED battery of decisions, so no single task decides. Same forecasts/windows as LS25-27 (FB v1 tail, steps 385-768, context-sd units). NOT confirmatory: windows were reused in development; ETTm and fresh datasets are unavailable. Primary datasets: electricity, traffic, solar (equal weight per dataset). ETTh1, ETTh2, weather = consistency check.

## Arms
A base forecast; D variance-matched; M max-matched (LS25); V0 deployed (0.6F+0.4P); V1 level-preserving (P - mean(P) + mean(F)). Oracle = truth. No other variants.

## Battery (six tasks, one asymmetric cost each, under-forecast 5x over-forecast; fixed now)
T1 peak capacity: K = max z; target max y.
T2 reserve: K_t = z_t + 0.5 (per-step cost, mean over t).
T3 storage range: S(z) = max cumsum(z) - min cumsum(z); target S(y).
T4 overload duration: threshold = context 90th percentile; D(z) = longest run of steps above it; target D(y).
T5 ramp reserve: R(z) = max_t |z_{t+24} - z_t|; target R(y).
T6 level-free fluctuation: range (max - min) of the tail after removing its own mean; target the same for y.
(T1-T3 repeat LS25-27; T4-T6 are new.) Sensitivity only: T2 with margin 0 and 1; cost ratios 2 and 10.

## Statistic
Relative cost reduction of an arm vs a comparator = 1 - mean cost(arm)/mean cost(comparator), per dataset, averaged over the three primary datasets; cluster bootstrap over series (2000), 95% CI.

## Readings (frozen)
B1 NO-HARM: V1 is adopted as the realism-stage form only if on the primary datasets no task has cost reduction vs A below -2% (point estimate) AND on the dev datasets no task below -5%.
B2 REALISM KEPT: Q(V1) <= Q(V0) + 0.05 (LS27 measure).
B3 VALUE BEYOND RESCALING: a task counts if V1 beats BOTH D and M by >= 5% with CI excluding 0. Claim 'distributional structure adds decision value' only if >= 2 of 6 tasks count, at least one of them T4, T5 or T6 (shape tasks), and the same sign on >= 2 of 3 dev datasets.
B4 If B1 fails, V1 is not adopted and the deployed projection is reported with its measured harm table. If B3 fails, the report states that no decision value beyond rescaling was demonstrated.
Report V0 in the same table. No change to tasks, thresholds or arms after seeing results; deviations listed.
