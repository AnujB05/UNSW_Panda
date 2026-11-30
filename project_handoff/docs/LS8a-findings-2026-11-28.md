# LS8a findings (2026-11-28)
Run 6218 s on the laptop (dn_ls8a.py, A2 settings: 1000 steps, lr 0.05; stop pools subsampled to 600 windows; eval sets full). Analysis ls8a_analyze.py; one seed; dev data. Readings are the pre-registered ones (LS8a + A1 + A2); post-hoc items are labelled.

## Validity flags first (these limit what the readings mean)
- NOT-FEASIBLE (pre-registered void rule) triggered for C: DPOPT l=3 reaches marg ratio 0.319 vs PROJ's 0.191 (limit 1.3x = 0.248), and costs more MAE than PROJ (c +0.162 vs +0.130). E and W pass the feasibility check (0.805 vs 0.800; 0.879 vs 0.840), but there PROJ itself barely improves marg. => DPOPT readings on C are void per the pre-reg.
- UNDER-CONVERGED (|change| > 0.02 between 1000 and 3000 steps): C l=1 (dc +0.023, dQ -0.066).
- SETTING-SENSITIVE (Q spread over lr > 0.03): C l=1 (0.106), W l=0.3 (0.034-0.037), W l=1 (0.141), E l=1 (0.040).
- Observed side-effects of DPOPT at l >= 1: the metric psd gets WORSE than R on C (1.03-1.11 vs 1) and on W (1.32-1.51), and increment-distribution error blows up (C 2.98-4.24x, W 5.69-8.02x of R). The optimiser reaches the marginal target by inserting jagged/spiky corrections that my band-averaged log-amplitude loss does not penalise and the Welch psd metric does. Inference (medium): the failure is largely a loss-design mismatch (spectral proxy != evaluated metric; no smoothness/increment term; non-convex sort-based objective), not evidence about the true frontier.

## Pre-registered readings
- DPOPT-BEATS (below blend frontier by >= 0.03 Q on >= 2 types): FALSE (C, E, W all false).
- DPOPT-EQUAL: FALSE. DPOPT-WORSE (dQ > 0.03 on >= 2): FALSE formally (W had no eligible DPOPT arm at cap 0.01 on the stop pool; E dQ +0.019; C dQ +0.32 but void). So the family-level reading is inconclusive, not "equal".
- TEMPORAL-OK: FALSE (C P-AC 2.39x, acf 2.10x of the blend's; E 1.20/1.16). Confounded: DPOPT's selected point is at a much weaker restoration (C Q 0.82 vs blend 0.62), so ratios compare different points on the frontier. The increment error (above) is the clearer temporal warning.
- WINDOW-TARGET (last-256 / last-128 beat full-context targets by >= 0.03 Q): FALSE. Differences: C l256 +0.001, l128 -0.036 (worse); E l256 -0.022, l128 -0.056 (worse). Recency of context statistics does not help.
- TARGET-GAP (oracle-target frontier better by >= 0.05 Q at equal cap on >= 2 types): TRUE as pre-registered (C cap 0.10: 0.822 vs 0.251; E 0.607 vs 0.127; W 0.958 vs 0.219; C cap 0.05 gap only 0.012). Caveat: the ctx baseline here is the flawed DPOPT_g and both sides use eval-side best selection, so the magnitudes are inflated.

## Post-hoc, cleaner comparison (same operator, labelled post-hoc): oracle projection POR vs context projection PROJ (BLEND_1.0), eval
- C: PROJ c +0.130 Q 0.339 -> POR c +0.096 Q 0.251 (gap Q 0.09).
- E: PROJ c +0.043 Q 0.463 -> POR c -0.089 Q 0.127 (gap 0.34; MAE improves).
- W: PROJ c +0.027 Q 0.868 -> POR c -0.165 Q 0.219 (gap 0.65; MAE improves strongly).
Observed: using the true future's statistics, the SAME projection operator both lowers distribution error and lowers MAE on E and W; on C the gap is small. 
Inferred (medium confidence): on ETT/weather the context's marginal/spectrum is a poor proxy for the future's, and the MAE cost of projection on those sets is partly a target-mismatch cost. On chaotic series the context proxy is near-adequate.
Not established / alternatives: (1) oracle leakage: the true marginal contains level information, and psd/marg are scored against the same truth, so part of the gap is an upper bound that no forecast-time target can reach; (2) the gain could come from one component (level/mean shift, variance, or spectrum) rather than all; (3) E/W eval sets are not clean held-out (LS2 A2). Falsifier: if an oracle that supplies only the mean, or only the variance, recovers most of the gain, then a cheap predictor of that component is the real target.

## What LS8a does and does not tell us
- Q1 (is the blend's frontier improvable by a proximal operator?): INCONCLUSIVE. The implemented DPOPT is dominated by PROJ on C and shows loss-design artefacts, so the null cannot be read as H-front. A feasible, metric-matched implementation was not tested.
- Q2 (is the target the bottleneck?): the pre-registered reading is TRUE and the cleaner post-hoc comparison agrees for E and W (large), weaker for C. Recent-window statistics do not recover it (WINDOW-TARGET false).
- Consequence for the plan: the more informative next experiment is an oracle decomposition (LS8b): oracle supplies only mean / only variance / only marginal shape / only spectrum, to find which component carries the E/W gain, then test whether R or the context can predict that component. A corrected proximal arm (relaxed/partial IAAFT started at R, or a loss matched to the Welch psd with an increment penalty) would be a separate pre-registered rerun, not a silent change.
- Confidence: high that DPOPT as run is not a valid frontier test (pre-registered flags fired); medium that the target mismatch matters on E/W; low on whether any forecast-time target estimate can capture it.
