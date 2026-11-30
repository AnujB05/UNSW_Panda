# LS30 pre-registration (2026-11-29): can the realism stage give decision value beyond amplitude, via scenario quantiles? DEV DATA ONLY

Data: the six development datasets as in LS24-LS28 (ETTh1, ETTh2, weather, electricity, traffic, solar; windows of ls24.load). Beijing/Melbourne (LS29) are NOT used: the scenario design was shaped by LS29 results, so they are no longer clean for this question. Confirmation will be a separate pre-registration (LS31) on fresh data. All results here are development-stage, reused windows.

## Question
LS25-LS29: gains in path-statistic decisions come from amplitude restoration (a max-matched rescale M matches or beats the projected path V1 on peak, storage, duration, fluctuation); only ramp (T5) needs spectrum. Per-step reserve (T2) is harmed by the projected path. Do (i) a deployable amplitude rule and (ii) a scenario quantile decision explain or exceed this?

## Hypotheses
H1 (amplitude-only): a deployable calibrated margin (no projection) matches V1 on T1, T3, T4, T6.
H2 (path is the wrong input): sizing at the 5/6 quantile of the statistic over K realistic scenarios beats single-path and rescale decisions on path tasks.
H3 (ramp needs spectral structure): V1 beats iid noise of matched variance on T5.
Alternatives considered: any added variance suffices for ramp (H3 false); the quantile of a context-only scenario cloud is no better than a calibrated margin (H2 false); gains depend on dataset mix.

## Arms (tail steps 385-768; F = FB tail of LS24, tau 0.2644; frozen)
F; V1 (0.6F+0.4 P1, P1 level-preserving projection); M (max-matched rescale of F to V1's own max; non-deployable control); D (variance-matched to V1); N (F + iid noise, std sqrt(max(0, sd(V1)^2 - sd(F)^2)), seed 0; non-deployable control).
CM1 (deployable): F rescaled about its mean by s = clip((max(ctx)-mean(ctx)) / (max(F)-mean(F)), 0.25, 8), i.e. max excursion matched to the context's.
CMV (deployable): rescale with s = clip(std(ctx)/std(F), 0.25, 8).
ENSQ: Delta = V1 - F; scenario_k = F + irfft(|rfft(Delta)| * exp(i phi_k)) with phases phi_k i.i.d. uniform (DC and Nyquist phases zero), K=50, seed 0. Scenario statistics: stat(scenario_k) for the path tasks; decision = the 5/6 quantile (critical ratio cu/(1+cu), cu=5) of the K values. T2: K_t = quantile_5/6 over k of scenario_k,t + r.
Routing of the v1.2 output: pointwise T2 uses the F arm; path tasks use the best of the arms specified by the success rules below. No arm is dropped or added after seeing numbers.

## Tasks and costs
As LS28 (T1 peak, T2 reserve r=0.5, T3 storage range, T4 overload duration, T5 ramp, T6 level-free fluctuation), asymmetric cost 5:1, per-series means, cluster bootstrap over series (2000 resamples), datasets pooled with equal weight (all six); also report PRIMARY (electricity, traffic, solar) and DEV (ETT, weather) subsets.

## Success rules (relative cost reduction, positive = better)
S1 H1 supported if V1 does not beat max(CM1, CMV) (the better of the two, per task) by >= 5% with CI > 0 on any of T1, T3, T4, T6. If V1 does beat on any task, realism has content there beyond amplitude.
S2 H2 supported if ENSQ beats every one of F, V1, M, CM1, CMV by >= 5% with CI > 0 on >= 3 of the five path tasks (T1, T3, T4, T5, T6) pooled, AND on each of those tasks in >= 4 of the 6 datasets individually (point estimate > 0).
S3 H3 supported if V1 beats N on T5 by >= 5% with CI > 0 pooled.
S4 NO-HARM routing: pointwise T2 cost of the routed output = F by construction (reported). Realism-weighted point forecast (V1) T2 harm is reported as the reason for routing.
S5 MAE: report c (mae720 geo-mean ratio - 1) vs seasonal mean for F (FB), the L1 stack, UEC on the seasonal base and the best single UEC base (from LS22/23 files), V1 and V1 at a in {0.2,0.4,0.6} (descriptive). v1.2 MAE part = FB unless a history-fitted UEC base beats FB by >= 2% in median c on >= 4 of 6 datasets, in which case it is offered as an optional with-history mode, not the default. The weight a stays 0.4 (sweep is descriptive; no change).
Outcome map: S1 true & S2 false -> realism adds ramp and distributional shape only; decision claim = amplitude calibration + ramp. S2 true -> scenario quantiles give decision value from distributional realism (to be confirmed on fresh data). S3 false -> ramp gain does not require spectral structure.

## Limits declared in advance
Development windows reused from LS24-LS28; 8 windows per series, correlated; ENSQ scenarios are context-only (carry no timing information); critical ratio fixed at 5/6 (cu=5); sensitivity to cu in {2,10} reported descriptively. No tuning, no variants beyond those listed.

## Amendment 30b (written 2026-11-29 AFTER seeing the dev-data LS30 results, BEFORE any LS30 arm is run on Beijing/Melbourne)
Reason: on dev data the parameter-free deployable rule CM1 beat V1/ENSQ by a large margin on T1, T3, T4, T6. CM1 and CMV have no fitted constants, so they can be checked on the LS29 data without tuning. Caveat: Beijing/Melbourne were seen in LS29 (arms A, D, M, V0, V1 only); CM1, CMV, N and ENSQ have never been run on them, but the LS30 design was written after LS29 so this is a replication check, not a clean confirmation.
Run: identical frozen arms and code (LS30), on the LS29 windows (160 per dataset), no change. Readings: S1, S2, S3 and S4 exactly as above, reported per dataset and pooled (2 datasets, so no >=4/6 dataset rule: 'beats every comparator' must hold in both datasets). One run.
Declared as descriptive of whether the dev finding replicates; not used to change any arm.
