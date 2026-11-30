# Chaotic lane findings (T1 dev, 42 systems; seeds 0-1; NP seed 0) - 2026-11-26

Ratios to Panda chained (context 512, rollout 768), system-level geometric mean [95% bootstrap CI, 2000 resamples]. Dev data only.

| arm | seed | h96 | h192 | h336 | h720 | psd | marg | spread | vpt |
|---|---|---|---|---|---|---|---|---|---|
| Panda | - | 1 | 1 | 1 | 1 | 1 | 1 | 0.31 | 147.5 |
| RP (Panda-anchored) | 0 | 1.031 [1.01,1.07] | 1.023 | 1.007 | 1.001 | 0.920 [0.86,0.98] | 0.941 [0.90,0.98] | 0.35 | 141.0 |
| RP | 1 | 1.029 [1.01,1.06] | 1.018 | 1.003 | 1.002 | 0.916 [0.85,0.98] | 0.958 [0.92,1.00] | 0.35 | 146.5 |
| RPG (ridge-anchored, F input) | 0/1 | 1.55/1.49 | 1.49/1.44 | 1.40/1.38 | 1.22/1.25 | 0.84/0.86 | 1.30/1.33 | 0.15-0.19 | 46-51 |
| RO (Panda-free) | 0/1 | 2.81/2.77 | 2.08/2.06 | 1.71/1.69 | 1.34/1.31 | 0.80 | 1.29/1.27 | 0.15 | 7.5-8.3 |
| NP (first-chunk twin of RO) | 0 | 2.76 | 2.11 | 1.73 | 1.36 | 0.83 | 1.23 | 0.23 | 9.5 |
| hand-off (Panda 384 + IAAFT) | - | 1 | 1 | 1 | 1.284 [1.20,1.39] | 0.57 | 0.22 | 0.98 | 121.7 |
| IAAFT of context | - | 3.77 | 2.76 | 2.22 | 1.74 | 0.61 | 0.23 | 1.01 | 4.8 |
| AR(16) | - | 2.05 | 1.66 | 1.44 | 1.20 | 1.34 | 1.40 | 0.05 | 39 |

## Observations
- Both RP seeds agree to 0.3%: RP is Panda plus a small h96 cost (about +3%, CI excludes 1) and no gain at h336/h720. Seed 1 reproduces seed 0.
- Panda's forecast is essential here (RO/NP/RPG far worse, the reverse of ETT/weather). NP ~ RO: rollout training is not what separates them.
- RP's distribution gain is small: psd -8%, marg -4 to -6%, spread 0.35 vs 0.31 (truth 1). vpt unchanged within noise.
- Hand-off keeps Panda's accuracy to h336 by construction, fixes spread (0.98) and marginal distance (0.22x) but costs +28% MAE at h720 and psd worsens relative to Panda by this metric's ratio (0.57 = better; lower is better, so psd also improves).

## Reading against pre-registration (C-readings, see Chaotic-lane-design doc)
- Do-no-harm for the regression arm: h96 +3% is just over the 3% line and CI excludes 1; h336/h720 clean. Borderline fail on h96 in both seeds. Not noise.
- Regression gives no accuracy gain on chaotic data (consistent with user's "no harm, little use", apart from the small h96 cost).

## Alternatives / confidence
- RP ~ Panda because the net learns near-zero correction (medium confidence; correction magnitude not directly measured). Alternatives: 2000 training windows too few; the L1 objective favours the conditional median, which Panda already approximates; the h96 cost is a training-distribution shift between Panda-chain triples and eval windows.
- Distribution fix needs something other than regression (the hand-off bar is already strong: marg 0.22x). Whether a learned denoiser beats it is untested.

## Not yet done
Chaotic ridge-only and blend controls; NP seed 1; correction-magnitude diagnostic.
