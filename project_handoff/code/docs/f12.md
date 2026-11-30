# F1 + F2 results and what they change (2026-11-19)
Setting: v3-lite, one seed, level 3. F1 over 28 sets (24-28 valid per metric); F2 over N=8 systems (exploratory arm v2_anneal). Test systems already seen, so these inform design only.

## Observed
- sigma0 selection (validation score3): v2 grid 1:5.02, 2:3.68, 3:3.07, 5:2.71, 8:2.65, 12:2.64 -> picked 12 (top of grid, monotone, flattening). v1 best at 1.0 (bottom of grid): 7.43. Panda alone 9.93. kNN key_len grid is non-monotone (2.70-4.48), so its pick (64) is partly noise.
- F1 validity-gated medians (lower better): kl_rg (n=24) v2 3.10, iaaft 1.23, ar 7.27, knn_cw 4.13, parrot 0.55. sig_mmd (n=10) v2 .326, iaaft .112, parrot ~0. irrev (n=21) v2 .879, iaaft .908, ar .910, knn .970, parrot .079. dc_ratio (n=28) v2 6.59, iaaft 5.64, ar 5.86, knn 6.13, parrot .41. psd_hel2, w1, acf_dist: 0 valid systems (surrogates match them).
- F2 medians: nrmse_chunk1 panda .718, v1 .726, v2 1.436, flat_v2 1.576, iaaft 1.439, parrot 1.132, ar 1.179, v2_anneal .771. vpt_steps panda 17, v1 8.5, parrot 8, v2 .75, v2_anneal 3.75. boundary_jump panda 1.098, parrot 1.047, v2 1.239, v1 1.297, knn 1.341, iaaft 1.575. DCT band energy ratio (arm/truth) v2: 1.37, 1.14, .95, 1.19; panda and v1 ~0 (collapse); anneal bands identical to v2 (computed after ramp).

## Inference (with confidence)
1. Selection prefers erasing Panda's forecast for the long-term objective (boundary solution). The optimum is not located, only that the curve flattens. Medium confidence: plateau from 8 to 12 (2.65 vs 2.64) suggests little further gain; alternatives: (a) Panda's chunk is off-manifold at every noise level so any retained information adds bias; (b) score3 is dominated by kl terms and does not reward short-term skill; (c) denoiser too weak to use a partly-informative start. Not separated by any run.
2. v2 destroys short-horizon skill: first-chunk NRMSE 1.44 vs 0.72 for Panda, worse than a constant (1.0) and equal to IAAFT. High confidence (observed on 8 systems, direction large). Anneal restores 0.77 at no visible band change, so a "Panda-first then prior" schedule is plausible; its long-term kl was not in the F2 print (inference: unchanged after the ramp, unverified).
3. Long-term gap to IAAFT is not closed on any gated metric except irrev (v2 .879 vs .908, tiny and all arms near .9 except copy-based parrot .079). Because psd/w1/acf cannot be gated, the only discriminating evidence is kl_rg, sig_mmd, irrev, dc. Medium-high confidence that the pooled prior lacks per-series information (IAAFT sees the context's own marginals).
4. Stitching is not the problem: v2 boundary_jump 1.24 is below IAAFT (1.58) and kNN (1.34). Medium-high. Axis C3 drops.
5. Band overshoot at the lowest band (1.37) and under-energy nowhere: the earlier "neglected high band" story is not supported; the opposite excess in band 0 is. Low-medium (8 systems, median over bands only to 3).
6. Parrot still wins dc and kl through copying (copy ratio 0); VPT 8 steps for parrot says smooth series, so a 0.4-std threshold in steps is partly a smoothness probe. Treat VPT in Lyapunov times only.

## Axis re-rank
Up: A3 (context-adaptive prior, targets the information gap), B1 (anneal sigma0, mandatory short-horizon gate), E1 (analog base). Down: C3 (stitching). Add gate: nrmse_chunk1 <= 1.1x Panda. Add: extend sigma0 grid beyond 12 only to confirm the plateau, not as a goal. New falsifier for A3: if a corrector given per-series statistics still loses to IAAFT on kl_rg/sig_mmd, the gap is not information.
