# Panda-contribution ablation: design and read-out rules, written BEFORE any number (2026-11-24)

## Question
Does the neural corrector CP2 use Panda's forecast, or is its gain over Panda a context-only forecasting effect? (Ridge controls say Panda adds ~0-3% linearly; this is the causal test for the net.)

## Competing hypotheses
H-A: Panda's forecast adds nothing beyond the context for the net (NP ~ CP2). H-B: the net extracts information the ridge cannot (NP clearly worse than CP2). H-C: differences are within seed noise (inconclusive).

## Design (same 30000-window ETT cache, same net/steps/early stopping/held-out split, same eval windows as CP2)
- NP: identical V4P net, PFREG, but the forecast input is zeros with has-forecast flag 0 in both training and evaluation (direct chunk regression, zero-init output). The ONLY change vs CP2 is removal of Panda's forecast.
- Seeds: CP2 seed 0 (already evaluated), NP seeds 0 and 1, CP2 seed 1 -> seed spread for both arms.
- Eval: chained rollout to 768, h96/192/336/720, ETT 4 sets, ratio to raw Panda and NP/CP2 ratios. Reuse cached baselines.

## Pre-stated readings
- A1 (Panda used by the net): mean-over-seeds NP / mean-over-seeds CP2 >= 1.03 at h336 AND h720 on >=3 of 4 sets, and the ratio exceeds the within-arm seed spread (|s0-s1|/mean) on those sets.
- A2 (Panda not used): NP/CP2 <= 1.02 at h336 AND h720 on >=3 of 4 sets.
- Otherwise inconclusive (H-C).
- A3 (diagnostic only): NP vs E at h336/h720 - if NP ~ CP2 and both trail E, the gap to E is cache/data volume, not Panda.
Expectations stated now: A2 medium confidence (BL ~ LIN), A1 low-medium.

## Caveats
Two seeds only; 16 overlapping windows x 7 channels per set; ETT in-domain only; removing the forecast also changes the output parametrisation (direct regression vs residual on Panda), a possible confound if the zero-init residual route trains differently; says nothing about nonlinear use by other nets, other base models, or chaotic systems.
