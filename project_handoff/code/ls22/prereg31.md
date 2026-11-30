# LS31 pre-registration (2026-11-29): three demonstrations of usefulness under fair measures

Data: six development datasets (ETTh1, ETTh2, weather, electricity, traffic, solar; LS24 windows) = primary; LS29 data (Beijing, Melbourne) = replication with identical frozen arms, one run (they were seen in LS29/LS30b, so this is a replication, not clean confirmation). No tuning anywhere; no arm added or removed after seeing numbers. Fresh-data confirmation is a later step (LS32).
Basis: LS30 (amplitude rule CM1 beats realism on path tasks; matched noise equals ramp gain), Perplexity check (proper scores, cost-ratio sweep, context baseline, dependence-aware inference).

## Arms. F = FB tail (LS24, tau .2644, frozen). Delta = V1 - F (V1: level-preserving projection, a = .4, frozen).
Point: F; V1; CM1, CMV (LS30 definitions); N (F + iid noise, std = std(Delta) per window, seed 0).
Ensembles of K = 50 (tail steps 385-768): E_F deterministic F (one member); E_R = F + phase-randomised Delta (as LS30 ENSQ); E_N = F + iid Gaussian noise with std = std(Delta) per window (same variance as E_R, no temporal structure; control, not deployable because it uses Delta); E_B = context blocks (384 consecutive context steps, starts spaced evenly over 0..128; forecast-free, deployable baseline).

## U1. DISTRIBUTION (proper scores on the 384-step tail, per window then per-series mean)
CRPS per step averaged over steps (E_F: CRPS = MAE); energy score (L2 over steps); variogram score p = 0.5 over pairs (t, t+lag), lags {1, 2, 4, 8, 16, 24, 48, 96}, equal weights. Skill = 1 - score/score(E_F); also vs E_N and E_B.
U1 pass if all three: (a) E_R CRPS skill vs E_F >= 2% with CI > 0 pooled; (b) E_R variogram score beats E_N by >= 5% with CI > 0 pooled (temporal structure matters); (c) E_R CRPS beats E_B by >= 2% with CI > 0 (forecast adds beyond context blocks). Report each separately; no combined claim unless all three.

## U2. PERSISTENCE-DEPENDENT DECISIONS (new tasks on the same asymmetric cost, cu = 5 under-forecast : 1)
T7 dip duration: longest run with z < context 10th percentile. T8 ride-through energy: maximum over runs of sum of (q25(context) - z)+ within a run below q25. Decision value for ensembles = 5/6 quantile of the statistic over the K scenarios; point arms use the statistic of the path.
Comparators: F, V1, CM1, CMV, N, quantile of E_N, quantile of E_B. 
U2 pass if the E_R quantile beats EVERY comparator by >= 5% with CI > 0 on at least one of T7, T8 pooled AND in >= 4 of 6 datasets individually (point estimate; 2 of 2 on the replication).

## U3. DECISION VALUE CURVE OF THE ROUTED v1 OUTPUT
Routing frozen now from LS30: pointwise reserve (T2) -> F; T1, T3, T4, T6, T7, T8 -> CM1; T5 (ramp) -> V1. Cost ratios cu in {1, 2, 5, 10, 20} (quantile q = cu/(1+cu)). Value = 1 - cost(routed)/cost(F); also vs the forecast-free E_B quantile (climatological reference).
U3 pass if routed beats F by >= 10% with CI > 0 at every cu on >= 5 of the 7 path tasks (T1, T3, T4, T5, T6, T7, T8), pooled. The comparison with E_B is reported, not a pass/fail: if E_B is better, the corrector's decision value is not forecast-specific.

## U0. VALIDITY OF THE BATTERY (descriptive; run first)
Raw member tails (Panda, ridge, net, seasonal) on T1-T8 and mean mae720; within each dataset Spearman rank correlation between member MAE and member cost per task; battery 'responds to forecast skill' if the median over tasks of the mean within-dataset Spearman >= 0.5. If not, U2/U3 are reported but flagged: the battery cannot discriminate forecast quality.

## Inference
Series-level cluster bootstrap (2000), equal weight over datasets; windows overlap (8 per series), so effective n is series. One run, one seed.
## Declared limits
Dev windows reused; E_N uses Delta (control only); E_B ignores F by design; routing was fixed from LS30, which used the same dev data; variogram weights equal, p = 0.5 only; no optimisation-based dispatch (VSS) yet.
## Outcome map
U1 true: realism gives distributional value beyond spread and context blocks. U2 true: temporal structure gives decision value where memory matters. U3 true: the routed v1 output is decision-useful across cost ratios (value may be amplitude, not realism). Any false is reported as failed.
