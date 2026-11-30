# LS31 findings (2026-11-29): three demonstrations of usefulness under fair measures
Pre-registration: claude/LS31-preregistration-2026-11-29.md. Dev = six datasets (primary), REP = Beijing + Melbourne (replication, seen before). Outputs: ls31_analysis.txt (as pre-registered), ls31_analysis2.txt (solar excluded for T7/T8).

## U0 validity (battery responds to forecast skill?)
Median within-dataset Spearman(member MAE, member cost) over path tasks: dev 0.57 (responds, >= 0.5), REP 0.30 (does not). T5 and T7 are weakly skill-sensitive (0.3). The battery is only partly sensitive to forecast skill.

## U1 distribution (proper scores; positive = lower score)
- CRPS: E_R vs deterministic F +13.8% [13.2,14.5] (dev), +17.4% (REP). But E_R vs matched-variance noise E_N: +0.1% / +0.0%: the CRPS gain is added spread, not realism.
- Energy score: same pattern (+16.0% vs F, 0.0% vs E_N).
- Variogram score (temporal structure): E_R vs E_N +6.3% [5.2,7.6] dev; +1.7% [0.5,2.9] REP (below the 5% bar). E_R vs context-block ensemble E_B: CRPS +14.9% (dev), +19.0% (REP); variogram +5.0% dev, -1.7% REP.
- Pre-registered U1: all three parts pass on dev; (b) fails on REP. Forecast-free context blocks E_B are worse than deterministic F in CRPS (-4.1% dev, -9.3% REP): the forecast carries pointwise information.

## U2 persistence decisions (T7 dip duration, T8 ride-through energy), cu = 5
Solar excluded for both (its night floor makes the percentile statistics identically 0; post-hoc, applied to all arms; without the exclusion ratios blow up). E_R quantile vs iid-noise quantile: +8.2% (T7), +6.5% (T8) on dev (CI > 0): temporal structure helps a little where memory matters. But E_R does not beat every comparator: forecast-free E_B quantile is better (T7 -11%, T8 -3%), and CM1/CMV tie. U2 FAILS on dev (0/5 and 2/5 datasets) and on REP.

## U3 decision-value curve of the routed v1 (CM1 for T1,T3,T4,T6,T7,T8; V1 for T5)
Versus F (cost reduction, dev, cu 5): peak +67% [64,70], storage +14%, duration +46%, ramp +36%, fluctuation +72%, dip duration +20%; ride-through energy about 0 (CM1 hurts it at low cu). REP: peak +69%, storage +18%, duration +49%, ramp +34%, fluctuation +78%, dip duration +47%; T8 negative. Tasks with >= 10% reduction and CI > 0: dev {cu1: 4, cu2: 6, cu5: 6, cu10: 6, cu20: 6}; REP {4, 5, 6, 6, 6}. Pre-registered U3 (>= 5 of 7 at every cu): FAILS because at cu = 1 only 4 of 7 pass; passes for cu >= 2.
Forecast-free reference (E_B quantile, 'QB'): QB is equal or better than routed v1 on peak, duration, ramp (T5 cost 2.86 vs V1 8.88 dev), fluctuation, dip duration and ride-through; worse only on storage (T3; QB 770 vs F 713 vs CM1 652, dev).

## Conclusions (confidence)
1. Realistic scenarios around the MAE-safe forecast improve proper scores by about 14-17% over the deterministic forecast: High. The gain comes from spread; realism adds a smaller, less replicable variogram gain (6% dev, 2% REP): Medium-Low.
2. The routed v1 output cuts path-decision cost by 20-70% versus the plain forecast on 5-6 of 7 tasks at cu >= 2: High (replicates). Attribution: amplitude/fluctuation calibration from context, not forecast or realism.
3. A forecast-free context-block baseline matches or beats the routed output on most path-statistic tasks: High on these data. So these decisions do not need a forecaster; the forecast earns its value on pointwise and distributional accuracy (CRPS vs E_B +15%, T3 storage, T2 reserve).
Alternatives: (a) stationarity makes context extremes a strong predictor at this horizon; regime change would break E_B and CM1 (untested); (b) the 5/6 quantile of a heavily overlapping block cloud is effectively one context statistic; (c) cost ratios and statistics are ours.
Limits: dev windows reused; REP seen earlier; overlapping windows (series bootstrap); K = 50; variogram p = 0.5 and equal weights; no optimisation-based dispatch (VSS); no regime-shift data.
