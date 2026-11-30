# LS3 findings (2026-11-27/28): learned D on top of projection; D6 continuation. One seed, dev data, CPU scale (0.69M params, cap 4000)
Pre-registration: LS3-preregistration + amendment A1 (Q-a reduced to a window-level leakage check). Ratios to B at h720 (single draw unless noted); E/W eval windows are not clean held-out (LS2 A2).

## Observations
| type | arm | mae720 | psd | marg | spread | p_inc | p_abs |
|---|---|---|---|---|---|---|---|
| C | P1_ctx | 1.130 | 0.604 | 0.191 | 0.98 | 0.48 | 0.45 |
| C | D6 (LS2) | 1.123 | 0.770 | 0.800 | 0.70 | 0.75 | 0.75 |
| C | D6x | 1.123 | 0.766 | 0.809 | 0.71 | 0.78 | 0.74 |
| C | D6p | 1.103 | 0.603 | 0.308 | 0.88 | 0.47 | 0.46 |
| C | D5p | 1.348 (median 1.082) | 0.950 | 0.907 | 0.93 | 0.74 | 0.75 |
| C | D1p | 1.055 | 0.904 | 1.167 | 0.29 | | |
| E | P1_ctx | 1.043 | 0.268 | 0.800 | 1.12 | 0.52 | 0.66 |
| E | D6 | 1.053 | 0.466 | 0.963 | 0.94 | 0.72 | 0.87 |
| E | D6x | 1.041 | 0.459 | 0.920 | 0.95 | 0.73 | 0.87 |
| E | D6p | 1.025 | 0.264 | 0.800 | 0.97 | 0.50 | 0.65 |
| E | D5p | 1.190 (median 0.989) | 0.376 | 1.154 | 1.04 | 0.67 | 0.74 |
| E | D1p | 0.968 | 0.621 | 0.989 | 0.43 | | |
| W | P1_ctx | 1.027 | 0.897 | 0.840 | 1.42 | 1.14 | 0.69 |
| W | D6 | 1.069 | 0.729 | 1.070 | 1.02 | 1.02 | 0.89 |
| W | D6x | 1.074 | 0.705 | 1.069 | 1.07 | 0.97 | 0.89 |
| W | D6p | 1.056 | 0.860 | 0.939 | 1.09 | 1.13 | 0.74 |
| W | D5p | 1.112 (median 0.997) | 0.978 | 1.070 | 1.14 | 1.15 | 0.79 |
| W | D1p | 0.970 | 0.875 | 0.930 | 0.65 | | |
Stop loss: D6 best 7.242 (step 4000, LS2); D6x best 7.116 (step 2250), flat at 7.1-7.3 from step 1250. D5p best step 2000, D6p 3000, D1p 1750.
B leakage check (A1): B error on pool windows it trained on vs not, in/out ratio 0.99-1.005 (C, W) and 0.965 at h768 on E.

## Pre-registered readings
- LS3-ADD: no arm. LS3-HARM: holds for D1p, D5p, D6p (WORSE than P1_ctx on >= 2 types by the rule); D6p is TIE on ETT and WORSE by small margins on C (marg 0.31 vs 0.19) and W (marg +12%, mae720 1.056 vs 1.027). LS3-NEUTRAL would also describe D6p informally; the rule's verdict stands as HARM.
- LS3-MAEGAIN: not met (D5p median 0.948x projection on E, 0.971x on W, just above 0.97, and D5p's distribution is worse; D1p's MAE gains come with spread 0.29-0.65).
- LS3-BREAK: not met (D5p breaks the chaotic psd/marg only).
- LS3-COPY (D1p): holds, spread < 0.5 on C and E, 0.65 on W.
- D6x: stop loss improved 1.7% (< 2%) and chaotic marg 0.809 vs 0.800 (no improvement): LS3-NOT-UNDERTRAINED. D6x does not reach LS-DIST on C.
Priors vs outcome: HARM 40% (yes), ADD 25% (no), NOT-UNDERTRAINED 30% (yes, the lowest prior of three), MAEGAIN 40% (no), BREAK 20%/15% (no).

## Inference
1. Starting from the projected tail, a learned stage mostly keeps projection's statistics (D6p chaotic marg 0.31 vs 0.80 for D6 alone; ETT marg and psd equal to projection) but adds no gain beyond noise. Confidence: medium-high that it adds nothing here; the margins are below the 3% noise rule.
2. D5p (stochastic, proper-score loss) does not preserve projection's statistics (C marg 0.91 vs 0.19). Alternatives: the CRPS/kernel/variogram terms do not constrain the marginal; sampling noise re-introduces the gap; 4000 steps too few to learn identity plus spread. Confidence: low-medium, no ablation.
3. D6 under-training is not the explanation for D6's gap to projection: continuing for 4000 steps left stop loss and metrics essentially unchanged (D6x). Alternatives remaining: model capacity, inductive bias (rank-remap/spectrum imposition is hard to learn), data size, or the hand-set loss itself. Confidence: medium that more steps at this size will not help; low on the rest. A larger model was not tested.
4. A pointwise L1 stage (D1p) gives the best non-chaotic MAE but undoes distribution statistics (spread 0.29-0.65). This supports keeping MAE and distribution as separate readouts rather than one stage. Not tested end to end.
5. B's window-level memorisation is small (A1), so in-sample B optimism is not the main alternative for these results. Series-level leakage and E segment shift are not excluded.

## Caveats
One seed; CPU scale; E/W eval windows not clean held-out; D6p early-stopped (best step 3000, stop loss at the 4000 cap was not lower); the 3% noise threshold applies to small gaps; no leave-type-out or non-stationary test; larger-model arm not run.

## Next options (not started)
(i) Leave-type-out and synthetic non-stationary test of "projection then D6p" vs projection alone (needs its own prereg); (ii) do the two-readout design test (distribution from projection, MAE from D1/D5 median) end to end; (iii) larger-model D6/D5 on a faster machine (NOT-UNDERTRAINED lowers the expected value); (iv) series-held-out cross-fit only if a gain appears.
