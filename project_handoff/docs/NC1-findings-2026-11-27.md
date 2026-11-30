# NC1 findings: statistics projection (P1) on non-chaotic dev data (no training, seed 0 of B = RP_S_E / RP_S_W)
Pre-registration: Non-chaotic-projection-test-NC1-preregistration-2026-11-27.md. Code dn_nc.py; results results_confirm13/g1p1/nc1_{rows,rho}.csv. Ratios to B, geometric mean over series [95% series-bootstrap CI]; spread = pred std/true std on steps 336-768 (B -> arm). E = 4 ETT sets (28 series), W = weather (21 series).

| type / arm | MAE h336 | MAE h720 | psd | marg | spread |
|---|---|---|---|---|---|
| E P1_B_384 | 1.00 | 1.04 [1.01,1.07] | 0.27 [0.22,0.33] | 0.80 [0.72,0.88] | 0.66 -> 1.12 |
| E P1_B_256 | 1.04 [1.02,1.06] | 1.04 [1.01,1.08] | 0.27 | 0.80 | 1.12 |
| E random-phase control 384 | 1.00 | 1.14 [1.09,1.18] | 0.27 | 0.80 | 1.12 |
| E P1_B_384_c256 (exploratory) | 1.00 | 1.06 [1.02,1.08] | 0.30 | 0.81 | 1.02 |
| W P1_B_384 | 1.00 | 1.03 [1.01,1.05] | 0.90 [0.63,1.24] | 0.84 [0.76,0.91] | 0.79 -> 1.42 |
| W P1_B_256 | 1.02 [1.01,1.04] | 1.02 [0.99,1.06] | 0.85 [0.61,1.15] | 0.87 | 1.40 |
| W random-phase control 384 | 1.00 | 1.10 [1.04,1.17] | 0.94 | 0.84 | 1.42 |
| W P1_B_384_c256 (exploratory) | 1.00 | 1.03 [1.01,1.05] | 0.78 [0.58,0.99] | 0.87 [0.80,0.95] | 0.79 -> 1.09 |

## Pre-registered readings
- E (ETT): NC-MAE-OK borderline fail (h720 1.04 vs threshold 1.03; CI [1.01,1.07]; within the 3% noise convention but the pre-stated rule says fail); NC-DIST-GAIN holds (psd 0.27x, marg 0.80x, spread 0.66 -> 1.12). Strict reading: NC-TRADEOFF (borderline).
- W (weather): NC-MAE-OK holds (1.00/1.03 at s=384; 1.02/1.02 at s=256); NC-DIST-GAIN fails (psd 0.90 CI includes 1; |log spread| worse: spread overshoots 0.79 -> 1.42; only marg improves, 0.84). Strict reading: NC-NOGAIN.
- NC-COMMON: not met on either type under the strict rules. Both types are close: E nearly harmless (+4% MAE) with a large distributional gain; W harmless but with overshoot.
- RHO-THEORY: not supported pooled (Spearman rho vs log MAE720 ratio -0.11, n=49); E +0.04 (n=28), W -0.40 (n=21). Median B-truth tail correlation 0.40 (E), 0.33 (W). Weak evidence either way (overlapping windows).
- STATIONARITY (exploratory): last-256 statistics changed spread strongly on W (1.42 -> 1.09) and moderately on E (1.12 -> 1.02) with psd on W 0.90 -> 0.78 (13%, below the 20% flag) and MAE unchanged on W, +2% on E. So context-window choice matters for calibration of amplitude, consistent with non-stationarity; this variant would have met DIST-GAIN and MAE-OK on W but it was not pre-registered as a pass arm.

## Observed vs inferred
Observed: as on chaotic data, B's phases beat random phases at h720 by about 10 points on both types (E 1.04 vs 1.14; W 1.03 vs 1.10), i.e. B's late forecast keeps window-specific information that survives projection. On ETT the projection repairs B's strongly mean-collapsed distribution (psd 0.27x) at about +4% MAE.
Inferred (medium-low confidence): (1) the same 'forecast phases + context statistics' recipe is near-usable on non-chaotic series; (2) the weather overshoot is a statistics-window/non-stationarity issue rather than a failure of the idea (supported by the c256 arm, not by a pre-registered test); (3) the Gaussian MSE argument predicting lower cost at higher skill is not borne out (RHO-THEORY unsupported pooled), so the cost pattern across series is not explained by that argument.
Alternatives: spread/psd improvements on ETT may reflect that B is badly over-smoothed there (spread 0.66), so almost any variance-restoring step helps; the +4% MAE on ETT is within the Panda-process noise band (3%) plus a small effect; weather psd CI is wide (21 correlated channels, one dataset).
Caveats: seed 0 of B; dev only; seasonal_mean (which beats Panda at long horizons) is NOT in this comparison; the amplitude window and the switch point are hand-set.

## Implication (hypothesis)
A single fixed projection is close to a common mechanism but not strictly one: its amplitude statistics window (and possibly start point) should adapt per series. That is a concrete job for a learned component (choose/shape the statistics from the context), more specific than 'learn the projection'. Untested.
