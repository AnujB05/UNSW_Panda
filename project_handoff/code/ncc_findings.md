# Corrector test on ETT (in-domain) results (2026-11-24)

Pre-registered rules: claude/Corrector-on-ETT-design-and-readout-rules-2026-11-24.md (written before any number).
Script: run_ncc.py (tag ncc). Log: results_confirm13/ncc_eval.log. Rows: results_confirm13/ncc/ncc_rows.csv.
Context: claude/NonChaotic-training-findings-2026-11-24.md (net E trained on ETT-train beats zero-shot Panda).

## Readings against the pre-stated rules
- C1 (E beats linear LIN at h336 and h720 on >=3/4 sets): MET, 4/4 sets at both horizons, but the margin is small: E/LIN MAE = 0.97 / 0.99 / 0.93 / 0.94 at h336 and 0.96 / 0.97 / 0.93 / 0.96 at h720 (ETTh1 / ETTh2 / ETTm1 / ETTm2).
- C2 (CP <= 0.97x E at h336 and h720 on >=3/4): NOT MET (0/4). CP is worse than E everywhere.
- C3 (CP <= 0.97x linear stacker BL on >=3/4): NOT MET (0/4). CP is worse than BL everywhere.
- C4 (do no harm, CP <= 1.03x raw Panda at all horizons on 4/4): NOT MET. Only ETTm2 passes, at h96/192/336 and not at h720. CP / Panda MAE at h336: 1.20 / 1.15 / 1.06 / 1.00; at h720: 1.12 / 1.13 / 1.07 / 1.07. CP is already worse than Panda at h96, i.e. on the first chunk before any chaining (1.14 / 1.12 / 1.06 / 0.94).

## Other observations
- The plain linear model LIN (ridge on the context, trained on the same ETT train segments, 40000 windows) beats zero-shot Panda on all 4 sets and horizons: LIN / Panda at h336 = 0.88 / 0.92 / 0.81 / 0.88; at h720 = 0.84 / 0.93 / 0.78 / 0.91. LIN closes roughly 75-85% of the E-vs-Panda gap on ETTh1 and ETTm1 at h336 (e.g. ETTh1: Panda 0.487, LIN 0.428, E 0.415).
- The linear stacker BL (context + Panda forecast) is no better than LIN: BL/LIN MAE is 1.02 / 0.99 / 1.00 / 1.00 at h336; at h720 BL is slightly worse on ETTh1. So Panda's forecast adds essentially nothing in a linear combination on top of the in-domain linear model (these windows).
- Seasonal-mean still beats LIN and Panda on several sets at h720 (ETTh1 0.439 vs LIN 0.469; ETTm1 0.422 vs 0.434), and beats E on ETTh1 at h96-h336.
- LIN8k (same 8000 windows as the Panda-based arms) is only 2-4% worse than LIN (40000 windows), so ridge is not data-starved at 8000.

## Inference (not directly established)
- Most of E's advantage over zero-shot Panda on ETT is explained by in-domain training itself (a ridge regression gets most of it). The small net adds an extra ~1-7% over linear. Medium-high confidence for these windows.
- Panda's forecast has not been shown to be useful as an input in this set-up (BL ~ LIN; CP worse). That is NOT the same as showing a Panda-conditioned corrector cannot help: see confound below.

## Important confound for CP (likely, not tested)
- CP was trained on only 8000 cached windows (6800 for training, drawn from 140 overlapping ETT-train series) for 4000 steps x 128 = 512000 samples, i.e. ~75 passes over the same windows. E and LIN saw fresh windows every step (E) or 40000 (LIN). CP's training loss fell steadily to 0.515 with no held-out monitoring, which is the signature of memorisation; CP is worse than Panda even on chunk 1 (no chaining), which is what a corrector that overfit would show.
- So C2-C4 failing is confounded with data starvation / overfitting caused by the Panda cache size (Panda forecasts cost ~0.05 s per window on this laptop; 8000 windows took 415 s). I could not separate "no useful information in Panda's forecast" from "this net overfit the small cache" with this run. Confidence that overfitting is at least a major part of CP's failure: medium (consistent with all the numbers, not verified by a held-out curve).

## Alternative explanations for CP's failure
1. Overfitting to 6800 windows (above).
2. Mismatch between the Panda forecast the net sees in training (Panda run on the TRUE history) and in the chained test (Panda run on the corrected history); this cannot explain the failure at h96 (first chunk, true history).
3. Panda's forecast is genuinely uninformative beyond the context for these ETT series, so a corrector has nothing to add and only adds noise (supported weakly by BL ~ LIN).
4. L1 residual objective with a 0.25M net is too weak to learn a small correction; zero-init of the correction head is not used, so the net starts from a random residual instead of from "do nothing".

## Confidence
- In-domain linear training beats zero-shot Panda on ETT long-horizon MAE: high for these windows (consistent across 4 sets, 4 horizons).
- The net E beats LIN by 1-7%: medium (one seed, overlapping windows).
- A Panda-conditioned corrector does not help: NOT established; this run is confounded (low confidence either way).

## Next (ranked)
1. Held-out diagnostic of CP on the 15% held-out windows: train loss vs held-out L1 vs Panda's own L1 on those windows (cheap, no new Panda calls). Confirms or refutes overfitting.
2. Retrain CP with a larger Panda cache (e.g. 30000-40000 windows, ~30 min of Panda), a zero-initialised correction output (so it starts as "do nothing"), and early stopping on a held-out split; compare with BL again.
3. Cross-dataset test (train on some ETT sets, test on others) for E, LIN and the corrected arms: this is the generalisation question.
4. Seeds and non-overlapping windows.
