# LS29 findings: clean confirmation of the combined pipeline (frozen v1.1), 2026-11-29

Data: Beijing multi-site air quality (UCI 501; 12 stations x 11 variables, 2013-2017, hourly; 20 series selected by rule from 120 eligible, 12 RAIN series excluded as intermittent) and Melbourne pedestrian counts (City of Melbourne; 102 sensors, 2024-11..2026-11, hourly; 20 series selected from 74 eligible). 8 windows per series (160 per dataset); no parameter fitted on these data; one run. Protocol: LS29a. Manifests: manifest_{beijing,melbourne}.csv.

## Pre-registered readings
- C1 REALISM: PASS. Q(V1 vs A) = 0.576 (Beijing; CI by series .562-.589, by station .564-.585) and 0.563 (Melbourne; .548-.579); median 0.569 <= 0.70, each <= 0.80. Rescales do not reach it (M: .772 / .966; D: .838 / .906).
- C2 NO-HARM: FAIL as registered. T2 per-step reserve (cu5, r.5): V1 vs A = -3.7% pooled [-4.6,-2.8] (Beijing -3.6, Melbourne -3.8), below the -2% bound. The other five tasks are positive vs A (T1 +34.8, T3 +8.5, T4 +26.7, T5 +34.3, T6 +37.4). T2 sensitivity: V1 vs A is negative in all nine cu/r cells (-1.4% to -6.0%), least harm at large reserve r=1.
- C3 DECISION VALUE: PASS on both parts. T5 ramp reserve: V1 beats D by 31.1% and M by 28.1% pooled, with CI > 0 on BOTH datasets (Beijing vs D .309, vs M .267; Melbourne .312, .294); Beijing by-station CI [.273,.344]/[.237,.301]. T1 peak: V1 vs A +34.8%.
- C4 ACCURACY (descriptive): c vs seasonal mean +0.6% (Beijing), +6.8% (Melbourne), median +3.7%, outside the +/-3% band; FB alone (A) is -1.5% / +3.6%; Panda alone +2.0% / +58.8%. Projection adds +2.1% / +3.1% mae720 over A.

## Beyond the pre-registered readings (descriptive, not tested against a threshold)
- Peak capacity: V1 = M (V1 vs M -0.1% [-1.0,+0.9]); the peak gain is the max-matched rescale, as in LS25.
- M (max-matched rescale) beats V1 on level-free fluctuation T6 (-26.7%), overload duration T4 (-5.5%, CI excludes 0; Melbourne -19.8%) and, on Melbourne, T6 (-41.6%). V1 is not uniquely better than a rescale on T1, T4, T6.
- V0 and V1 have identical T5 cost (level shift cannot affect ramps); V1 repairs T3 (+8.5% vs A, V0 -9.4%).

## Confidence and caveats
- Realism (Q) replicates: High on these two datasets (CIs tight, both datasets, rescales do not explain it). But Q is the quantity the projection is built to optimise (distance of tail PSD/marginal to the context's), so it demonstrates the stage does what it targets, not that targets matter.
- Ramp-sizing value replicates: Medium. Both datasets and a station-level CI agree. Untested: the iid-noise comparator (N) was not an arm here; any fluctuation of matched variance might give the same ramp gain, so "context-spectrum structure" is not isolated. Alternative: smooth forecasts under-state 24-step changes; adding variance at any realistic level corrects this.
- Per-step reserve harm: Medium-High, replicated on both clean datasets and all nine cost cells.
- Accuracy: forecaster selection (FB) is near the seasonal mean on Beijing, 3.6% worse on Melbourne. The stage costs 2-3% MAE.
- Limits: 20 series x 8 heavily overlapping windows per dataset; effective sample is the series (and for Beijing the 12 stations); two datasets, both hourly; selection and cleaning rules were frozen before any model ran; no run repeated.
