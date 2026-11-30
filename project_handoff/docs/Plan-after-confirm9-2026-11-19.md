# Plan after confirm9 pilot (2026-11-19) -- exact next steps toward the goal

Goal (as stated by Anuj): a corrector/method that gives better long rollouts across a broad variety of time series (chaos first), competitive with SOTA in its category, publishable at ICML/ICLR; about 8 weeks left (to mid-Jan 2027). ICML 2027 deadline NOT verified.

## What confirm9 established (observed, v3-lite = unoptimised, channel-independent, pooled prior)
- Pre-stated verdict NO-GO. V (v2 variant) beats Panda alone (24/0/0 kl_rg) and both kNN baselines on kl_rg; loses to best context-only baseline (0/20/4 kl_rg, 0/24 on psd/w1/dc).
- Parrot copies context verbatim (copy ratio 0.00; all other arms 5-12). The pre-stated rules did not exclude copying baselines; parrot won best_ctx in most systems. Rule flaw, found after seeing results; any change is post hoc and both verdicts must be reported.
- flat_v2 ~ v2 on kl_rg (median log ratio +0.03): Panda contributes almost nothing to v2; v2 is effectively a history-conditioned generator. v1 still collapses (std ratio ~0.1 at chunk 28).
- v2 has large excess energy in bands 4-7 (unmodelled by the network); copy ratio 11-12 and D3 distance ~11.4 (constant across systems) look like a noise floor. Mechanism = inference, being tested (follow-up B low-pass).
- Panda alone collapses (std ratio -> 0), so "beats Panda" is weak evidence of corrector value.
- Covariates (correlation only, n=24, uncorrected): gain over Panda falls with novelty (rho -0.47, CI -0.74..-0.09) and with D (rho -0.40). Level-3 chunk_lyap is almost constant (3.0): no information; sweep not run.
- Unevaluated: coupled_osc (Panda good, V slightly worse, excluded by validity gate), 4 of 28 chaotic systems fail the validity gate, sweep, mixed pretraining, seeds, sigma0 selection line.

## Decision logic: what to do and the gate for each step
1. This week, no new method. (a) Follow-up B (low-pass 64 coefs of v2) + parrot-excluded verdict (r9.CONTEXT_ONLY=("ar","iaaft_ctx")), report both verdicts. Gate: if low-pass closes most of the w1/dc/psd gap -> high-band defect is the main loss, proceed to 2. If not -> context information, not noise, is the gap; go to 2 with emphasis on (c). (b) Paste sigma0 selection line. (c) Message Toan/Flora: which metric defines "better rollout" outside chaos; share the parrot/copy finding. (d) Fix rules BEFORE the next run: copy ratio >= 0.5 as a validity condition for any arm to be eligible as a baseline win; report per-metric, not a single verdict.
2. Weeks 2-3 build v3 as ablations, one change at a time vs v3-lite so gains are attributable: (a) full-band denoising (or learned spectral prior for bands >= M); (b) context-adaptive prior std per coefficient (from the series' own context) replacing pooled s; (c) retrieval/context conditioning: own-context nearest windows as extra conditioning or guidance (the pilot says context-only methods exploit per-series information the pooled prior lacks); (d) drop dependence on Panda output unless it earns it (flat_v2 comparison stays in every table). Alternative explanations to keep: gains from (c) come from copying (check copy ratio), gains from (b) come from tuning on val systems. Gate 1 (about Dec 9): v3 beats AR and IAAFT-ctx on kl_rg, w1, dc_abs on >=60% of valid held-out systems with copy ratio >= 0.5, sign test p<0.05, CI over systems > 0.
3. Week 4: strengthen the comparison table: DynaMix (check weight availability; SOTA zero-shot chaos), Panda fine-tune, per-system fitted corrector (upper bound), Thermalizer-lite, kNN, parrot reported separately as "copy" row. 3 pretraining seeds. Gate 2 (about Dec 16): choose paper type -- method paper (v3 wins vs strongest non-copy baselines incl. DynaMix) or analysis paper (F4: Panda collapse mechanism, parroting/metric validity, Panda contribution ~0 in the corrector pipeline).
4. Weeks 5-7: difficulty sweep (levels 1,9), mixed-pretraining variant, high-D test (Lorenz-96, test-only), one spatiotemporal/PDE case (KS or Burgers) to reach beyond low-D, real series (ETT etc., dataset-level only); write.
5. Week 8: buffer, handoff, documentation.

## Honest assessment
- Being behind IAAFT now is not an obstacle to the next step, but it is an obstacle to a publication claim: IAAFT-of-context is cheap, per-series and a reviewer will ask. The claim must hold against it, or be framed around what IAAFT cannot do (nonlinear structure, dc consistency) with the validity framework showing it.
- Evidence so far is on 3D-dominated dysts and an unoptimised corrector; wins are informative, losses weak.
- "SOTA in that category" needs a defined category and metric; open until Toan/Flora answer.

## Kill / fallback criteria
- If after step 2 v3 does not beat IAAFT-ctx/AR on >=2 of 3 primary metrics under the copy gate, stop method development and write the analysis paper (F4).
