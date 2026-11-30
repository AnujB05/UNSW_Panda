# LS8b pre-registration: where does the oracle gain come from, and is it predictable? (written BEFORE any LS8b number)
Date 2026-11-28. Follows LS8a-findings (oracle projection recovers large Q gains on ETT/weather, small on chaotic; DPOPT invalid). Input: second outside review (ChatGPT) triaged in chat: adopt Proposals 1-2 and the residual-predictability diagnostic; reject ensemble-median ECC for now. Same data/protocol conventions as LS7a/LS8a (train pool -> fit, stop pool -> select, eval sets -> report; one seed; dev data only; 3% noise convention; ratios to R = unmodified B tail; Q = sqrt(psd*marg); c = mae720 ratio - 1). Runs in the cloud container (no Panda inference needed; all inputs are stored forecasts).

## Questions
Q-A: which components of the TRUE future's statistics (level, scale, standardised marginal shape, spectral shape) carry the oracle gain of projection, and do they interact?
Q-B: which of those components are PREDICTABLE at forecast time from the context and R, better than context / R / dataset-constant baselines?
Q-C: does a projection that uses only the predictable components beat a fixed blend at matched hyperparameter budget?
Competing hypotheses for the ETT/weather oracle gain: H-level (future level differs from context), H-scale, H-shape, H-spectrum, H-leak (gain mostly realisation-specific noise in the true periodogram/histogram, not reachable), H-interaction.

## Part A: oracle decomposition (no training, no selection)
Projection with explicit targets, project3(init = R tail, tq, amp, 40 iterations) which must equal project2 when given the context targets (unit test). Target tail n = 384.
Factors: L level (mean), S scale (std), M standardised marginal shape (sorted standardised values), P spectral shape (amplitude spectrum normalised to unit non-DC power, scaled by n*sigma). tq = mu_L + sigma_S * u_M; amp = shape_P * n * sigma_S; amp[0] = |tq.sum()|.
Levels: L,S,M in {context, oracle}; P in {context-exact, context-smooth, oracle-exact, oracle-smooth} (smooth = 9-bin boxcar on power). 2x2x2x4 = 32 arms, strength a=1 (pure projection). Extra diagnostic arms: oracle amplitude + R phases (no rank remap), R amplitude + true phases, both with the same irfft. Oracle = uses the truth; never a corrector.
Readings (per type C, E, W; eval sets pooled; type E = ETT sets, W = weather, C = T1):
- A-REPLICATE (validity): all-oracle-exact arm within |dQ| <= 0.02 and |dc| <= 0.01 of LS8a POR (C Q 0.251 c +0.096; E 0.127 / -0.089; W 0.219 / -0.165), and the all-context arm within the same tolerance of PROJ (BLEND_1.0). Failure voids Part A.
- A-COMPONENT: a factor CARRIES the gain if its single-factor oracle arm (others context-exact) recovers >= 50% of (Q_ctx - Q_all-oracle) and, where the all-oracle arm lowers c by >= 0.02 vs context, also >= 50% of that c reduction.
- A-INTERACTION: flagged if |(Q_ctx - Q_all) - sum of single-factor gains| > 0.3 * (Q_ctx - Q_all).
- A-SMOOTH: smoothing matters if context-smooth vs context-exact differs by >= 0.03 Q; the oracle gain is "population-level" if oracle-smooth recovers >= 80% of oracle-exact's gain (otherwise H-leak is a serious competitor).
- A-PHASE: report psd, marg, mae of the amplitude/phase arms; no gate.

## Part B: predictability leaderboard (train -> stop -> eval)
Targets (true future tail vs context, all in context-standardised units): T-level (mean offset / context std); T-scale (log std ratio); T-shape (standardised quantiles at 0.1..0.9, 9 values); T-spec (log power fractions in 8 geometric bands of 1..192); T-rough (log std of first differences / std). Residual diagnostics e = y_tail - R_tail: RES-logstd, RES-mean, RES-acf1.
Baselines: ctx (context value of the same statistic, 0 for offsets/log ratios), R (statistic of R's tail), last-128 context window, linear-trend extrapolation (level only), dataset constant (train-pool mean of the target). Models (budget <= 5 configs each, chosen on the stop pool): Ridge alpha in {0.1, 1, 10, 100, 1000}; small MLP hidden in {(32,), (64,64)} x L2 in {1e-3, 1e-1}, random_state 0. Features: context features (KK.feats on standardised context) + R-tail features (quantiles, log band spectrum, mean, std, difference std, in context units) + their differences from context.
Reading B-PREDICTABLE (per type, per target): the stop-selected model beats ctx, R and dataset-constant baselines each by >= 10% relative MAE reduction on the eval windows, with the paired bootstrap (resampling eval series) 2.5th percentile of the reduction vs ctx above 0. Gate for Part C is decided on the STOP pool (same 10% rule, no bootstrap) to avoid eval peeking.
If no component passes for a type: report NO-PREDICTABLE-COMPONENT (a result, not a failure).

## Part C: predicted-target projection vs matched blend
Arms: PRED_all (all gated components of that type replaced by predictions; others context), PRED_L/S/M/P (single gated components), each blended with R: Z = (1-a)R + aP_pred, a in the SAME 8-point grid {0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0} as the comparator BLEND8 (context targets). Equal budget: 8 configs each; no cross-family selection (each family compared to BLEND8 separately; primary family = PRED_all).
Selection exactly as LS7a: per type and cost cap (C 0.05/0.10/0.15; E, W 0.01) pick the a on the stop pool with c <= cap and P-INC, P-AC ratios <= 1.10 minimising Q (ties within 0.005 -> smaller a); report on eval.
- C-BEATS: PRED_all selected point has Q lower than BLEND8's selected point by >= 0.03 on eval with c <= cap + 0.01 on >= 2 of 3 types (C cap 0.10, E, W).
- C-RECOVERY: for each gated component, rho = (Q_ctx - Q_pred)/(Q_ctx - Q_oracle) at a = 1, reported only where Q_ctx - Q_oracle >= 0.05.
- C-SAFE: PRED_all P-INC and P-AC ratios at the selected point not > 1.10x BLEND8's.

## Controls / sanity
Context-target arm of project3 equals project2 numerically; a=0 equals R exactly; per-set and per-series (grp) values saved, bootstrap over series not windows; metrics code is a verbatim copy of gap_check.metrics + dn_ls2.probes.

## Caveats stated now
Oracle arms leak the truth and the true periodogram/histogram contain realisation noise; E/W eval sets are not clean held-out and have been read repeatedly across LS5-LS8, so any positive result needs confirmation on the untouched test split before a claim; one seed; eval series counts are small (T1 ~ tens, ETT 4 sets, weather one set), so bootstrap CIs will be wide; Panda base only; features may be partly redundant with R's inputs; a null in Part B means "not predictable with these small models/features", not "unpredictable".
Falsifiers: if no single component carries the oracle gain and the all-oracle gain is sub-additive (interaction), the component framing is wrong; if smoothed oracle spectra recover little of the exact-oracle gain, the oracle gain is mostly realisation noise (H-leak).
