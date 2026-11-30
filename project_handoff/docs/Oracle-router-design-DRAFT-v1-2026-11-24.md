# Oracle-router experiment: design DRAFT v1 (2026-11-24). Not frozen: decisions marked [DECIDE] need the user before any run. Written before any number.

## Question
Does training the same corrector mechanism on one series type (specialist) beat training it on a mix (pooled) when evaluated on held-out members of that type, given perfect type labels? If not, a type router cannot help. User's working hypothesis (not established): specialists + router give better rollouts.

## Units
- Model m fixed (Panda). Types tau defined by the DATA-GENERATING PROCESS, never by forecaster error (circularity): T1 chaotic flows (52 train systems / 12 dev systems), T2 non-chaotic synthetic (regular systems; 4 families held out), T3 real ETT. [DECIDE] ETT held-out unit: later months of the same datasets (as before), plus leave-one-dataset-out as secondary.
- Vary type only. Model varied later in a separate experiment (never both).

## Mechanism (fixed for experiment 1 = existing V4P, d=96, 3 layers, 0.25M, PFREG, zero-init output, EMA). One factor at a time: mechanism redesign is experiment 2, not mixed in.
Candidate mechanism for experiment 2 (to ablate within type): y_hat = G(X) + alpha * c(X, F - G(X)), G = context-only base (ridge or NP net), c zero-init, alpha in [0,1] fitted on validation series per horizon group (shrinkage / abstention). Rationale: the corrector is paid only for information in F beyond G, so its gain over G IS the incremental value of the forecaster, no separate ablation needed.

## Training recipe (identical for all arms)
Windows sampled from training series only; forecasts F_m computed exactly as at deployment; L1 on residual; same steps, batch, lr schedule, optimiser, EMA; early stopping by held-out SERIES of the same type (not windows); best-checkpoint by that rule; hyper-parameters fixed before the run from the pooled validation only (no per-arm tuning); 3 seeds.

## Arms (every arm has with-forecast and no-forecast (NP) twins; Stage A uses NP only)
- S_tau: specialist, N windows from K training series of type tau.
- P_eq: pooled, SAME total N windows (N/3 per type, stratified).
- P_all: pooled, 3N windows (all types at full N).
- P_id: pooled (3N) plus oracle type id input.
- P_big: P_all with larger net (capacity control) [optional].
- Ridge specialist vs ridge pooled (cheap-specialist control; if ridge specialist ~ net specialist the mechanism is ridge).
- Baselines per type: hold, ridge-AR, seasonal-mean, IAAFT, raw Panda.

## Confound controls (explicit)
1. Equal windows, distinct series, steps; P_all/P_id/P_big report the volume and capacity effects separately from relevance.
2. Stratified sampling in pooled arms; identical per-window normalisation.
3. Split by series/system, time-ordered for ETT with a gap; never window-level. Decisions use validation only; ETT test segment and chaotic test split touched once at freeze (ETT test was already used for earlier arms: treat earlier ETT numbers as exploratory).
4. Panda pretraining/contamination check (Lorenz-63 etc.) done first; report results stratified by seen/unseen if overlap exists.
5. Teacher-forced first chunk is primary (isolates the mapping); chained rollout secondary, never mixed.
6. >=3 seeds; non-overlapping eval windows (stride >= horizon); paired block bootstrap over held-out series; seed spread reported.
7. Primary contrasts fixed in advance (below); no pooling across types in headline.
8. Router NOT included here (oracle labels only); router accuracy and misrouting cost are experiment 3.

## Stages
- Stage A (cheap, NP only): S vs P_eq / P_all / P_id for T1, T2, T3 + ridge twins. ~18 net runs, hours on 3 parallel.
- Stage B (only if A shows specialisation helps): with-forecast twins, starting with T1 where Panda has skill, using the G + c mechanism.
- Stage C: router (classifier from the 512-step context), accuracy, confusion, abstention, end-to-end loss vs oracle, break-even.

## Pre-stated readings (Stage A)
- R1 (specialisation helps for type tau): S_tau <= 0.97 x min(P_eq, P_all, P_id) on held-out members (pointwise MAE: h128 first chunk for T2/T3, h32 and h128 for T1), paired-bootstrap CI excludes 1, margin larger than seed spread, >= 70% of held-out members.
- R2 (conditioning suffices, router unnecessary): P_id <= 1.01 x S_tau on all types.
- R3 (relevance, not volume): S_tau <= 0.97 x P_eq but not vs P_all => benefit is mostly per-type data efficiency; pooling more data recovers it.
- R4 (cheap specialist wins): ridge specialist within 2% of net specialist => mechanism is not needed for this lever.
Expectations stated now: R1 low-medium (pooled net has 0.25M params and may suffer interference, but P_all has 3x data); R2 medium; R4 medium (ETT ridge ~ net).

## Caveats
Types are 3 coarse bins; ETT has only 4 correlated datasets; one base model; synthetic non-chaotic types may not reflect real series; NP stage says nothing about Panda's forecast (Stage B).

## Literature questions (optional; for ChatGPT/Perplexity)
1. Evidence for/against specialist vs pooled training in time-series foundation models (negative transfer, MoE with routing, domain-specific fine-tuning).
2. Forecast stacking/combination with abstention and do-no-harm guarantees; incremental-information (residual-on-baseline) formulations.
3. Detecting dynamical regime (chaotic vs periodic vs stochastic) from short noisy windows: reliability (0-1 test, permutation entropy, etc.) and OOD detection for routing.
4. Taxonomies of time-series families used in benchmarks, and whether groupings predict transfer.
