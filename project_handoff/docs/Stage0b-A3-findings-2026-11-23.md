# Stage 0b (Panda-forecast training) on A3, and combined conclusion - 2026-11-23
Companion to claude/Panda-reference-and-combination-findings-2026-11-23.md (A2 results are in its section 5). Same protocol and readings; A3 = SprottH.

## 6b. Stage 0b on A3 (SprottH), h32 MAE as multiple of raw Panda MAE
| condition | PFREG mean | PFRES mean | PFRES 5-sample |
| none | 1.745 | 4.849 | 5.620 |
| AR forecast | 1.438 | 4.785 | 5.531 |
| shuffled AR | 2.283 | 5.591 | 6.497 |
| Panda forecast | 1.241 | 1.145 | 3.082 |
| shuffled Panda | 2.233 | 6.542 | 7.930 |
PFREG Panda-conditioned trajectory: 1.189 / 1.025 / 1.241 at steps 1000/2000/4000 (non-monotone; step-2000 dip within 1.03 did not hold). PFRES: 1.152 / 1.137 / 1.145.
- Q1' met (shuffled worse). Q2' NOT MET (1.241, 1.145). Q3' NOT MET. Same outcome as A2: reading the forecast, not improving on it.
- Observation: on A3 the net with no forecast (PFREG none 1.745) is far closer to Panda than on A2 (6.2), consistent with in-system regression being strong on A3. Given Panda's forecast it improves to 1.241 but is still 24% worse than the raw forecast it was handed; PFRES 1.145.
- Alternatives: same (a)-(d) as section 5; additionally step-to-step non-monotonicity suggests single-seed noise of order 0.1-0.2 in this metric, so differences of ~0.1 are not interpretable.
- Conclusion (two systems, one seed each, medium confidence): training on Panda-grade forecasts does not yield do-no-harm at h32 at this scale. Per user direction the corrector's target is long-horizon rollout; h32 is only a guard. Next: Stage 1 checkpointed regression/W2 nets -> Stage 2 long-horizon (chaotic distribution metrics + non-chaotic long-horizon MAE).
