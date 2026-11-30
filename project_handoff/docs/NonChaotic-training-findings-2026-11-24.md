# Non-chaotic in-system training: long-horizon MAE results (2026-11-24)

Pre-registered rules: claude/NonChaotic-training-design-and-readout-rules-2026-11-24.md (written before any number).
Script: run_nct.py (tag nct2). Log: results_confirm13/nct2_eval.log. Rows: results_confirm13/nct2/nct_rows.csv.
Earlier transfer test (nets trained on chaos): claude/NonChaotic-longhorizon-findings-2026-11-24.md.

## Setup recap
Same small regression net R (0.25M, L1, 4000 steps, seed 0), trained on S = synthetic regular systems (6 base families), E = ETT train segments (first 12 months, 4 sets x 7 channels), M = S+E. Scored chained to 720 steps on the ETT TEST segment (16 overlapping windows x 7 channels, after a 4-month val gap) and on 12 held-out synthetic systems (4 unseen base families). Baselines and raw Panda are the cached rollouts of the transfer test on identical windows. ETT training needed clipping of normalised values at +-8 (first attempt diverged: 0.3-0.65% of normalised values >8, max ~8e6 from near-constant stats windows); this clipping applies to all arms.

## Readings against the pre-stated rules
- T1 (E <= 0.95x Panda at h336 AND h720 on >=3/4 ETT sets): MET. Ratios to Panda, ETTh1/ETTh2/ETTm1/ETTm2: h336 0.85 / 0.92 / 0.75 / 0.83; h720 0.81 / 0.91 / 0.73 / 0.87 (4/4 sets at both).
- T2 (E beats all of hold, ridge-AR, seasonal-naive, seasonal-mean at h336 and h720 on >=3/4): MET, 3/4 (ETTh2, ETTm1, ETTm2). ETTh1 not: seasonal-mean is better there (h336 0.410 vs 0.415; h720 0.439 vs 0.451).
- T3 (S on unseen synthetic families <= all cheap baselines + Panda on >=60% of systems): NOT MET. R_S 1/12 at h336, 2/12 at h720. Held-out median MAE at h336: R_S 0.89, Panda 0.10, seasonal-naive 0.19, ridge-AR 0.41, hold 1.14. At h720 R_E 0.97, R_M 1.03, R_S 1.07 vs Panda 0.25.
- T4 (do-no-harm, E <= 1.03x Panda at h96, h336, h720 on >=3/4): MET; E is 0.73-0.91x Panda on all four sets at those horizons except h96 ETTh1 0.89 (also below 1).
- T5a (S transfer to ETT <= 1.03x Panda on >=3/4): NOT MET (1.06-1.66x).
- T5b (M <= E on >=3/4): NOT MET (0/4): adding synthetic data never helped and slightly hurt (e.g. h720 ETTh1 0.500 vs 0.451).

## Observations (what was measured)
- E (trained on the ETT train segments) has lower MAE than raw zero-shot Panda on all 4 ETT sets at all 4 horizons (0.73-0.91x at h720; 0.75-0.92x at h336). It also beats seasonal-mean on ETTh2, ETTm1, ETTm2, not on ETTh1.
- S and the synthetic part of M give no usable pointwise skill on UNSEEN synthetic families (MAE ~0.9-1.1 = hold level) and no benefit on ETT.
- E-loss on ETT training flattened early (0.79 -> 0.71 between step 500 and 3000); the gains on test do not need a low training loss.

## Inference (not directly established)
- Training a small net on ETT's own training segment gives real long-horizon pointwise gain over zero-shot Panda. This is consistent with in-domain supervised training simply beating zero-shot, not necessarily with anything specific about our net or about corrections. Medium-high confidence as an empirical pattern; the interpretation is lower.
- The synthetic training signal did not teach periodic extrapolation that generalises across families. Medium confidence for this net/this family set.

## Alternative explanations / what is NOT shown
1. The E-vs-Panda comparison is zero-shot vs in-domain-trained, so it is not a like-for-like architecture comparison. The key missing control is an in-domain-trained simple model (linear/DLinear-style regression, ridge fit on the ETT train segment rather than on the context only) and Panda fine-tuned on the same data. If a linear model matches E, the gain is "in-domain training", not the net. This is the most important caveat (high confidence it is a real confound).
2. Train and test share channels and the same transformer/process; only time differs (months 1-12 train, months 17-20 test). It is therefore in-sample-channel, out-of-time. No claim of generalising to new datasets or channels. Cross-dataset (train on some ETT sets, test on others) was not run.
3. Windows overlap heavily and there is a single 4-month test segment and one seed, so ratios near 0.9-1.0 (e.g. ETTh2) are weak; the larger gains (ETTm1, ETTm2, ETTh1 ~0.75-0.85) are more convincing. Effective n is small.
4. Why S fails on unseen families (held-out synthetic): (a) family-specific memorisation with only 6 base families, (b) error accumulation in 768-step chaining (S loss measured on single 128-step chunks), (c) the net lacks an explicit period/phase mechanism. Not separated here.
5. M <= E failing means mixing 360 synthetic series into 140 ETT series did not help: either synthetic data is off-distribution for ETT or the sampling weights (synthetic 72% of series) swamped the real data. Not separated.
6. This E net is a stand-alone forecaster; it does not use Panda's forecast. It says nothing yet about a corrector on top of Panda.

## Confidence
- E beats zero-shot Panda on ETT test MAE at long horizons: high confidence as an observation for these windows/seed; medium that it would survive more seeds and non-overlapping windows.
- That the net architecture matters (vs simple in-domain models): not tested.
- That synthetic periodic data transfers to ETT or to unseen periodic families: low evidence for, current data against.

## Implication for the project goal
For "generalisable to all kinds of data": nothing here is generalisation. The positive result is in-domain only; the cross-family synthetic test and the chaotic-to-real transfer test both failed. A useful framing: a small in-domain-trained net can beat zero-shot Panda on real long-horizon MAE, so a corrector that is trained in-domain and gets Panda's forecast as input is worth testing; zero-shot generality remains unsupported.

## Next experiments (ranked by how much each separates the explanations)
1. In-domain linear/DLinear and ridge-on-train baselines on the same windows (control for explanation 1).
2. Cross-dataset: train E on ETTh1+ETTh2, test on ETTm1/ETTm2 (and the reverse); also leave-one-channel-out. Tests generalisation across datasets.
3. Panda-in-the-loop on ETT: E conditioned on Panda forecast (corrector) vs E alone vs Panda; or fine-tune Panda on ETT train.
4. Seeds (>=3) and non-overlapping windows for the ratios; check dependence on the clip value.
