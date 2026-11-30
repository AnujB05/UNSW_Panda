# Rollout mechanism map (papers -> failure mechanisms -> corrector changes), 2026-11-18

Status: first-pass literature read. Coverage is PARTIAL (see "What I did not read"). Labels: [SHOWN] = numbers/figure in paper; [STATED] = authors assert; [AUTH-SPEC] = authors speculate; [OURS] = our guess.

## 1. What each model actually does (from primary text)

Panda (arXiv 2505.13755)
- Patch 16, stride 16, context 512 (32 patches), fixed 128-step linear head, MSE loss only, Adam 1e-3, 100k its, bs 1024 [STATED, App B]. ~20M params.
- Per-channel instance normalisation of trajectories [STATED, Sec 3]. Whether stats are recomputed per window in window-autoregression, and whether output is de-normalised from the same stats: NOT in text I read.
- Channel attention (no positional enc.) interleaved with temporal attention (RoPE); polynomial + random Fourier feature embedding.
- Long rollouts = window autoregression beyond the trained 128 steps [STATED]. Authors say Panda "regresses to the mean" past 128 (Sec 5.4, App L) [STATED; qualitative]. Hellinger rises 0.19/0.24/0.30 at 128/256/512 [SHOWN, Table 2]; KL 1.18/1.50/1.76 [SHOWN, Table 1]. (Their appendix tables list different absolute Hellinger values; aggregation differs, not reconciled.)
- MLM pretraining hurts rollout; dynamics embedding helps rollout [SHOWN/STATED, Fig 3, Sec 6].
- Authors' own limitation: low-dimensional systems only.

Chronos (arXiv 2403.07815)
- Mean-abs scaling over context; uniform bins in [-15,15], 4094 bins; out-of-range pinned to edge bins [STATED/inferred]. Cross-entropy, "not distance-aware" [STATED]. Context 512, trained prediction length 64 [STATED]; how >64 steps are produced: not found in text read.
- Own limitations: overflow/precision loss for sparse or large-mean series; exponential trend poor; AR(1)/AR(2) worse than correctly specified AR [STATED].

PDE-Refiner (arXiv 2308.05732)
- Claim: one-step MSE neglects low-amplitude (often high-wavenumber) components; nonlinear interaction lets their error leak into dominant modes [STATED; mechanism argued from equation, not isolated experimentally].
- [SHOWN] Adding extra history frames improves one-step error but WORSENS rollout (Sec 4.1).
- Trains denoiser on ground-truth inputs deliberately; argues training on own predictions overfits [STATED; supporting experiment not seen]. sigma_min chosen from the data spectrum.
- Gain: stable rollout ~75 s -> ~100 s on KS [SHOWN].

DySLIM (arXiv 2402.04467)
- Claim: short-horizon one-step training can yield wrong invariant measure; chaotic gradients explode over long trajectories; pushforward converges to a biased wrong attractor, curriculum blows up past trained horizon (KS, Fig 1) [STATED/SHOWN qualitative].
- Fix: MMD invariant-measure regulariser added to short-term loss. Details (steps, kernel, lambda) not in text I read.

DynaMix (arXiv 2505.13192)
- Authors' 3 diagnoses of TS foundation models: univariate treatment, short-term objective -> fixed points/cycles, context parroting [STATED]; Lyapunov ~0.02 Chronos vs 0.87 truth [SHOWN, one system].
- They note Panda's training systems overlap their test pool (bias in Panda's favour) [STATED].
- Own limits: stationary series only; custom-trained Neural-ODE/RC sometimes better than DynaMix [SHOWN, Tables 6-7].

ChaosNexus (arXiv 2509.21802)
- Multi-scale patching + MMD regulariser term in the loss. Ablation: removing MMD hurts sMAPE and Lyapunov error most [SHOWN, Table 2]. The paper's text and tables disagree in places (percent changes, CIs), so treat numbers cautiously. Their "fixed patch = bottleneck" diagnosis of Panda is [AUTH-SPEC]; not tested.

Earlier-verified (previous session): Thermalizer (noise-level classifier on manifold drift), KAFFEE (DPC gap / Jacobian shrinkage; only first 100k chars read), "Spectrum Is Not Enough" (IAAFT validity).

## 2. Mechanism map

For each: evidence in literature, alternative explanations, what we can test with data we already have, and the corrector change it implies.

M1. MSE / conditional-mean objective -> amplitude shrinkage and regression to the mean
- Literature: Panda trained with MSE only; authors observe regression past 128 [STATED]; DynaMix/KAFFEE similar framing.
- Alternatives: (a) per-window instance-norm re-estimation drift (a shrunken window re-standardised, then de-standardised with changed scale); (b) attention drifting off-distribution as context fills with own outputs (exposure bias); (c) genuine chaos-induced loss of predictability that any point forecaster must average over.
- Test (cheap, existing rollouts): tail std ratio as a function of chunk index k, and within-chunk step. k=0 (inside trained 128) vs k>=1. (c) predicts shrinkage appears already inside chunk 0 at late steps; (b) predicts a jump at k=1; (a) predicts shrinkage tied to window-stat recomputation and disappears if stats are frozen from the original context.
- Corrector implication: our v1/v2 already act as generative replacement for the conditional mean. Confidence this is the main driver: medium-low (no isolating experiment).

