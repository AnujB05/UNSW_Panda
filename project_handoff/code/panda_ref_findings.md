# Panda reference and forecast-conditioning forms (A2 final) - findings, 2026-11-23

Same split, EV windows (24 per system, univariate, 512 context, normalised), one seed, 0.25M net, 4000 steps. Companion to claude/Experiment-queue-after-panda-reference-2026-11-23.md (Stage 0 readings written before results).

## 1. Panda reference (zero-shot, D=1, same windows as the in-system nets); MAE of the forecast as ratio to ridge-AR(16) MAE (median over 24 windows)
- h16/h32/h128 Panda/AR: Bouali 0.381/0.421/0.725; Rabinovich 0.133/0.153/0.469; SprottH 0.192/0.204/0.803.
- Absolute Panda MAE h32: 0.302 / 0.113 / 0.127. In-system analog oracle h32: 0.042 / 0.432 / 0.115.
- Same-denominator comparison at h32 (our nets trained in-system on that system): direct regression r_AR 0.127 / 0.395 / 0.153 (A1/A2/A3); wide-noise W1 0.287 / 0.972 / 1.028. So regression matches or beats Panda on A1 and A3 (in-system vs zero-shot, possible Panda training overlap unchecked), loses on A2; the wide-noise denoiser beats Panda only on A1.

## 2. Stage 0 on A2 (step 4000, h32, MAE of 5-sample mean, as multiple of raw Panda MAE)
| condition | F3 | RES |
| none | 6.39 | 7.14 |
| AR forecast | 6.29 | 6.53 |
| shuffled AR | 6.30 | 8.27 |
| Panda forecast | 6.27 | 4.10 |
| shuffled Panda | 6.28 | 10.31 |
- Q1 forecast used: F3 NO (ar_shuf/ar 1.001); RES YES (1.27).
- Q2 Panda plug-in within 1.03 x Panda: FAILS for both (6.27 and 4.10). Q3 not reached.
- A3 for both modes was still running when this was written.

## 3. Inference (labelled) and confidence
- RES improves a Panda forecast's use over no forecast (7.1 -> 4.1) but adds ~4x Panda's own error: not do-no-harm. Medium-low confidence (A2 only, one seed).
- Hypotheses (untested): (1) nets calibrated to AR-grade forecast errors (AR ~6.5x Panda MAE here) so they apply corrections too large for a good forecast; (2) the 5-sample mean of a wide-noise residual inflates MAE; (3) mixing forecast tokens hurt context-only skill (F3 none 0.978 x AR vs 0.972 for context-only W1 on A2: about equal, so (3) not supported here).
- Alternatives: net too small; the forecast token pathway is not trained long enough; sample-noise readout rather than a deterministic one.
- Not established: anything about Panda-grade forecasts in training (not tried); seeds; other systems.

## 4. Next
Cache Panda forecasts on training windows, train on a forecaster mixture (Panda, AR, hold), add a deterministic residual readout, save checkpoints. Check whether Bouali/Rabinovich/SprottH are in Panda's own training set (affects both the Panda comparison and over-trust of Panda forecasts).
