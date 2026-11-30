# Outside-agent review (ChatGPT, Gemini, Grok, Perplexity) – consensus and decision, 2026-11-22

Status of evidence: all outside answers are opinions; none ran our experiments. Our own evidence is one run on dev systems, one base forecaster (Panda). Chronos-base ETT run (c17 standalone) results NOT yet in.

## Verified by us
- D_stsp ceiling is NOT ln(1/alpha)=11.51 (Gemini). With alpha=1e-5 and T=3584, a collapsed generation scores 12.1 (D=3, 30 bins), 12.6 (D=4, 12 bins), 14.4 (D=5, 5 bins). All-out-of-range generation returns NaN (the authors' code drops out-of-range and lowest-bin points).
- Finite-sample FLOOR is large: an independent sample from the SAME Gaussian scores 5.22 (D=3), 3.18 (D=4), 0.58 (D=5). Synthetic Gaussian only; not measured on our attractors (attractors fill fewer bins so true floor is probably lower). Direct test: split each real tail in halves and score half vs half.
- ECHO = arXiv 2610.16433, Zhang et al. (real). arXiv 2606.04342 "Expectations vs. Realities" exists; abstract claims a proof that no deterministic predictor can both minimise MSE and match the marginal of realised futures when a "conditional uncertainty gap" is nonzero, plus 17.3% median realism gain at <=5% MSE relaxation on nine benchmarks. Only the abstract was read; theorem assumptions and the author name (Grok says "Green") unverified. Read the full paper before citing.

## Consensus (4/4)
- Deployed method is not a corrector (short-window conditional generator).
- Reframe toward diagnostic + classical-combination paper; learned corrector as negative/boundary result unless new evidence.
- Pointwise-vs-distribution tension is real; report posterior-mean read-out and samples separately; add proper/binning-free scores (CRPS, energy, SWD, delay-embedding Wasserstein).
- Add Weather/Electricity/Traffic, a second foundation model, non-overlapping windows / longer bootstrap blocks.
- Build an in-context backtest-weighted combiner (Bates-Granger style) as first-class baseline.
- Test H1 (full-context conditioning) first; stop if gain small.

## Disagreements / flags
- Strength: Grok "kill the narrative" (high); Perplexity "high chance" for diagnostic; ours: medium (one run, one base).
- "Proof of fundamental trade-off" (Gemini): overclaim. 2 sigma^2 identity is for independent samples vs conditional mean, not an impossibility for all outputs.
- Perplexity: stop learned line "if IAAFT remains unbeaten on all distributional metrics". Poorly designed: IAAFT preserves marginal and spectrum by construction, so spectral/marginal metrics are near-unbeatable for any learned method. Our own all-four bar has the same weakness (D_H). Needs a bar on what IAAFT does NOT preserve (nonlinear/phase structure, tail behaviour) or a Pareto/composite rule, pre-stated.
- Chronos prediction: Gemini expects blend gain to shrink; we expect it persists (in-context members carry most of it). Decided by c17 output.
- Perplexity's new and useful points: (a) leakage audit between the 52 training systems / 12 dev systems and Panda's pretraining families; (b) freeze all hyperparameters before Chronos; (c) spread-error ratio / coverage; (d) validate our own ACF/W1/spectral metrics on synthetic ground truth.
- Citation errors seen: ChatGPT (Granger-Ramanathan title/DOI wrong), Gemini (Vlachas 2020 and DynaMix titles look wrong), Perplexity ([2] is an arXiv author-search page for Zschiegner, not TSDiff; IAAFT cited to a Julia docs page; garbled ETTh2 sentence). Use none without checking.
- Nobody flagged: seasonal periods (24 / 96) were set from dataset knowledge, not estimated from context (zero-shot gap); and the one untested option compatible with "not Panda-specific" is a residual/corrector trained on errors pooled across >=2 forecasters.

## Decision (proposed, awaiting user approval)
1. Cheap, no training: half-vs-half D_stsp floor on real tails; metric validation on synthetic known-truth; leakage audit; read 2606.04342 in full.
2. Cheap, no training: context-estimated period + backtest-weighted combiner (Panda/Chronos + ridge + snaive), bar: beat fixed 1/3 weights by >2% and best member by >3% in >=70% of cells for BOTH bases.
3. Read Chronos-base output against A1-A5 (rules pre-stated).
4. H1 experiment (full-context conditioning, same data/loss/sampler); stop rule: <0.5 nat D_stsp gain over 32-sample model on 12 dev systems AND no gain in history-use diagnostic.
5. Then Weather/Electricity + second foundation model; then paper framing decision.
