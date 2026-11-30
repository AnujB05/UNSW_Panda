# LS8d findings: what produces the PROX gain? (2026-11-29; analysis per pre-registration of 2026-11-28; dev data, one seed, E/W eval reused so not clean)
Script: ls8d/ls8d_analyze.py; output: ls8d/out/ls8d_analysis.txt. Run completed (checkpointed; two restarts).

## Gates
- C: FAILS convergence even at 2000 steps (loss change 6000 vs 2000 steps = 3.1% > 2%; dQ(lr 0.02) = +0.037 > 0.02; dc +0.016 > 0.01). C excluded from all readings. (Observation.)
- E, W: pass convergence (loss change 0.5%/0.6%, dQ <= 0.002) and feasibility (XW l=10 within 1.3x of BLEND8 alpha=1 on psd and marg).
- V-SANITY was not logged in this run's diagnostics (only in LS8c); not re-verified here.
- Consequence: all readings below are on E (ETT) and W (weather) only. Nothing is claimed for chaotic series.

## Readings (test = eval sets; main caps E/W c <= 0.01)
- F1 (XW below blend frontier by >= 0.03 Q at matched c, needs >= 2 valid types): NOT MET. W yes (XW Q 0.732 at c +0.007 vs best blend 0.81 at c <= 0.007; gap ~0.08). E no (XW Q 0.496 at c +0.008 vs blend 0.51 at c -0.001; gap 0.014 < 0.03). 1 of 2.
- F2 (alignment; XW vs XRAW at matched c): XRAW is WORSE than XW: Q_XW - Q_XRAW = -0.039 (E), -0.189 (W). On W, XRAW (Q 0.92) is even worse than the blend (0.81). Pre-registered threshold direction (XRAW better by >= 0.03) not met; the |diff| >= 0.03 in the opposite direction. Reading: matching a single raw periodogram is a worse target than the smooth Welch target.
- F3 (source): the spectral term carries the gain. XPSD-only reproduces 99% (E) and 100% (W) of XW's psd improvement. The marginal term barely changes E/W (XW marg 0.99 and 1.00 vs BASE), so the "marg-only share" is not interpretable on E/W (denominator ~0). XMARG alone left R unchanged (Q = 1.00 exactly) for l <= 1 and only moved it at l >= 3, at which point it cost MAE (+2.2% E) with little or no gain on W (Q 1.03-1.04).
- F4 (temporal guards, XW selected / blend selected <= 1.10): FAILED on both: P-AC 1.19 (E), 1.16 (W); P-INC 1.18, 1.15. Both XW and blend are below BASE (XW 0.90/0.91 E, 0.90/0.89 W; blend 0.76/0.77 E, 0.77/0.78 W): the blend improves the temporal probes more.
- F5: F1 false, so the pre-registered reading is "LS8c W/E gain was optimiser state or alignment of an unconverged run". This does not fit well: E/W converged, and the W gap persists. Honest reading: on W, XW does beat the blend at matched MAE in the spectrum-quality summary; on E it does not by the registered margin.
- Bootstrap of log-Q at selected points (E -0.224 [-0.272,-0.173], W -0.106 [-0.189,-0.022]) is NOT the registered comparison: selected points differ in c (XW c +0.008 vs blend -0.010 on E), so it overstates.

## What is observed / inferred / speculative
- Observed: converged XW beats the blend on W by ~0.08 Q at matched c; not on E (0.014); chaotic cannot be assessed (does not converge); the gain is entirely spectral; raw-periodogram target is worse; the blend is better on both temporal probes.
- Inferred: XW's advantage is the optimiser directly minimising the Welch distance that the metric Q uses; the blend never optimises it.
- Speculative: geometry (nearest point) as the cause; not tested by any arm.

## Alternatives
1. Metric-targeting: XW optimises the same Welch functional it is scored on (Goodhart); gains on psd are near-by-construction, and independent temporal probes show no benefit.
2. Small W-specific effect: only one type clears F1, E/W eval sets were reused, a single seed.
3. A better-designed blend or projection (e.g. IAAFT with Welch-matched spectrum) might close the W gap; not tested.
Confidence: Medium that XW > blend on psd at matched MAE on W; Low on E; High that raw-periodogram target is worse than Welch; Low-Medium that XW's temporal cost is real (probes are our own constructions; F4 compares to the blend only).

## Implication for the report
Nothing in LS8d changes the three reported results (regression, reshaping, linear mix). The projection-optimiser arm is not a demonstrated win and is left out of the report. Needed before any claim: fix C convergence (more steps / different optimiser), untouched test split, multi-seed, comparison with published correctors.
