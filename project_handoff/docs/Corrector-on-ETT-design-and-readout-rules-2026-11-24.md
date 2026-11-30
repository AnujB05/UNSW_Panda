# Corrector test on ETT (in-domain): design and read-out rules (written BEFORE any result, 2026-11-24)

Follow-up to claude/NonChaotic-training-findings-2026-11-24.md. There, a small net trained on ETT train segments (E, never sees Panda) beat zero-shot Panda on ETT test MAE. Two confounds remain: (i) a linear model trained on the same data may do as well; (ii) nothing yet uses Panda's forecast.

## Arms (all trained on the same ETT train segments; same clipped window bank)
- LIN: ridge regression, context (relative to last value) -> next 128 steps, 40000 windows, chained. LIN8k: same with only the 8000 windows that also carry Panda forecasts.
- BL: ridge STACKER, [context, Panda forecast] -> next 128 (8000 windows), chained with Panda re-run on the corrected history each chunk. Linear way of using Panda.
- CP: net corrector, Panda forecast as base, V4 net (d=96, 3 layers, 4000 steps, seed 0, L1 on the residual), chained like BL. Non-linear way of using Panda.
- Reference rows (cached, identical windows): raw Panda, E, seasonal-mean, seasonal-naive, context-only ridge-AR, hold.
Evaluation: ETT TEST segment, 16 overlapping windows x 7 channels per set, chained to 720, MAE in train-standardised units.

## Pre-stated readings
- C1 (linear control): E beats LIN at h336 AND h720 on >=3 of 4 sets -> net adds something beyond a linear in-domain model; otherwise E's gain is "in-domain training", not the net.
- C2 (Panda used usefully): CP <= 0.97x E at h336 AND h720 on >=3 of 4 sets.
- C3 (non-linear vs linear use of Panda): CP <= 0.97x BL at h336 AND h720 on >=3 of 4 sets.
- C4 (do no harm): CP <= 1.03x raw Panda at h96/192/336/720 on 4 of 4 sets.

## Expectations stated now
C1 low-medium (ETT is close to linear; DLinear-type models are strong), C2 low-medium, C3 low, C4 medium-high.

## Caveats
One seed; overlapping windows; same channels/later months only (no cross-dataset); LIN8k/BL/CP use fewer windows than LIN (Panda cache limited to 8000); Panda's quality is the base for BL/CP.
