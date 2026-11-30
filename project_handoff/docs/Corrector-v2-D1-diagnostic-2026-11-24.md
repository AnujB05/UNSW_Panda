# Corrector v2: D1 diagnostic result (2026-11-24; rules in Corrector-v2-design-and-readout-rules-2026-11-24.md)

## Observation (first chunk of each window, normalised L1, no chaining, old 8000-window cache)
| split | Panda | CP (old) | BL2 | LIN | hold |
|---|---|---|---|---|---|
| train (first 1200 of 6800) | 0.8795 | 0.5297 | 0.7505 | 0.7702 | 1.0684 |
| held-out (last 1200) | 0.8557 | 0.9040 | 0.7542 | 0.7583 | 1.0479 |

## Read-out against the pre-stated rule
D1 (held-out >= 1.05x Panda while train < Panda): CP held-out/Panda = 1.056, train 0.53 < 0.88. Met, but the held-out ratio only just clears the 1.05 threshold.

## Inference
- Large train/held-out gap for CP (0.53 vs 0.90) is direct evidence of overfitting to the small cache. High confidence that this contributes to the CP failure.
- Not established: that a larger cache fixes it. Alternatives: Panda's forecast carries little usable signal for a small net (BL2 ~ LIN, 0.754 vs 0.758, so linear use of Panda adds ~0.5%); weak objective/capacity. Medium confidence overfitting is the main cause; the CP2 run (30000 windows, early stopping) is the test.
- Side observation: on this chunk both ridge controls beat raw Panda by ~12% (0.75 vs 0.86), consistent with earlier in-domain findings (Panda zero-shot is not the strong reference on ETT).
- Caveat: held-out windows are the last 15% of the same bank, so they may overlap in time with training windows (overlapping windows from the same series); the true generalisation gap may be larger.
