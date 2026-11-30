# Non-chaotic in-system training test: design and read-out rules (written BEFORE any result, 2026-11-24)

Follow-up to claude/NonChaotic-longhorizon-findings-2026-11-24.md (transfer test: all readings N1-N4 failed).

## Question
If the same small regression net (R: d=96, 3 layers, 0.25M params, L1 loss, 4000 steps, seed 0, EMA) is trained on NON-CHAOTIC data, does it give useful long-horizon pointwise forecasts (chained to 768 steps, scored at h96/192/336/720)?

## Training arms
- S: synthetic regular systems, 6 of 10 base families, all 3 noise levels (the held-out families are never seen).
- E: ETT TRAIN segments only (4 sets x 7 channels, 4096-step pieces).
- M: S + E.
Held-out synthetic families: vdp_mu4, lotka_volterra3, rossler_a0.15, coupled_osc (x3 noise levels = 12 systems).
Evaluation windows: same 16 windows x 7 channels on the ETT TEST segment as the transfer test (train/test separated by the 4-month validation gap), plus held-out synthetic systems. Baselines (hold, ridge-AR, seasonal-naive, seasonal-mean, raw Panda) are the cached rollouts of the transfer test on identical windows.

## Pre-stated readings
- T1: E MAE <= 0.95x raw Panda at h336 AND h720 on >=3 of 4 ETT sets.
- T2: E beats ALL of {hold, ridge-AR, seasonal-naive, seasonal-mean} at h336 AND h720 on >=3 of 4 ETT sets.
- T3: S on unseen synthetic families: R <= min(ar, panda, snaive, smean, hold) at h336 and h720 on >=60% of held-out systems.
- T4 (do-no-harm): E <= 1.03x Panda at h96, h336, h720 on >=3 of 4 ETT sets.
- T5 (report only): S <= 1.03x Panda on >=3 of 4 ETT sets; M <= E on >=3 of 4.
- Anything else = in-system non-chaotic training of this small net gives no pointwise value over cheap baselines.

## Expectations stated now
- T1 low (a 0.25M net vs Panda plus a seasonal-mean baseline that already beats Panda).
- T2 low-medium; T3 medium (periodic systems are easy to extrapolate in principle).
- Dry run (30 steps) behaved like hold, so the pipeline works but says nothing about results.

## Caveats
One seed; ETT windows overlap (small effective n); ETTm pieces outnumber ETTh pieces in the training bank; nets small; single 4-month test segment; synthetic train and test systems share generator families (held-out families reduce but do not remove this).
