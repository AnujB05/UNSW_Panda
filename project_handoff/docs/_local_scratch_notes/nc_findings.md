# Non-chaotic and real-data long-horizon MAE test (2026-11-24)

Script: run_nc.py. Log: results_confirm13/nc.log. Rows: results_confirm13/nc/nc_rows.csv.

## Question
Do the Stage-1 / arm-RC nets (trained on chaotic dev systems A1-A3 only) give better LONG-HORIZON POINTWISE forecasts than raw Panda and cheap baselines on non-chaotic data? This is a TRANSFER test: no net saw ETT or any periodic system.

## Pre-stated readings (written before any number)
- N1: a net arm beats all four cheap baselines (hold, ridge-AR, seasonal-naive, seasonal-mean) at h336 AND h720 on >=3 of 4 ETT sets, for >=2 of 3 tags.
- N2 (do-no-harm): best-of-tags R <= 1.03x chained Panda at h96, h336, h720 on >=3 of 4 ETT sets.
- N3 (gain): <= 0.95x at h336 and h720 on >=3 of 4.
- N4: on synthetic regular systems, R (tag-median) <= min(ar, panda) at h336 and h720 on >=60% of systems.

## Setup
- ETT h1/h2/m1/m2, test segment only, 16 windows x 7 channels = 112 univariate series per set (windows overlap heavily). Context 512, chained 128-step chunks to 768. MAE and MSE in train-standardised units.
- Synthetic: 24 regular systems from pool_nc (limit cycles, quasi-periodic, plus 5% / 20% observation-noise variants), 12 windows each, context-sd units.
- Arms: Panda (chained), hold, ridge-AR, seasonal-naive, seasonal-mean (period 24 / 96 for ETT, ACF-detected for synthetic), IAAFT surrogate, and per tag R, W2mean (mean of 5 samples chained), RCmean. Also R_ens (average of the three R nets at each step).
- One seed per tag. Tags are DIFFERENT training systems, not seeds.

## Observations (what was measured)
- N1 fails: no net arm beats all four cheap baselines on any ETT set at any horizon (0/4 everywhere).
- N2 and N3 fail. Single-tag R is 1.01-1.56x Panda MAE (typically 1.05-1.3x). Best-of-tags R at h96 is 1.03x on ETTh2 and ETTm2, and 1.3-1.4x on ETTh1 and ETTm1.
- N4 fails: R beats min(ar, panda) on 0/24 systems at every horizon. On synthetic systems median h336 MAE: Panda 0.11, ridge-AR 0.41, seasonal-naive 0.24, R 1.0-1.1, hold 1.15. R is at hold level, i.e. it carries no usable periodic extrapolation.
- Cheap baselines vs Panda (ETT MAE, ratio to Panda). Seasonal-mean at h336: 0.84 / 0.93 / 0.79 / 0.98. At h720: 0.79 / 0.93 / 0.76 / 0.96. Seasonal-mean MAE is below Panda's on ETTh1, ETTh2 and ETTm1 at h96-h720, and on ETTm2 from h192. Ridge-AR is slightly below Panda on ETTh2 across horizons, and on ETTm1 at h720 (1.00x).
- Averaging the three R nets (R_ens) is clearly better than any single net: ~1.13-1.2x Panda at h336 on ETTh1/ETTm1, but 0.96-0.99x on ETTh2/ETTm2 at h336-h720. R_ens at h720 is 0.96x (ETTh2) and 0.98x (ETTm2). It still does not beat seasonal-mean anywhere.
- The denoiser-mean (W2m) and residual-denoiser (RCm) arms are no better than R. RCm = R to within ~0.002 MAE in most cells.
- IAAFT surrogate is 1.2-1.7x Panda in MAE (expected: it has no pointwise skill).
- Reminder from Stage 2 (chaotic systems): R kept pointwise skill there. Here it does not transfer.

## Inference (not directly established)
- The nets as trained provide no pointwise value on non-chaotic series. Medium-high confidence for these nets, these three tags, these ETT sets.
- RCm ~ R replicates the Stage-1 finding that the residual denoiser copies R.
- R_ens gain over single nets suggests the individual nets carry sizeable independent error (variance). Not isolated from a simple "averaging reduces noise" effect.

## Alternative explanations for the failure
1. Pure distribution shift: nets trained on 3 chaotic systems of one family never saw periodic / seasonal structure, so poor transfer is expected. In-system non-chaotic training was not run, so this test does not say anything about a corrector trained on non-chaotic data. Probably the leading explanation (medium).
2. Nets are very small (0.25M, 4000 steps) and under-trained relative to Panda's pretraining; a larger or longer-trained net might transfer differently (low-medium).
3. Chaining amplifies per-step bias: R at h96-h128 may already be near hold, and the long horizon adds nothing. Not isolated: a one-step (h128) non-chained comparison on the same windows was not run here.
4. Metric choice: MAE favours smooth, mean-reverting forecasts, which is why seasonal-mean wins. This says as much about the benchmark (strongly seasonal ETT) as about learned models.

## Reviewer caveats
- 112 series per set are overlapping windows over one 4-month test segment, so effective n is far smaller; differences below ~5% should not be read as real.
- One seed per tag; tags confound system and seed.
- Seasonal period for ETT is hand-set (24/96) with the same period used for all channels; ACF-detected for synthetic.
- Panda was run chained with the same setup used earlier; Panda may have seen ETT-like data? Not checked (pretraining set overlap with ETT unverified).
- No Panda-in-the-loop corrector and no non-chaotic in-system training were tested.

## What this means for the goal
- The current nets are NOT a general corrector or forecaster. On the non-chaotic side they are strictly worse than Panda, and a hand-set seasonal-mean baseline is better than Panda on ETT MAE at long horizons. Any general-purpose claim needs training that includes non-chaotic data, or a different construction.
- It also reinforces the earlier ETT harness finding that Panda is mid-pack on real data zero-shot.

## Next experiments that would distinguish the explanations
1. Train the same nets in-system on non-chaotic series (e.g. the synthetic regular pool, then ETT train segment) and re-run. Separates explanation 1 from 2.
2. Non-chained h128 MAE on the same windows to test explanation 3.
3. R_ens-style ensemble of more tags / seeds to test the variance reading.
4. Put the corrector on top of Panda (Panda forecast as base) rather than replacing it, on ETT with the seasonal-mean baseline included.
