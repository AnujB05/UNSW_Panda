# LS9c pre-registration: transfer of the ETT/weather rollout nets + reshape-and-mix to new real datasets (2026-11-29; written before any LS9c number)
## Question
Everything so far on real data was fit and selected on ETT and weather (eval sets reused many times). Does the pipeline (plain rollout net -> projection -> blend) transfer, with nets and alpha FROZEN, to datasets none of our nets, thresholds or alphas ever saw?
Competing hypotheses: H-transfer (the net learned generic seasonal-extrapolation; accuracy edge over Panda and realism gain carry over); H-shift (the net learned ETT/weather-specific structure; accuracy advantage vanishes or reverses on new series, projection still helps realism); H-panda-robust (Panda is the better general forecaster out of distribution; our edge was a within-benchmark effect).
## Data (frozen now)
Public multivariate benchmarks (github.com/laiguokun/multivariate-time-series-data): electricity (321 series, hourly), traffic (862, hourly), solar_AL (137, 10-min), exchange_rate (8, daily). Test segment = last 20% of time axis (as for ETT/weather). Series: drop columns with test-slice std < 1e-6, then up to 20 evenly spaced columns (all 8 for exchange). 8 windows per series, evenly spaced starts, context 512 / horizon 768, per-window context normalisation (suite.norm_windows) -- exactly the ETT/weather eval recipe. No dataset-specific tuning of anything.
## Arms (all on the same windows)
Panda chain (cloud); seasonal mean (3 periods, period picked by pick_period, as before); RO net chains RO_S_E_s0 and RO_S_W_s0 (frozen, trained on ETT / weather); for each net the pipeline blend (1-a)R + aP with a FROZEN from LS9b (E net a=0.2, W net a=0.4). No alpha selection on new data.
Assigned net by sampling interval (fixed now, not by results): electricity -> E, traffic -> E, solar -> W, exchange_rate -> E (no matching interval; E is default). The other net is reported descriptively. Routing quality is NOT claimed here.
## Readings (assigned net, per dataset; series-level geometric means; CIs by bootstrap over series)
- T1 ACCURACY: pipeline MAE720 / Panda MAE720 has 95% CI entirely < 1. Priors: electricity 65%, traffic 55%, solar 45%, exchange 30%.
- T2 COST: pipeline vs its BASE (RO chain): c <= 0.02, P-INC and P-AC ratios <= 1.10. Prior 60% per dataset.
- T3 REALISM: Q = sqrt(psd*marg) ratio to BASE <= 0.80. Prior 60% per dataset.
- T4 SEASONAL: pipeline MAE720 / seasonal mean <= 1.00 (not applicable to exchange_rate). Prior 50%.
- T5 (descriptive): Panda/seasonal and BASE/Panda for both nets.
## Decision rules
Dataset "transfers" if T1 and T2 and T3 hold. 3-4 of 4: transfer claim supported (dev-grade, one seed). 2 of 4: partial, dataset-dependent; report which and the shared property. 0-1 of 4: H-shift/H-panda-robust; the ETT/weather result is benchmark-specific. If T1 fails but T2 and T3 hold: projection transfers, forecaster does not (the corrector is separable from the base). If the unassigned net beats the assigned net by >5% MAE on a dataset, routing-by-interval is not validated there.
## Caveats stated now
One seed. Series within a dataset are correlated (electricity/traffic columns share patterns), so the effective n is smaller than the CI suggests. Exchange windows overlap heavily (short test segment). Solar is zero-inflated at night; Panda and RO are both unsuited a priori. Cloud Panda is not bit-identical to the laptop (aggregate-validated). The projection P uses context statistics only (no new fitting). Test slices of public benchmarks may have been seen by Panda's or Chronos-family pretraining? Panda was trained on chaotic systems only; no concern for Panda, but our RO nets saw none of these.
