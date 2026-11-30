# ETT harness v2 (cell 15): blends, fixed distribution units, block-bootstrap CIs (2026-11-21)

Same 4 ETT datasets, 24 overlapping test windows each, context 512. Panda numbers are IDENTICAL to run 1 because PandaPredictor memoises identical contexts within a kernel: not an independent replicate. Distribution metrics now in train-standardised units (ETTm2 W1 now ~0.35, was ~513).

## Results (MSE, train-standardised; ratio vs Panda)
R1 unchanged: Panda <= best free baseline in 0/16 cells.
Fixed 0.5/0.5 blends (weights not tuned): blend_pr (Panda+ridge) median ratio 0.891, <0.95 in 88% of cells; blend_ps (Panda+snaive_d) 0.829, 100% of cells; blend_prs (thirds) 0.771, 100% of cells. By horizon (median): prs 0.76/0.77/0.83/0.81 at 96/192/336/720.
R5 (blend vs its own best member, rule: <0.97 in >=70% cells): blend_ps 0.858, 100% -> adds value beyond selection; blend_prs 0.916, 94% -> adds value; blend_pr 0.959, 62% -> does NOT.
Block-bootstrap (h96 and h720 only, 8 cells per arm; CIs indicative, windows overlap): CI excludes 0 (blend better) in blend_ps 7/8, blend_prs 6/8, blend_pr 5/8. Non-significant at h720: ETTh2 (all three), ETTm2 (blend_pr, blend_prs).
Other arms (unchanged reading): cor_tw01 ~identity (ratio 1.00-1.02); cor_ode05 significantly worse at h96 on all 4 datasets (+0.008 to +0.044); h4_iaaft and panda_qmap significantly worse at h720 (ETTh1, ETTm1, ETTm2); no cell with any editing arm <0.95.
Distribution at 720: Panda still never closer than iaaft on W1/ACF/DH (0/4). Blends do NOT repair distribution: blend_ps/prs DH is worse than Panda on ETTh1 (.438/.420 vs .377) and ETTh2 (.561/.533 vs .381), slightly better on ETTm1/ETTm2.

## Reading
Observed: a trivial, training-free convex blend of Panda with in-context seasonal-naive/ridge improves pointwise MSE by roughly 11-29% (median) in all 16 cells, significantly in most h96 cells; it sits at the OPPOSITE end of the trade-off from the distribution-restoring arms (pointwise up, spectrum/ACF not).
Inferred (medium): the largest pointwise opportunity on ETT is adding in-context information, not learned denoising of Panda's chunk. Consistent with explanation (b) for the chaotic failure (32-sample conditioning too weak).
NOT established: why the blend works. Competing explanations: E1 plain ensemble variance reduction; E2 shrinkage (Panda amplitude too large); E3 complementary seasonal/linear information; E4 Panda adds nothing (in-context members alone do the work). Controls in c16_blend_controls_cell.py (rs = ridge+snaive without Panda; 0.5*Panda shrinkage; Panda+hold; Panda+wrong-period snaive) with pre-stated readings. Not yet run.
Reviewer view: forecast combination is classical, so this is a strong baseline, not a novelty; any corrector claim on real data must beat 'Panda + in-context blend', not Panda alone. Weights were fixed, but only 4 datasets / 24 overlapping windows; Weather missing.
