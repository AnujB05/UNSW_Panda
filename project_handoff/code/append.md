
## 5. A3 Stage 0 final (reported in chat, appended later)
F3: none 5.17, Panda 5.05. RES: none 5.41, Panda 3.87, shuffled Panda 7.45 (h32, multiple of raw Panda MAE). Same pattern as A2: Panda forecast used by RES but still ~3.9x raw Panda; F3 ignores forecast.

## 6. Stage 0b on A2: training on Panda-grade forecasts (PF, 50% of rows carry cached Panda forecast), step 4000, h32 MAE as multiple of raw Panda MAE
| condition | PFREG mean | PFRES mean | PFRES 5-sample |
| none | 6.176 | 6.807 | 7.223 |
| AR forecast | 6.101 | 6.542 | 6.778 |
| shuffled AR | 7.332 | 8.251 | 8.028 |
| Panda forecast | 1.135 | 1.174 | 2.679 |
| shuffled Panda | 10.186 | 10.953 | 11.011 |
(Trajectory of Panda-cond mean: PFREG 1.014 / 1.081 / 1.135 at steps 1000/2000/4000; PFRES 1.786 / 1.200 / 1.174.)
- Q1' (shuffled forecast >=5% worse): MET for Panda and AR (10x; 1.20x). The nets read the forecast.
- Q2' (<=1.03 of raw Panda): NOT MET (1.135, 1.174). Q3' (<=0.95): NOT MET. Sampled readout 2.7x: sampling noise hurts pointwise skill.
- Observation: ~13-17% worse than raw Panda at h32 on A2, one seed. PFREG was best at step 1000 (1.014, near copy) and drifted upward as training continued; it is not improving on Panda, it is adding error. Training loss kept falling, so the extra error is plausibly fit to the training-window distribution not transferring to the 24 held windows (overfitting or in-system shift) - not tested.
- Alternatives: (a) net cannot beat Panda on A2 because Panda is already far from the context-only floor here (context-only regression r_AR 0.395 vs Panda 0.153); the residual is mostly unpredictable from context. (b) cached training-window Panda forecasts are better/worse than on held windows (Panda may have seen the training trajectories' system). (c) 50/50 mixture with weak forecasts dilutes the copy behaviour. (d) L1 residual regression with a 0.25M net is capacity/step limited.
- Confidence: medium that "training on Panda forecasts does not give do-no-harm out of the box" for A2; low for generalisation to A3 (pending). A3 runs auto-started.