M2. Window re-normalisation (Panda; Chronos mean scaling)
- Literature: Panda uses instance norm [STATED]; recompute behaviour unknown. Chronos mean-abs scaling over context.
- Test: read our predictor wrapper (lh/predict cell) to see whether stats are per-window; rerun Panda with stats frozen from the first context (one-line change) and compare tail std ratio.
- Corrector implication: if frozen stats fix much of the shrinkage, the corrector should condition on / correct in a fixed global scale, not per-chunk relative to h_last. Confidence: low (pure [OURS]); but cheapest to falsify.

M3. Exposure bias / train-test mismatch
- Literature: all of these models are trained on true contexts. PDE-Refiner deliberately trains the denoiser on ground-truth-plus-noise and argues training on own errors overfits [STATED, evidence not seen]. DySLIM: pushforward gives wrong attractor [SHOWN qualitative].
- Our corrector has the same mismatch (trained on real windows, applied to Panda's flawed chunks, started from sigma0 heuristic).
- Alternatives: mismatch matters little; or fixing it overfits (PDE-Refiner warning).
- Test: train corrector on Panda's own chunks vs real windows, compare. Risk documented, so treat as a real two-sided test, not a presumed win.

M4. Spectral truncation / neglected components
- Literature: PDE-Refiner [STATED/SHOWN on KS].
- OUR design: corrector models only the first M=64 of 128 DCT coefficients per chunk [from our code]. What happens to the rest (taken from Panda? zeroed?) must be confirmed; if zeroed or Panda-supplied, we may be reproducing the same neglect PDE-Refiner points at. 
- Test: M in {32, 64, 128}; per-frequency std ratio of corrected chunks vs real.
- Confidence that this matters for chaos at dt used: low-medium; for broadband / non-chaos series potentially larger.

M5. Missing invariant-measure / distribution-level signal in the loss
- Literature: DySLIM [STATED], ChaosNexus MMD ablation [SHOWN, with caveats].
- Ours: per-chunk denoising score matching has no term that sees multi-chunk statistics.
- Alternatives: gains come from extra training signal/regularisation, not measure matching per se; or the metric (D_Lyap, sMAPE) used by the authors favours MMD-trained models.
- Test (heavier): closed-loop multi-chunk training with signature-MMD or kl_rg term; compare with plain denoiser at equal compute.

M6. Context parroting / analog behaviour
- Literature: DynaMix [STATED/SHOWN]; context-parroting paper (arXiv 2505.11349) NOT read (fetch blocked).
- Our data: kNN analog matches or beats Panda+corrector on valid metrics (medium-high, low-D chaos). Consistent with "good long-run statistics from library lookup", not evidence of anything about Panda's internals.
- Implication: retrieval-conditioned corrector, or corrector layered on kNN (confirm8 B).

M7. History conditioning as a shortcut
- Literature: PDE-Refiner [SHOWN] extra history improved one-step but worsened rollout.
- Ours: corrector conditions on H=32 history. 
- Test: H in {0, 4, 32}; open-loop one-step vs closed-loop tail metrics. Cheap.

M8. Tokenisation/quantisation specifics (Chronos only)
- Range clipping at +-15 scale units, 4094-bin resolution, non-distance-aware CE, sampling noise. Relevant only to the Chronos arm; no evidence yet it drives rollout shrinkage. Low priority.

M9. sigma0 initialisation heuristic (ours)
- Treating Panda's chunk as a noisy sample at sigma0 is an assumption; sigma0 chosen on validation score2 (linear-friendly). Alternative: learn sigma0 per-series from a one-step-consistency or a classifier (Thermalizer-style).

## 3. Ranked next experiments (cheapest, most discriminating first)
1. Shrinkage-vs-chunk-index diagnostic on existing rollouts (M1) - no new training.
2. Frozen-normalisation Panda rollout (M2) - one wrapper change.
3. History-length ablation H in {0,4,32} (M7) and DCT size M in {32,64,128} (M4) - two small trainings per system.
4. Corrector trained on Panda-own chunks vs real (M3) - two-sided test.
5. Closed-loop multi-chunk training with distribution term (M5) - larger; do only if 1-4 show the per-chunk denoiser is the bottleneck.

## 4. What I did not read (so no claims made)
- Panda App B normalisation inversion and exact window-autoregression procedure (not in the text chunks fetched); Panda appendices after ~350k chars; Chronos horizon>64 procedure; DySLIM Sec 4 and ablations (App G); PDE-Refiner ablations (Sec 4.1 results, Appx E); DynaMix appendix beyond 100k chars; ChaosNexus appendices; KAFFEE beyond first 100k chars; context parroting paper; Zhang & Gilpin; Thermalizer experiments in detail. WebFetch returns a model-summarised view, truncated at 100k-char chunks; quotes should be checked against the PDFs before use in a paper.
