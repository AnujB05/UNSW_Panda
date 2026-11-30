# ETT blend controls (cell 16, saved rollouts, 24 overlapping windows x 4 ETT sets) - 2026-11-21

Question: why does the fixed 0.5/0.5 blend of Panda with in-context seasonal-naive/ridge beat Panda in 16/16 cells? Rules pre-stated in the cell header.

## Results (MSE ratios, medians over 16 cells)
- E4 (Panda adds nothing): blend_prs / rs (rs = ridge+snaive without Panda) median 0.961; <0.97 in 62% of cells; within 3% in 38% => MIXED (neither rule met). By dataset: ETTh1 0.93-0.96 and ETTh2 0.93-0.97 (Panda adds ~3-7%); ETTm1 0.99-1.03 (Panda adds nothing, slightly hurts at h720); ETTm2 1.00/0.98/0.94/0.93.
- rs alone (no Panda) is 0.71-0.98 x Panda's MSE in every cell: most of the gain comes from the in-context members.
- E2 shrinkage (0.5*Panda): median 0.998; <0.95 in 25% => NOT SUPPORTED overall. Dataset-dependent: helps ETTh2 (0.89-0.92), hurts ETTh1 at short h (1.14 at h96), ~neutral ETTm1/ETTm2.
- Panda + hold: median 1.091; helps ETTh2/ETTm2, hurts ETTh1/ETTm1 (1.2-1.44).
- E3 seasonal information: blend_ps / ps_wrong median 0.732, <0.97 in 100% => SUPPORTED. Caveat: ps_wrong (wrong period 37/53) is itself a poor member; it makes Panda 1.18-1.46x worse on ETTh1/ETTm1 and ~0.94-1.02x on ETTh2/ETTm2.

## Reading
Observed: gains need an INFORMATIVE in-context member; averaging with a wrong-period member never helps (ratio vs Panda >= ~0.94 and >1 on two datasets).
Inferred (medium): pure ensemble variance reduction (E1) and pure shrinkage (E2) do not explain the blend gain; complementary seasonal/linear information (E3) is the best-supported explanation. Panda's own contribution to the blend is small and dataset-dependent (E4 partly true on ETTm1).
Not established: that Panda 'underuses seasonality' (no residual-spectrum check yet); the ps_wrong control is weak because it is a bad member, not a matched-quality different one.
Independence caveat (important for reviewers): ETTh1/ETTm1 and ETTh2/ETTm2 are the same underlying series at two sampling rates, so there are effectively 2 independent sources, not 4; windows overlap; no Weather/Electricity yet.
Consequence for the project: the strongest real-data pointwise gain found so far is a training-free combination, not learned denoising. A corrector claim must beat 'Panda + in-context seasonal/ridge blend' (bar: blend_prs).
Candidate next steps (none run): (1) residual-spectrum check of Panda errors at the seasonal frequency (saved rollouts, cheap); (2) in-context backtest-weighted combiner (weights from errors on earlier segments of the context), bar = beat blend_prs by >3% in >=70% cells else equal weights suffice; (3) add Weather/Electricity for independent sources; (4) repeat with Chronos as base.
