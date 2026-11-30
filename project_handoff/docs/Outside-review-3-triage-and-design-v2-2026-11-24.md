# Triage of the third outside (ChatGPT) review and Oracle-router design v2 (2026-11-24). Written before any run; v2 supersedes DRAFT v1 once the user confirms [DECIDE] items.

## Citation check (we checked a sample; ChatGPT labelled everything VERIFIED)
- Confirmed exists: Moirai (ICML 2024), Moirai-MoE arXiv 2410.10469, MoLE (Ni et al., AISTATS 2024), ELF (Lee et al., ICML 2025, arXiv 2502.12920), delta-Adapter (ICLR 2026, arXiv 2601.20280), EFC arXiv 2610.22872, ECHO arXiv 2610.16433, Conformal Risk Control (ICLR 2024; not independently re-checked here beyond title).
- ERRORS found: (1) SelectiveNet is by Geifman and El-Yaniv (ICML 2019, PMLR v97 geifman19a), not "Yue et al."; (2) "Reliability of the 0-1 Test for Chaos", Phys. Rev. E 72, 056207 (2005) is by J. Hu, W. W. Tung, J. B. Gao, Y. H. Cao (a critique of Gottwald-Melbourne's test), not by Gottwald and Melbourne; the "do not use as exploratory classifier" warning belongs to a critical paper, and Gottwald-Melbourne published responses; (3) Monash Time Series Forecasting Archive (Godahewa et al.) is NeurIPS 2021 Datasets and Benchmarks (arXiv 2105.06643), not International Journal of Forecasting. Consequence: treat every other citation detail in that review as unverified (author lists, venues, claimed findings) until checked individually. Not checked: "A Wave Is Worth 100 Words", the ecology chaos review, the cross-domain transfer article, negative-transfer survey details.

## What the review gets right (adopt)
1. DGP-specialisation is not residual-specialisation: the corrector must beat the forecaster's residual structure, not the DGP label. Add Experiment 0: residual structure diagnostic (cheap, inference only).
2. Add arm: shared encoder + type-specific heads (SH); it tests "general mechanism, different training/heads" directly.
3. Add the cross-evaluation matrix M_ij = loss of specialist i on type j (inference only); without a diagonal advantage there is no specialisation.
4. P_id must use a proper type embedding (FiLM-style modulation), not a scalar flag, else a negative result may be an implementation artefact.
5. Report continuous effect sizes (median relative change over held-out systems, bootstrap CI over systems, per-system distribution), not only binary 0.97 / 70% rules; with 12 systems each system moves a win rate by 8.3 points.
6. Run a small factorial pilot (type-specialisation x forecast present/absent) so the interaction can be read: if the specialist benefit is the same with and without F, it is forecasting specialisation, not correction.
7. Forecast sensitivity: counterfactual F (replace by G; shuffle within similar contexts), not only input removal; the earlier ablation already showed removal can be misleading about use.
8. Router: not a hard 3-class DGP classifier first; use continuous context features (spectral/permutation entropy, ACF decay, scale, noise indicators) and measure routing regret, not accuracy; stress under noise/subsampling.
9. Bounded negative-claim wording and the 4-outcome table (universal / shared encoder different heads / fully different / no forecast-conditioned value).
10. Calibrated shrinkage with an upper confidence bound on paired loss difference, with dependence-aware (block) calibration; zero-init only guarantees start at do-nothing.
11. Chronos (or another independent backbone) is required before any model-agnostic claim.

## Where we differ or remain cautious
- The review's "forecast-conditioned = context-only so stop calling it a corrector" is already our own ablation result (NP ~ CP2); agreed, it applies to ETT with Panda as base only.
- Its R2 threshold critique is fair (1% below noise); use non-inferiority margin = max(1%, observed seed spread).
- G + alpha*c(X, F-G) is an accounting device, not a forcing device: F-G carries no more information than (X, F) and c can learn h(X). Keep it for measuring incremental value; do not claim it forces dependence.
- ETT real-data power: 4 correlated datasets, test segment already inspected: treat ETT as exploratory; add >=1-2 independent real datasets if obtainable.
- Alternative the review itself raises and we share: there may be no general residual-correction mechanism; the specialists may just be different local forecasters (our ETT result makes this credible).

## Oracle-router design v2 (changes vs DRAFT v1)
Order: Exp 0 -> factorial pilot (2 seeds) -> expansion (3 seeds) -> oracle router -> practical router -> Chronos replication.
- Exp 0 (inference only): for each training system/dataset, Panda residuals (y - F) on held-out windows: mean, variance, horizon-wise bias, ACF, spectral entropy, dependence on context/forecast features. Similarity matrix S_resid vs S_DGP. Primary read-out: ratio of mean within-type to mean between-type residual distance, with a permutation test against random same-size groupings; screening rule fixed now: specialisation line continues only if within/between <= 0.8 and permutation p < 0.05 for >=2 of 3 types. Caveats: same forecaster, held-out windows required, descriptors chosen in advance.
- Pilot arms per type tau in {T1 chaotic, T2 non-chaotic synthetic, T3 ETT}: S_tau, P_all, P_id (FiLM type embedding), SH (shared encoder + type heads), ridge S_tau and pooled ridge; each with NP (no forecast) and CP (forecast) variants; 2 seeds; same recipe, equal steps, early stopping on held-out series; cross-evaluation matrix for S and SH on all types.
- Expansion (only if pilot shows signal): P_eq, P_big, third seed, further held-out families.
- Primary estimands (per type): Delta_transfer = median over held-out systems of [L(S)-L(P_all)]/L(P_all); Delta_SH = same for SH vs S (does a shared encoder recover specialist performance); Delta_id = P_id vs S with non-inferiority margin eps = max(1%, seed spread); interaction I = Delta(CP) - Delta(NP). Report mean, median, win rate, per-system distribution, block-bootstrap CI over systems; 3% is a practical-relevance marker, not a significance rule.
- Outcome mapping: pooled ~ specialists -> universal; SH ~ S -> shared mechanism, type-specific mapping (supports user's intuition); S beats SH and pooled -> fully specialised; CP ~ NP everywhere -> forecasting specialisation, not correction.
- Metrics per type fixed in advance: T2/T3 MAE (first chunk h128 primary; chained h336/h720 secondary); T1 MAE h32 and h128 primary (distribution metrics and VPT for the chained study later).
- Held-out: systems/families (T1: 12 dev systems; T2: 4 held-out families; T3: later months of same datasets plus leave-one-dataset-out as secondary); test splits untouched; ETT numbers exploratory.
- Expectations stated now: Exp 0 within/between ratio <= 0.8: medium-low for T1 vs T3, low within noisy types; Delta_transfer < 0 (specialist better) low-medium; SH ~ S medium-low; CP ~ NP on T2/T3 medium-high; CP better than NP on T1 (where Panda has skill) low-medium.
- Compute (rough): pilot about 40-50 net runs of 30-60 minutes (3 in parallel) plus Panda caches for T1 and T2: roughly 10-14 hours of laptop time; Exp 0 under one hour. Reduce with fewer steps or smaller caches if needed.
- [DECIDE]: types T1-T3 as 'evaluation environments' (T3 is dataset provenance, not a DGP class); ETT hold-out scheme; whether to add Weather/Electricity; whether to start with Exp 0 now.
