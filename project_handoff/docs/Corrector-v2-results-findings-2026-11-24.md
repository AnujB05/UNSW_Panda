# Corrector v2 (CP2) results (2026-11-24; rules in Corrector-v2-design-and-readout-rules-2026-11-24.md, written before any v2 number)

Setup as pre-stated: V4P PFREG, 30000-window Panda cache (85/15), 5000 steps, best held-out checkpoint (step 3500, held-out first-chunk L1 0.720 vs Panda 0.864 = 0.834x; train loss still falling to 0.63 while held-out rose slightly, so early stopping mattered). Same 16 windows x 7 channels per ETT set, MAE in train-standardised units, one seed.

## Observation (MAE, ratio to Panda; sets ETTh1 / ETTh2 / ETTm1 / ETTm2)
| arm | h96 | h336 | h720 |
|---|---|---|---|
| CP2 | .95 .96 .80 .78 | .91 .96 .78 .85 | .89 .95 .79 .89 |
| CP_old | 1.14 1.12 1.06 .94 | 1.20 1.15 1.06 1.00 | 1.12 1.13 1.07 1.07 |
| BL30 (ridge ctx+Panda, 30k) | .93 .90 .86 .80 | .87 .92 .79 .87 | .84 .92 .77 .90 |
| LIN30 (ridge ctx, 30k) | .96 .89 .88 .81 | .90 .92 .82 .87 | .86 .92 .79 .90 |
| E (in-domain net) | .89 .91 .76 .76 | .85 .92 .75 .83 | .81 .91 .73 .87 |
| seasonal-mean | .88 .93 .96 1.12 | .84 .93 .79 .98 | .79 .93 .76 .96 |
Absolute h336 MAE: CP2 .443 .389 .389 .321; BL30 .426 .374 .394 .326; LIN (40k) .428 .377 .401 .332; E .415 .373 .372 .313; seasonal-mean .410 .380 .390 .368; Panda .487 .407 .497 .377.

## Pre-stated read-outs
- D1: met (earlier doc).
- K1 (CP2 <= 1.03x Panda, all horizons, 4/4 sets): MET on all 16 set-horizon cells (0.78-0.96x). Do-no-harm restored.
- K2 (CP2 <= 0.97x BL30 at h336 and h720 on >=3 sets): NOT MET on any set. CP2/BL30 at h336 = 1.04, 1.04, 0.99, 0.98.
- K3 (CP2 <= 0.97x E): NOT MET. CP2 is 3-5% worse than E on every set at h336 and h720.
- K4 (BL30 <= 0.97x LIN30 at h336 and h720 on >=3 sets): NOT MET. BL30/LIN30 at h336 = 0.975, 1.00, 0.970, 0.99; at h720 = 0.971, 1.005, 0.977, 0.997 (small gain on ETTh1/ETTm1, none on ETTh2/ETTm2).
Expectations stated beforehand: D1 medium-high (met), K1 medium (met), K2 low-medium, K3 low, K4 low (all not met).

## Inference and confidence
- The CP failure in the first run was mainly overfitting to a small cache (high confidence): same architecture and objective, 4x the windows plus held-out early stopping moved it from 1.0-1.2x to 0.78-0.96x of Panda.
- CP2 is a working do-no-harm corrector on ETT in-domain, but it does not beat the cheap controls: CP2 ~ BL30 (about +4% on ETTh*, -1 to -2% on ETTm*) and worse than E. So the net-vs-linear question (K2) is negative and the neural machinery has not been shown necessary (medium-high confidence; one seed, 16 overlapping windows, differences of 1-3% are inside plausible noise).
- Panda's forecast adds at most ~0-3% beyond a same-size context-only ridge (K4 borderline on 2 of 4 sets), and nothing against LIN fitted on 40k windows (LIN 0.428 vs BL30 0.426 on ETTh1 h336). Medium confidence that Panda's forecast carries little exploitable linear information on ETT. Not established for nonlinear use.
- Most of CP2's gain over Panda is therefore likely a context-only forecasting effect (medium confidence), not a correction of Panda's specific errors; not isolated yet.

## Alternatives not excluded
1. Panda's forecast is nearly redundant given the context (supported by K4 borderline).
2. CP2 trails E because of data volume/diversity: E samples fresh windows from the bank during training, CP2 sees a fixed 25.5k-window cache (~21 passes); the CP2-vs-E gap may be the cache, not Panda.
3. Net capacity/objective too weak to extract nonlinear information in the forecast.
4. Unequal controls: LIN used 40k windows, LIN30/BL30 used 30k.
Seasonal-mean still beats CP2 on ETTh1 at h336/h720 (0.410 vs 0.443; 0.439 vs 0.498).

## What would decide the Panda-contribution question (not yet run)
- Same architecture and same 30k cache with the Panda forecast removed or shuffled (CP2-noPanda, CP2-shufflePanda). If CP2-noPanda ~ CP2, Panda contributes nothing to the net; if worse, Panda's forecast is used (causal evidence for the net, unlike the ridge controls).
- Nonlinear K4 (small MLP / gradient boosting on [context, forecast] vs [context]).
- Equal-N controls and >=3 seeds with non-overlapping windows.
- Cross-dataset transfer (train on some ETT sets, test on others) and Panda-in-the-loop on the chaotic dev systems; neither done.
