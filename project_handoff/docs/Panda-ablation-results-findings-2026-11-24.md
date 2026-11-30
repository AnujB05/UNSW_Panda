# Panda-contribution ablation results (2026-11-24; rules in Panda-ablation-design-and-readout-rules-2026-11-24.md, written before any number)

Setup as pre-stated: NP = same V4P net, same 30000-window ETT cache, same steps (5000) and held-out early stopping, but the Panda forecast input removed (zeros, has-forecast flag 0, direct chunk regression) in training and evaluation; seeds 0 and 1. CP2 = with Panda forecast, seeds 0 and 1. Same 16 windows x 7 channels per ETT set, chained to 768, MAE in train-standardised units.

## Observation (MAE; sets ETTh1 / ETTh2 / ETTm1 / ETTm2)
h336: NP s0 .435 .384 .386 .319 | NP s1 .439 .387 .382 .319 | CP2 s0 .443 .389 .389 .321 | CP2 s1 .438 .393 .387 .322 | BL30 .426 .374 .394 .326 | E .415 .373 .372 .313 | Panda .487 .407 .497 .377
h720: NP s0 .476 .432 .419 .369 | NP s1 .477 .436 .415 .368 | CP2 s0 .498 .443 .436 .374 | CP2 s1 .498 .445 .433 .373 | BL30 .468 .428 .428 .377 | E .451 .420 .404 .364 | Panda .559 .464 .555 .420
NP/CP2 (mean of 2 seeds): h336 0.992 0.986 0.990 0.991; h720 0.956 0.979 0.960 0.988. Seed spread (|s0-s1|/mean): NP 0.001-0.010, CP2 0.001-0.012.
Held-out first-chunk L1 at best checkpoint: NP 0.716 / 0.714, CP2 0.720 / 0.724 (Panda 0.864).
NP/E at h336: 1.053 1.032 1.034 1.020; at h720: 1.055 1.033 1.033 1.013. NP/Panda at h720: 0.853 0.936 0.752 0.877.

## Pre-stated readings
- A1 (NP/CP2 >= 1.03 on >=3 sets at h336 and h720, above seed spread: Panda used by the net): NOT MET on any set.
- A2 (NP/CP2 <= 1.02 on >=3 sets at both horizons: Panda not used): MET on all 4 sets at both horizons.
- A3 (diagnostic): NP and CP2 both trail E by 1-10%, so the gap to E is not caused by Panda's forecast.
Expectations stated beforehand: A2 medium, A1 low-medium. Consistent with the A2-side expectation.

## Inference and confidence
- On ETT, in-domain, removing Panda's forecast does not hurt the net and slightly helps at h720 (NP better by 1.2-4.4%, larger than the 0.1-1% seed spread on ETTh1 and ETTm1). High confidence that the neural corrector's gain over raw Panda on ETT does not come from using Panda's forecast; medium-high that this is a context-only forecasting effect. This agrees with the ridge result (BL30 ~ LIN).
- Why NP is slightly better at h720 is not established. Candidates: (1) chaining: CP2's later chunks condition on Panda forecasts generated from its own self-generated context, so Panda errors compound; (2) the residual-on-Panda parametrisation trains slower or fits the base less well than direct regression; (3) the forecast input is a nuisance feature the net partly overfits. None isolated.
- Therefore the question "is it a corrector?" is answered, for ETT with Panda as base: no. It is a small context-only forecaster that happens to beat zero-shot Panda on this data. This also means Panda is not the bottleneck-solver on ETT in this regime.

## Caveats
Two seeds, 16 overlapping windows x 7 channels per set; ETT in-domain only; one base model; no nonlinear-information test beyond the net; the NP arm changes the output parametrisation as well as removing the input; says nothing about chaotic systems where Panda has real skill, nor about other base forecasters (Chronos), nor cross-dataset transfer.

## What this changes
- Stop prioritising a Panda-conditioned corrector on ETT; Panda's forecast carries no exploitable information for these nets there.
- The remaining places the corrector idea could matter: (a) chaotic dev systems where Panda has pointwise skill (Panda-in-the-loop with the same NP-vs-CP2 ablation); (b) other base forecasters; (c) cross-dataset transfer of the context-only net.
