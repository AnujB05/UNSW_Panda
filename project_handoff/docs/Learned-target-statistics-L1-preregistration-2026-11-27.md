# L1: learned target statistics + hard projection (one mixed head across chaotic / ETT / weather). Pre-registration, written BEFORE any L1 number
Date 2026-11-27. Dev data only; test split untouched. Seed 0, one head per configuration. Follows NC1 (fixed projection is close to, but not exactly, a common mechanism: on weather the context statistics overshoot the spread) and C1/P2 (B/Panda phases carry the MAE gain; projection carries the distribution).

## Why this route (decision: user asked for 'the optimal one now')
Of the routes to give a learned component the projection's qualities, this is the one with direct supervision (truth statistics are computable on training windows; no sampler or generative training, which is where D1-D4 and M1 failed), a clean baseline (identity = current projection) and an exact failure to target (statistics of the context are the wrong target under non-stationarity). Bridge-from-projected-source and projection-guided sampling stay as follow-ups on top of it. A router needs a mechanism that behaves per series; this head is a first version of that.

## Design
Projection as before (dn_chaos6/dn_nc): B chain for 384 steps, then the 384-step tail of B's chain is projected (40 IAAFT iterations, B phases kept) onto target statistics: (i) target quantile function, (ii) target amplitude spectrum.
Baseline target statistics = the context's (identity). L1 predicts RESIDUALS to them from the context only (no B, no series id): d_q (33 quantile-level shifts, context-sd units) and d_a (log-amplitude shifts in ~40 log-spaced frequency bands, applied multiplicatively to the length-rescaled context spectrum). Final layer zero-initialised, so the untrained head equals the baseline.
Inputs (context only): quantiles of the context and of its last 256 steps, log band spectrum, quarter means/stds, slope of last 128, last-64 mean/std, autocorrelations at lags 1,2,4,8,16, spectral flatness. Small MLP (2x256, GELU, dropout 0.1), MSE on standardised targets, AdamW, early stopping on held-out windows (series-level stop split), patience 10.
Training windows (length 512 + 768 so the truth tail steps 384-768 exists): 12000 train / 2000 stop per type from the existing lane training-series splits: chaotic C, ETT E (pooled 4 sets), weather W. Heads: MIXED (all three types pooled = the common mechanism) and PER-TYPE (3 heads).
Targets: d_q = quantiles(truth tail) - quantiles(context); d_a = band-mean of [log|rfft(truth tail)| - log baseline amplitude].
Evaluation: existing eval windows (chaotic T1: 42 series; ETTh1/h2/m1/m2; weather), 768-step rollouts with B = RP_S_C / RP_S_E / RP_S_W seed 0. Arms: B; P1_ctx (baseline); P1_c256 (baseline statistics from last 256 steps, exploratory reference); P1_L_mix; P1_L_type. Metrics as in NC1/G1 (ratios to B, series-bootstrap CIs, per type: C, E = 4 ETT sets, W).

## Pre-registered readings
- L1-STATS (does the head predict anything beyond the context's own statistics?): per type, MSE(pred residual - true residual) / MSE(0 - true residual), on eval windows, separately for quantile part and log-amplitude part. HOLDS on a type if both ratios <= 0.90 (mixed head). NULL if both >= 0.97 on all types (context statistics already the best predictor available to this head).
- L1-WEATHER: on W, P1_L_mix meets DIST-GAIN (psd ratio to B <= 0.8 OR |log spread| smaller than B's by >= 0.15, and marg ratio <= 1.0) AND MAE h336, h720 <= 1.03 x B.
- L1-NO-HARM: for each type, P1_L_mix vs P1_ctx: MAE h720 ratio <= 1.02, psd ratio <= 1.10, marg ratio <= 1.10.
- L1-COMMON: mixed vs per-type heads within noise on each type: |log ratio| <= 0.03 for MAE h720 and <= 0.10 for psd. Otherwise 'common mechanism costs'.
- L1-PASS = L1-WEATHER and L1-NO-HARM on all three types and L1-STATS on >= 2 types. L1-PARTIAL otherwise (report which parts). L1-NULL as above.
Priors stated now: STATS holds on W 65%, E 45%, C 25%; L1-WEATHER 40%; NO-HARM 65%; COMMON 50%; L1-PASS 15-20%.

## Caveats stated now
ETT/weather eval windows are later months of the same channels the head trained on (not unseen series); chaotic eval follows the existing series-level split; a head might partly memorise channel identity from statistics; seed 0; B seed 0; MAE vs B only (no seasonal baseline); statistics head sees context only; one projection family; PER-TYPE vs MIXED differ in data size; target noise (a single realisation's band amplitude fluctuates) caps attainable MSE reduction.
