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

## 3. Inference (labelled) and confidence
- RES improves a Panda forecast's use over no forecast (7.1 -> 4.1) but adds ~4x Panda's own error: not do-no-harm. Medium-low confidence (A2 only, one seed).
- Hypotheses (untested): (1) nets calibrated to AR-grade forecast errors (AR ~6.5x Panda MAE here) so they apply corrections too large for a good forecast; (2) the 5-sample mean of a wide-noise residual inflates MAE; (3) mixing forecast tokens hurt context-only skill (F3 none 0.978 x AR vs 0.972 for context-only W1 on A2: about equal, so (3) not supported here).
- Alternatives: net too small; the forecast token pathway is not trained long enough; sample-noise readout rather than a deterministic one.

## 4. A3 Stage 0 final
F3: none 5.17, Panda 5.05. RES: none 5.41, Panda 3.87, shuffled Panda 7.45 (h32, multiple of raw Panda MAE). Same pattern as A2: Panda forecast used by RES but still ~3.9x raw Panda; F3 ignores the forecast.

## 5. Stage 0b on A2: training on Panda-grade forecasts (PF; 50% of rows carry a cached Panda forecast), step 4000, h32 MAE as multiple of raw Panda MAE
| condition | PFREG mean | PFRES mean | PFRES 5-sample |
| none | 6.176 | 6.807 | 7.223 |
| AR forecast | 6.101 | 6.542 | 6.778 |
| shuffled AR | 7.332 | 8.251 | 8.028 |
| Panda forecast | 1.135 | 1.174 | 2.679 |
| shuffled Panda | 10.186 | 10.953 | 11.011 |
Trajectory of Panda-conditioned mean: PFREG 1.014 / 1.081 / 1.135 at steps 1000/2000/4000; PFRES 1.786 / 1.200 / 1.174.
- Q1' (shuffled forecast >=5% worse): MET (Panda ~10x; AR ~1.2x). The nets read the forecast.
- Q2' (<=1.03 of raw Panda): NOT MET (1.135, 1.174). Q3' (<=0.95): NOT MET. Sampled readout 2.7x: sampling noise hurts pointwise skill.
- Observation: 13-17% worse than raw Panda at h32 on A2, one seed. PFREG was nearest to a copy at step 1000 (1.014) and drifted up while training loss kept falling. Candidate reason (untested): the fit to training-window residuals does not transfer to the 24 held windows.
- Alternatives: (a) Panda is already far better than the context-only floor on A2 (context regression r_AR 0.395 vs Panda 0.153), so the residual is mostly unpredictable from context; (b) cached training-window Panda forecasts differ in quality from held-window ones (Panda may have seen the system); (c) the 50/50 mixture with weak forecasts dilutes copy behaviour; (d) L1 residual regression with a 0.25M net is capacity/step limited.
- Confidence: medium that "training on Panda forecasts does not give do-no-harm out of the box" on A2; low for generalisation (A3 pending, auto-started; one seed).

## 6. Next
A3 PF results (~40 min). Check whether Bouali/Rabinovich/SprottH are in Panda's own training set. Stage 1 (regression and W2 nets with checkpoints) and Stage 2 long-horizon scoring once CPUs free; with Panda do-no-harm unproven, the cleaner plan is: Panda owns the short horizon, the corrector is judged on long-horizon distribution.
