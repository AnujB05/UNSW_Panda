# Corrector v2 (CP2): design and read-out rules, written BEFORE any v2 number (2026-11-24)

## Question
Is the earlier failure of the Panda-conditioned corrector CP on ETT (worse than raw Panda, even at chunk 1) caused by overfitting a small cache (6800 train windows, ~75 passes, no held-out monitoring), or does Panda's forecast carry no usable information for a small net?

## Competing hypotheses
H1 overfitting to a small Panda cache. H2 Panda's forecast is genuinely uninformative on ETT (BL ~ LIN in the earlier run supports this linearly). H3 weak objective / capacity of the small correction net. H4 Panda-input mismatch under chaining (cannot explain the chunk-1 failure).

## Design
- D1 diagnostic (no new Panda calls): old CP, BL2, LIN, hold, Panda L1 on first 1200 train windows vs last 1200 held-out windows of the 8000 cache.
- CP2: V4P PFREG (residual on Panda forecast, output layer zero-initialised so it starts as "do nothing" - already true in CP), 30000-window Panda cache (85/15 split), 5000 steps, snapshot every 500 steps, best held-out checkpoint kept (early stopping on held-out TRAIN-segment windows; ETT test segment untouched).
- Linear controls refit on the same 30000 windows: LIN30 (context only), BL30 (context + Panda forecast).
- Eval: same 16 windows x 7 channels per ETT set, h96/192/336/720, compare Panda, E (R_E), LIN, LIN30, BL30, CP2, CP_old, seasonal-mean.

## Pre-stated read-outs
- D1: overfit confirmed if old CP held-out L1 >= 1.05x Panda held-out L1 while its train L1 < Panda train L1.
- K1: CP2 <= 1.03x Panda at all 4 horizons on 4/4 sets (do-no-harm).
- K2: CP2 <= 0.97x BL30 at h336 and h720 on >=3/4 sets.
- K3: CP2 <= 0.97x E at h336 and h720 on >=3/4 sets.
- K4: BL30 <= 0.97x LIN30 at h336 and h720 on >=3/4 sets (Panda's forecast adds linear information).

## Expectations (stated now)
D1 medium-high; K1 medium; K2 low-medium; K3 low; K4 low.

## Caveats
One seed; overlapping windows; same channels / later months; ETT in-domain only, so says nothing yet about cross-dataset generalisation or chaotic systems.
