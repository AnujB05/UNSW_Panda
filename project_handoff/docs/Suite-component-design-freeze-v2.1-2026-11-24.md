# Suite component design freeze v2.1 (2026-11-24), written before any suite number. Adds to claude/Outside-review-3-triage-and-design-v2-2026-11-24.md.

## Denoising status
Not deleted. Evidence (3 chaotic systems, one seed): no denoiser arm beat regression + projection or the free hand-off (R then surrogate); medium confidence it adds nothing at this scale; not refuted (tiny net, few systems, metrics near floor, strong IAAFT bar). Excluded from this suite: the pilot reads first-chunk pointwise MAE, where a distribution objective is not evaluated, and mixing objectives would be a confound. Later single factor: L1 regression vs residual denoiser on the winning configuration, read with long-rollout distribution metrics (D_stsp, D_H, kl_rg) and VPT.

## Component decisions (confound removal)
1. Output form identical for forecast / no-forecast twins: y_hat = G(X) + Delta; G = closed-form ridge on context fitted on the arm's own training data; NP: Delta(X); CP: Delta(X, F - G(X)). Removes the NP-vs-CP parametrisation confound found in the earlier ablation. Zero-initialised output layer.
2. Training stops by rule: held-out-series loss plateau (patience 1000 steps, evaluation every 500, cap 8000 steps); identical optimiser (AdamW), lr schedule, EMA, batch (128) across arms; best checkpoint by held-out series only.
3. Conditioning arms: P_id uses a learned type embedding applied by FiLM modulation; SH = shared encoder + per-type output heads; P_big = larger pooled net as capacity control; parameter counts reported for every arm.
4. Fixed across arms: net backbone (d=96, 3 layers), L1 loss, per-window normalisation, context 512, chunk 128, per-type cache size, same cache across seeds (init and batch-order vary).
5. Primary read-out: teacher-forced first chunk (h128) on held-out systems/series; chained rollouts and distribution metrics later, never mixed.
6. Ridge twins (specialist and pooled) with the same features as G.
7. Counterfactual forecast sensitivity at evaluation: F replaced by G; F shuffled within type.
8. Weather (independent real dataset) to be added only if already present on the laptop; otherwise ETT results are exploratory.
