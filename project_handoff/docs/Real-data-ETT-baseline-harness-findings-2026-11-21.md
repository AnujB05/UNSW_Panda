# ETT baseline harness, run 1 (ETTh1/h2, ETTm1/m2; 24 overlapping test windows each; context 512; Panda closed-loop; 2026-11-21)

Cell: c14_real_data_harness_cell.py. Weather not run (no weather.csv). MSE = train-standardised units, mean over windows. Rules R1-R4 were pre-stated in the cell header.

## Results
R1: Panda <= best free baseline (hold, snaive_d, snaive_w, ridge_ar, parrot) in 0/16 cells. Winners: ridge_ar (ETTh1, ETTh2, ETTm2 h96), snaive_d (ETTm1, ETTm2 h192-720). => Panda is NOT the strongest pointwise forecaster on ETT; by the pre-stated rule, pointwise correction of Panda cannot be judged as meaningful here without a stronger base.
Nuance: gaps are small at long horizons (ETTh1 h720: Panda .668, snaive_d .673, ridge .644); largest gaps at h96 (ETTh1: ridge .369 vs Panda .472; ETTm1: snaive_d .370 vs .473). Panda beats parrot, hold, iaaft everywhere except ETTh2/ETTm2 hold at short h. No CIs were computed in run 1 (windows overlap).
R2 (edits to Panda; MSE ratio vs Panda):
- cor_tw01 (tweedie sigma0=0.1): ~1.00 in every cell (h720 1.01-1.02): 'passes' do-no-harm only because it is nearly the identity (no cell <0.95: no gain).
- cor_ode05 (SDEdit sigma0=0.5): 1.02-1.09 (median by horizon 1.06/1.04/1.04/1.04); passes in 69% of cells (just under the 70% rule) => FAILS; one cell 0.97 (ETTh2 h720), no gain.
- panda_qmap (quantile-map tail beyond step 256 to context marginal): 1.0 up to h192 by construction, 1.1-1.45 at h336/h720 => FAILS pointwise.
R3: h4_iaaft h720 ratio 1.08-1.28 (median 1.225), as pre-stated (expected >1).
R4 (720 steps; own W1/ACF/spectral-Hellinger): Panda never closer than iaaft on W1, ACF or DH (0/4 each). Panda closer than parrot on ACF/DH in 3/4, than snaive_d on DH in 4/4. h4_iaaft and qmap improve ACF/DH/W1 vs Panda while costing MSE at 720 (e.g. ETTh1 ACF .282->.140, DH .377->.229, MSE .668->.853).
DATA CAVEAT: ETTm2 W1 ~513 for all arms = a near-constant-context window blowing up the context-normalised units. W1 (and to a lesser degree ACF/DH) in x_n units are invalid for ETTm2 and not fully trustworthy elsewhere. mse_std/mae_std are unaffected (scaled by sigma_ctx/sigma_train). Fixed in v2 (metrics in train-standardised units).

## Reading (observation / inference / speculation)
Observed: (1) zero-shot Panda is mid-pack on ETT pointwise (beats hold/parrot/iaaft, loses to a 64-lag ridge and a daily seasonal-naive in most cells). (2) No edit of Panda improved MSE by >=5% in any cell. (3) At 720 steps a no-training surrogate of the context beats Panda on ACF/spectral/marginal metrics on all 4 datasets, mirroring the chaotic finding; the price is MSE (iaaft MSE ~1.4, about 2x Panda).
Inferred (medium): the pointwise-vs-distribution trade-off seen on chaotic systems recurs on real data: any arm that restores context statistics at long horizon costs 10-45% MSE, consistent with sample-vs-mean (~2x variance) arithmetic. Alternatives: Panda's long-horizon output happens to sit near the conditional mean for ETT; or ETT windows are dominated by level shifts that all arms miss.
Inferred (medium): cor_ode05 harms less here (2-9%) than on chaotic chunk 1 (~50%) mainly because Panda's own error on ETT is much larger (denominator), not because the denoiser is better there. Alternatives: smoother ETT chunks; out-of-distribution input making the denoiser act closer to Wiener shrinkage.
Speculative: a closed-form combination of Panda with an in-context linear forecaster could beat both; not tested (v2 adds fixed 0.5/0.5 and thirds blends, rule R5: must beat best member by >3% in >=70% of cells to count).
Limits: 4 datasets, 24 overlapping windows, single Panda run; own distribution metrics not identical to D_H; Weather missing; literature comparability of the MSE numbers not checked.

## Next
Run c15_real_data_harness_v2_cell.py (saves rollouts, fixes distribution units, adds blends and block-bootstrap CIs). Then decide: (a) a stronger base (Chronos or ridge) for the corrector story on real data, (b) whether the project claim becomes 'a context-statistics corrector trades pointwise for distribution fidelity on chaotic and real data'.
