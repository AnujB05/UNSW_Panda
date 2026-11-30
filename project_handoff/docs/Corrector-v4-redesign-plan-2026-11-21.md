# Corrector v4 redesign: pre-stated plan (2026-11-21)

Status: PLAN ONLY. Nothing built or run. Rules below are fixed before any result.

## 0. Why redesign (evidence, with confidence)
- Observation (confirm11, 10-12 dev chaotic systems, one run): deployed corrector (sigma0=12 "acal") ignores Panda's chunk and uses 32 of 512 context samples. Free hybrid h4_iaaft beats it on D_stsp 10/10, D_H 10/10, kl_rg 9/10, cd_err 9/10. Single-factor fixes (level guidance, speed aug, closed-loop spectral fine-tune, corrector-tail after Panda prefix, NVAR) did not clear the bar.
- Inference: the object is a short-window conditional generator, not a corrector. High confidence (follows from the sampler setting).
- Candidate causes (none isolated): (1) conditioning too weak (32 samples cannot identify system; ridge R^2 ~0 pooled vs 0.3 in-context); (2) pooled prior is a mixture of ~52 systems; (3) chunk-AR design accumulates level/spectral drift; (4) never trained on Panda's error distribution (only matters at small sigma0; cannot explain deployed failure). Medium/medium-low/medium-low/low.
- User concern (valid): for non-chaotic data pointwise accuracy matters, not just distributions. Distribution-only correctors (h4_iaaft style) are predicted to do badly on MSE/MAE. Prediction, untested.

## 1. Definition: what counts as a corrector
P1 Depends on the forecast; identity limit (perfect forecast -> output = forecast).
P2 Do-no-harm: MSE/MAE at horizons not worse than raw forecaster beyond seed spread.
P3 Changes the forecast only where context evidence says it is off.
Anything failing P1 or P2 is reported as a generator, not a corrector.

## 2. Design (hypothesis, not tested)
Window object = 512 context + H horizon. Prior p(window) (unconditional diffusion/EDM over whole windows, per-channel, normalised by context stats). Forecaster enters as a soft observation of the horizon part:
 y* = argmin_y [ -log p(y | context) + sum_h lambda(h) (y_h - f_h)^2 ]
lambda(h) large at short horizon, decaying with h. Two read-outs: MAP/posterior-mean (for MSE/MAE), posterior samples (for CRPS, distributional metrics). Implementation via guided/inpainting sampling (context clamped, forecast as guidance), and as a TSDiff-style energy refinement variant.
Literature support (checked): TSDiff (arXiv 2307.11494) shows unconditional prior + inference-time refinement of a base forecast, trained per dataset, evaluated by CRPS on short horizons. NOT shown there: invariant-measure preservation or zero-shot across systems. ECHO (arXiv 2610.16433, read): corrects frozen TSFMs via retrieved analogues + spectral residual from past errors, ETT/Weather/Electricity etc, context 512, H=64 main, 96-720 for TimesFM 2.5 only; claims MSE down in 45/45 settings (macro -5.6% to -14.4%), MAE gains small at long horizon (-0.6 to -1.3%); AnalogE pretrained on 50k cross-domain examples (zero-shot downstream), RecentE is per-dataset and online. So an MSE-level corrector for frozen TSFMs on ETT/Weather EXISTS; our novelty cannot be "first corrector". Distributional/long-rollout repair for chaotic systems is not covered there (not verified exhaustively).
Perplexity brief claims verified: PDE-Refiner says pushforward "does not improve performance in our setting" (true). Unverified by us: Diffiner, CorrDiff/DiffCast descriptions, EFC, SDEdit/RePaint/DPS details, "no prior EDM-in-DCT corrector" (absence from one search, low confidence).

## 3. Experiments

### E-A: three-mode conditioning ablation (chaotic dev systems, same Panda prefix, same metrics)
Identical DCT-EDM backbone family, trained on real trajectories:
 (i) current 32-sample generator; (ii) full-512-context conditional generator (attention/conv summary of context, not concatenation); (iii) forecast-conditioned (Panda chunk + context), small sigma0, sampled residual.
Seeds: >=3 per mode. Seed-spread references from confirm11: D_stsp 0.21, D_H 0.024, kl 0.42.
Pre-stated readings:
 - (ii) or (iii) beats (i) by > seed spread on D_H AND D_stsp on >=70% systems -> conditioning is a bottleneck.
 - None moves -> pooled prior / AR design is the bottleneck; stop this redesign line, report negative.
 - Any "method" claim also needs to beat h4_iaaft (D_stsp 7.13, D_H 0.065, kl 1.13, cd_err 0.49) on all four metrics on >=70% systems with copy ratio >= 0.5.

### E-B: guided-window corrector (design in section 2) on chaotic dev systems
Arms: lambda(h) schedules {constant-high, exp decay with tau in {1,2,4} chunks, zero (pure generator)}, MAP vs sample read-outs. Same bar as E-A. Tune only on DEV systems; test split touched once per frozen candidate.

### E-C: non-chaotic real data harness (ETTh1, ETTh2, ETTm1, Weather; Electricity if time)
Protocol: context 512, horizons 96/192/336/720, report per dataset x horizon, never pooled. Standard splits (60/20/20 ETT, 70/10/20 Weather; verify against ECHO/Chronos protocol before running). Normalise with context stats per window (same as chaotic pipeline); also report per-dataset-standardised MSE/MAE for comparability with literature (check which one the cited papers use).
Metrics: MSE, MAE (primary here), CRPS (samples), spectral Hellinger, ACF error, marginal W1/KL, rolling-variance error. Distribution metrics at 1024+ steps only where rollout is meaningful.
Baselines: raw Panda, persistence, seasonal-naive, parrot, h4_iaaft-style tail, in-context ridge/linear corrector, DLinear (if cheap), calibration-only Panda, current v2/acal corrector, ECHO-style analogue correction as a stretch.
Pre-stated rules:
 - Do-no-harm: corrected MSE and MAE <= raw Panda + seed spread on >=70% of dataset x horizon cells; if worse on >30% of cells, design fails P2.
 - Gain: must beat calibration-only Panda and parrot on at least one metric family, else adds nothing.
 - Report losses as prominently as wins.

## 4. Cheap cached follow-ups (no new training), run first
- Count series with D_stsp > 10.5 (ceiling ~11.7 is inferred, not verified) to see if ceiling hides effects.
- Oracle router including NVAR arms; NVAR gate rule fixed in advance.
- Measure MSE/MAE of existing corrector arms vs raw Panda at 96-720 (never measured; tests P2 on chaotic dev set).

## 5. Compute and order
CPU laptop. ~10 min per 1M-param model at 12k steps; window prior over 640 steps likely 2-4x. Order: section 4 -> E-C harness with baselines only (no corrector) -> E-A -> E-B. Re-run dry check after every edit.

## 6. Framing risks (reviewer view)
- ECHO already shows frozen-TSFM correction gains on ETT/Weather; method novelty claim must be about distribution/long-rollout repair or zero-shot design, and only if E-A/E-B succeed.
- Diagnostic/benchmark paper (what corrector fails and why, negative results with controls) has stronger current support than a method paper. Discuss with Prof. Salim.
- Single run, 10-12 dev systems: all current conclusions are medium confidence at best.
