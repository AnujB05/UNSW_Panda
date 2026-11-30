# Specialised (per-system / per-family) corrector: outside review (ChatGPT, Perplexity, Grok, Gemini), 2026-11-22

Question put to agents: keep the same mechanism but train per system or per family; what defines a family? Evidence base: our one run on dev systems, one base forecaster (Panda). No new experiment has been run for this question.

## Consensus (4/4)
- Per-system training collapses into ordinary system identification; per-family is the interesting version. It is a hypothesis, not a supported method.
- First experiment: 2x2 = {pooled 52 systems, one family} x {32-sample, full 512-sample conditioning}; identical architecture, loss, sampler, data volume; held-out systems; 3 seeds.
- A family is real only if predictive: within-family training beats pooled on held-out members AND cross-family transfer is worse; compare vs random same-size groups. Never define families by corrector error alone (forecaster-relative).
- Split at the system / parameter level, not trajectory level.
- Router judged by expected end-to-end loss (break-even q > (Lw-Lp)/(Lw-Lc), checked), keep pooled or IAAFT fallback, report misrouting cost.
- Reviewer objection: why not a purpose-built NVAR / reservoir / Koopman / DynaMix on the same data. Grok's kill rule: drop the corrector framing if such a model wins on the same family data.
- Not zero-shot if family membership is supplied; the paper must say the original zero-shot motivation is relaxed.

## Our own challenges (not made by the agents, except where noted)
- Specialisation addresses H1/H2 (conditioning, mixture), not the pointwise failure (MSE 1.63-1.96x Panda; network adds <=0.04 beyond Wiener). Expect distribution gain without do-no-harm. Every 2x2 cell needs a pointwise column. Medium confidence.
- Lorenz-63 (ChatGPT's first family) is likely in Panda's pretraining set and probably in our 52 pooled systems: contamination check first.
- Earlier "12/25/52 systems" result: more systems did not help; weak evidence that training mix is not the main lever (it varied count, not relatedness).
- 0.26 nat headroom was oracle routing among existing arms; it does not bound what specialised training can do (ChatGPT, Gemini agree; Grok misuses it as a prior).

## New from Gemini, partly verified by us
- The corrector is channel-independent (D=1 model per channel), while the metric D_stsp is a joint D-dim histogram. Our IAAFT (confirm7.py) is MULTICHANNEL: common random phases keep cross-channel phase relations and marginals are exact. So the corrector-vs-IAAFT comparison is not like-for-like: channel independence may be a real handicap (hypothesis; not isolated). Test: compare to a per-channel-independent IAAFT; add a cross-channel arm to the 2x2.
- Timescale normalisation: a fixed 128-step DCT chunk sees very different numbers of cycles per system; normalising by dominant period estimated from the 512-step context is cheap and a possible big inductive bias (hypothesis).
- Training on forecaster-like corruption (low-pass / damped trajectories) instead of isotropic Gaussian noise could keep the corrector forecaster-agnostic and make sigma0~0.5 meaningful (hypothesis, untested).
- Gemini's family taxonomy (scroll attractors / spatiotemporal / Hamiltonian / seasonal real series) is a proposal, not an established partition.

## Citation status
Verified to exist: Forgione et al. 2308.13380 and 2504.11811; iMODE 2301.00957 (authors are Li, Wang, Roychowdhury, Jawed, NOT "Kirchhoff"); Neural Context Flows 2405.02154 (authors not confirmed; "Kim et al." doubtful); DynaMix 2505.13192; ECHO 2610.16433; 2606.04342 abstract only.
Not found: Grok's SWIFT arXiv 2611.17915.
Unverified: CoDA 2202.01889, LEADS 2106.04546, Gilpin dysts claims (222 systems, UMAP clustering), DynaMix beating Panda, arXiv 2507.08738, 2506.18074, 2501.04538, 2503.16991, 2606.24966, Eckmann-Ruelle, Bandt-Pompe, Lu-Hunt-Ott, Schreiber-Schmitz 2000, Gauthier 2021 (DOI looks right).

## Proposed first experiment (awaiting user approval)
1. Contamination check (Lorenz-63 and near-duplicates across 52 train / 12 dev / Panda pretraining).
2. 2x2 with a pointwise column, 3 seeds, equal data volume, plus: purpose-trained NVAR/reservoir baseline on the same family data; a cross-channel conditioning variant; optional period normalisation.
3. Pre-state readings before running. Stop rule: if neither factor gains >=0.5 nat D_stsp (seed spread 0.21) on held-out family members, drop specialisation for this cycle.
