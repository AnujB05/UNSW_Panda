# NC1: does the statistics projection (P1) work on non-chaotic data (ETT, weather)? Pre-registration, written BEFORE any NC1 number
Date 2026-11-27. Dev data only (lane eval sets: ETTh1/h2/m1/m2 + weather, identical windows to the lane run); test split untouched. No training. Seed 0 of the specialist regression correctors RP_S_E (ETT) and RP_S_W (weather) as B.

## Why (user's goal: a common mechanism)
User position: one mechanism, regression + denoiser, both kept on every series type; on non-chaotic series MAE (regression) matters as well. On chaotic series the projection tail (B/Panda phases + context marginal/spectrum) gave marg 0.19x, spread 0.98, MAE h720 1.13x B (G1/P1, C1/P2). Question here: is the same projection harmless and/or useful on non-chaotic series, so that a single learned denoiser could reproduce it everywhere? Or must the behaviour depend on the series (gate)?

## Theoretical expectation (a hypothesis, not a result)
For a Gaussian-like forecast with correlation rho to the truth (equal-variance scaling a): MSE ~ sigma^2 (a^2 - 2 a rho + 1). Restoring full variance (a=1) costs 2-2rho versus the optimal 1-rho^2 at a=rho. Cost is large when rho is small (chaotic tail, e.g. rho 0.1) and nearly zero when rho is high (rho 0.9: 0.20 vs 0.19). So the projection should be cheap in MAE where B is skilful and costly where it is not, i.e. the opposite sign of its distributional benefit. This is an approximation (Gaussian, MSE not MAE, stationarity); ETT trends/level shifts can break it (context statistics need not equal future statistics).

## Design
For each dataset (ETTh1, ETTh2, ETTm1, ETTm2, weather): B = chained RP_S_t rollout (768 steps, 6 chunks); arms: B; P1_B_s for s in {256, 384} (B for s steps, then B's chain tail projected onto the context's marginal/spectrum, 40 IAAFT iterations, B phases kept, exactly as dn_chaos6.project); R_s random-phase control (same projection, random phases); P1_B_384_c256 (exploratory: statistics from the last 256 context steps, to test the stationarity assumption). Metrics as before (MAE h96/192/336/720 in context-sd units, psd, marg, spread, VPT), per-window then per-series then type-level; ratios to B per series; geometric mean; series-bootstrap CIs (2000). Report per dataset and per type (E = 4 ETT sets, W = weather).
Additional: per-series correlation rho between B's tail (steps 384-768) and the truth; Spearman correlation across series of rho with log(MAE720 ratio P1_B_384 / B).

## Pre-registered readings (type-level, P1_B_384 and P1_B_256 each; 3% = noise convention)
- NC-MAE-OK: MAE h336 and h720 ratios to B <= 1.03.
- NC-DIST-GAIN: psd ratio to B <= 0.8 OR |log spread| smaller than B's by >= 0.15; and marg ratio <= 1.0.
- NC-COMMON: both hold -> the same projection mechanism is safe and useful on this type.
- NC-TRADEOFF: DIST-GAIN holds, MAE-OK fails -> type-adaptive behaviour is needed (a gate/learned shrinkage), supports a learned denoiser/gate.
- NC-NOGAIN: MAE-OK holds, DIST-GAIN fails -> harmless but unneeded (B's distribution already ok; consistent with lane D-SKIP).
- NC-HARM: MAE-OK fails and DIST-GAIN fails -> projection should not be applied on this type.
- RHO-THEORY: Spearman(rho, log MAE720 ratio) <= -0.3 across series (higher skill -> smaller cost). Pooled E+W and per type; with <40 series per type and overlapping windows this is weak evidence either way.
- STATIONARITY: P1_B_384_c256 differs from P1_B_384 by > 3% in MAE h720 or > 20% in psd -> context-window choice matters (reported, not a pass criterion).
Priors stated now: NC-MAE-OK E 40%, W 40%; DIST-GAIN E 60%, W 50%; NC-COMMON <= 25% per type; RHO-THEORY 55%.

## Caveats stated now
Seed 0 of B; Panda chain variance between processes ~0.6% (effects < 3% = noise); 8 overlapping windows per series, one 4-month ETT test slice; weather single dataset; B here is a Panda-anchored regression corrector (RP), not the seasonal-mean baseline that beats Panda at long horizons (gap_check); seasonal_mean is NOT in this comparison (projection vs B only), so NC-MAE-OK says nothing about beating the seasonal bar.

## Consequence for the denoiser plan (stated before data)
If NC-COMMON holds on both types: a single projection-like denoiser is a reasonable common mechanism; train it on mixed chaotic + non-chaotic windows. If NC-TRADEOFF/HARM holds on a type: the learned mechanism must adapt per series (conditioning on context statistics or rho-like skill), and the mixed-training test must show per-type behaviour (projection-like on chaotic, near-B on skilful non-chaotic).
