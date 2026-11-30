# LS10 pre-registration: is reshape-and-mix a base-agnostic corrector? (2026-11-29; written before any LS10 number)
## Claim under test (frozen wording)
"Applied to the long-horizon tail (steps 385-768) of ANY of several base forecasters, projection-onto-context-statistics plus a linear mix (a) improves spectral and marginal realism by a clear margin, (b) costs at most a few percent MAE on real data, (c) does so better than cheap alternative fixes, and (d) improves at least one event-level downstream metric."
The corrector is the projection + mix operator ONLY. The rollout net is one BASE among several, not the corrector.
## Bases (each yields a 768-step chained rollout; chunk 128, hand-off 384)
B1 Panda (cloud chains; stored). B2 seasonal mean (3 periods; real-data groups only; meaningless on chaotic). B3 chained ridge forecaster (S.fit_G, per assigned type, trained on that type's training windows; real-data groups only). B4 rollout net: assigned RO_S_E/W seeds 0,1,2 on real data (E for ETT/electricity/traffic, W for weather/solar, as in LS9c); on chaotic, B4 = RP_S_C seed 0 (Panda-anchored net, as in LS9a). B5 Chronos-T5-small (SECONDARY: run last, if feasible within ~4 h of cloud CPU, real-data groups only, median of 5 samples, chained; if not completed the claim is stated for B1-B4 and "Chronos not tested").
## Data (frozen; all windows already seen once as zero-shot eval, nothing tuned on them in LS10)
Groups: chaotic-test (29 systems, 348 windows), ETT (4 sets pooled), weather, electricity, traffic, solar (20 series x 8 windows each; windows as LS9c). Exchange rate: reported, excluded from all K readings (no power). Series-level geometric means; bootstrap CIs over series.
## Operators (all with the SAME frozen strength a = 0.4; the a-grid {0.1,...,1.0} is reported as a frontier)
OURS: IAAFT-style projection '000a' (context rank/amplitude statistics, keep base phases) then (1-a)R + aP.
Cheap competitors, each blended with the same a-grid: C1 std-rescale (rescale deviations of the base tail around its mean so std equals the context std); C2 marginal-only (rank-remap tail onto context quantile function, order kept); C3 spectral-only (replace tail amplitudes by context's smoothed amplitudes, keep base phases, no rank step); C4 noise injection (add Gaussian white noise so tail std matches context std).
## Metrics
Existing: mae720, psd, marg, spread, p_inc, p_ac (ratios to the base, Q = sqrt(psd*marg), c = mae720 ratio - 1).
Downstream (event-level, tail 385-768, normalised units, thresholds from the CONTEXT only): DS_peak = mean(|max pred - max true|, |min pred - min true|); DS_exc = mean(|frac(pred > ctx q90) - frac(true > ctx q90)|, |frac(pred < ctx q10) - frac(true < ctx q10)|); DS_ramp = |q95(|x[t+6]-x[t]| pred) - q95(...true)|. Secondary, descriptive: F1 of top-decile membership by timing.
## Readings (a cell = base x dataset group, real data)
K1 REALISM: Q (OURS vs own base, a=0.4) <= 0.80 in >= 90% of cells.
K2 COST: c <= +0.02 in >= 90% of cells and no cell > +0.05; chaotic cells (B1, B4): c <= +0.05.
K3 BEATS CHEAP FIXES: at matched cost (Q interpolated on each method's a-frontier at c = +0.02; if a method never reaches c = +0.02, use its a = 1.0 point), OURS Q is lower than that of each of C1-C4 by >= 0.03 in >= 60% of cells, per competitor. A competitor that fails this is named; the claim then narrows to "any of OURS and that competitor".
K4 DOWNSTREAM: for each of DS_peak, DS_exc, DS_ramp, OURS/base geometric-mean ratio <= 0.90 in >= 4 of the 5 real-data groups (pooled over B1-B4 by median ratio per group) AND the top-decile F1 is not worse than -5% relative.
K5 SEEDS: for B4 on E/W groups, K1 and K2 hold in each of seeds 0, 1, 2.
Priors stated now: K1 80%, K2 55%, K3 45%, K4 40%, K5 70%, all of K1-K5 15%.
## Decision rules
All K1-K4 true: corrector claim supported (dev-grade; one Panda, one operator family, public datasets). K1, K2 true and K3 false: the realism gain is real but a cheaper operator gives it; the paper is about that fact. K4 false: realism gain does not translate into the event metrics tested; claim is metric-level only. K2 false in some bases: state which bases the mix hurts. Anything else: reported as observed, not reinterpreted.
## Alternative explanations to examine if K1-K3 hold
(1) Gains come from restoring variance alone (C1/C4 would then match). (2) Gains come from the marginal rank-remap (C2). (3) Realism metrics are saturated by smooth bases (Q gain overstates); check against spread and DS metrics. (4) Context-statistics reference fails when the series is non-stationary (look at ETTh2, weather, exchange).
## Caveats stated now
Deterministic bases (Panda, seasonal, ridge, Chronos) have no seed variation; only B4 has seeds. One Panda. Series within a dataset are correlated. Eval windows are reused across LS9 and LS10 (no new tuning, but exposure). a=0.4 is a compromise from LS9, not tuned per base. DS metrics were chosen after the ChatGPT literature review and before any DS number; they are proxies, not a decision-level simulation. Chronos subset may be incomplete. K3's competitors are a short list of cheap fixes, not an exhaustive search.
