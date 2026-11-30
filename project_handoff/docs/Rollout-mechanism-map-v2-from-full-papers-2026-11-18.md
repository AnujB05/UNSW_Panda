# Rollout mechanism map v2 (from the PDFs themselves), 2026-11-18
Supersedes claude/Rollout-mechanism-map-2026-11-18.md (v1 was built from fetch summaries; several v1 gaps are now closed).
Labels: [SHOWN] numbers/figure in paper; [STATED] authors assert; [AUTH-SPEC] authors speculate; [OURS] our inference; [CODE] read from our corrlib.py.

## 0. Reading coverage (honest)
Read as text, rollout-relevant sections in full: Panda (Sec 3-5, App B, F.5, F.6, L), context parroting (Sec 3-6), Thermalizer (Sec 1-6 incl. limitations; appendix only grepped), PDE-Refiner (Sec 3-4, limitations, App E.4), DySLIM (Sec 4-5, conclusion; appendices only grepped), MPNN (pushforward + bundling sections, survival ablation), TimesFM (architecture, AR decoding, limitations), GenCast (Sec 1-3).
Read only by targeted grep + the passages around the hits: Mikhaeil (Thm 1/2, sparse forcing), Jiang (abstract/intro/losses), Sundial (mode-collapse appendix, normalisation, TimeFlow), Timer-XL (normalisation note), KAFFEE (abstract, DPC definition, mechanisms).
Not read: most appendices, all proofs, KAFFEE experiments in full, Timer-XL attention analysis, GenCast evaluation sections.
So "line by line" was NOT achieved for all 13 papers (about 2.5M characters of text).

## 1. What each paper actually establishes about rollout
Panda (2505.13755 / ICLR 2026 version)
- Encoder-only, fixed 128-step linear head on mean-pooled patch tokens; patch 16 stride 16; context 512; trained ONLY with MSE; trained on 3 randomly sampled channels; 100k its [STATED, App B]. Per-channel instance normalisation of trajectories [STATED, Sec 3]; how it is inverted in window autoregression: NOT stated in the text.
- Authors state the design goal: "maximizes short-term pointwise accuracy, known as predicting the weather" (not climate) [STATED, Sec 4].
- Long rollout via window autoregression [STATED]. Tail metrics on t in [1536, 3584] (their own "mean regression regime"): Panda KL 15.25, Hellinger 0.49 vs Chronos-SFT 7.00/0.34, Chronos-200M 7.37/0.36, DynaMix 3.50/0.35 [SHOWN, Table 17]. I.e. Panda is the WORST of the listed models there; its advantage is in the 128-512 range.
- Authors attribute failure at lambda_max > 6 to mean regression ("likely") [AUTH-SPEC]. Mean regression is called "a common failure mode for TSFMs on very long horizons" [STATED]; no ablation isolates its cause.
- MLM pretraining hurts rollout; dynamics embedding helps rollout [SHOWN, Fig 3; limitation in Sec 6].

Context parroting (2505.11349)
- Parroting = nearest-neighbour in delay space over the CONTEXT, copy continuation. Beats Chronos, Chronos-Bolt, TimesFM-2, Time-MoE, Moirai-2, DynaMix on sMAPE and attractor KL on 135 dysts systems [SHOWN, Fig 2]; top-3 on all 4 SciML tasks (von Karman vortex street, ECG, 28 coupled circuits, Kuramoto) for MAE, MSE and KL [SHOWN, Tables 1-3].
- MSE models (TimeMoE, TimesFM) "lose diversity and regress to the mean" [observed, qualitative, Fig 6]; Chronos parrots, which the authors attribute to cross-entropy on quantised tokens, citing other work [AUTH-SPEC].
- Authors say parroting "can effectively game both short- and long-term accuracy metrics" and that future work should measure capabilities orthogonal to parroting [STATED]. Their KL uses the same Gaussian-mixture sampling estimator as our kl_rg.
- Parroting assumes a stationary measure [STATED].

Thermalizer (2503.18731)
- Theory: with one-step Markov model, KL(path law) drift grows linearly in horizon, and test-time state law mu_hat differs from the training law mu (distribution shift) [shown mathematically, Eq. 1-3; informal].
- Method: frozen emulator + separately trained diffusion model of the stationary measure over the STATE (no history conditioning in the algorithm), plus a noise-level classifier head; denoise only when predicted noise level > s_init, down to s_stop. About 140 corrective calls per 10,000 steps on QG with the U-Net [SHOWN]; autocorrelation unchanged [SHOWN, Fig 5]; stable to 1e5 steps, some configs with imperfect KE spectra [SHOWN, Fig 6].
- Limitations stated: isotropic-Gaussian-perturbation assumption; s_init and s_stop must be brute-force tuned per emulator/thermalizer pair [STATED].
- Domain: 2D Kolmogorov flow and QG turbulence (high-dimensional). No low-dimensional ODEs, no foundation models.

PDE-Refiner (2308.05732)
- Claim and evidence: one-step MSE neglects low-amplitude Fourier components; refinement steps 2-3 improve those components while the highest-amplitude wavenumber's error does not improve [SHOWN, Fig 4]. Stable rollout 75 s -> ~100 s on KS [SHOWN].
- Negative/controls [SHOWN, Sec 4.1]: 4x parameters gives about +5%; ensemble of 5 MSE models <= 80 s; zeroing wavenumbers above 60 and mean removal gives no gain; pushforward gives no gain in their KS setting; Sobolev loss and MNO no gain; "Error Prediction" (a model trained to predict another MSE model's errors, i.e. a PAIRED corrector) quickly overfits and gives no gain on unseen trajectories.
- Diffusion ablation: standard diffusion with cosine noise schedule ~ MSE baseline; exponential schedule with very low sigma_min improves it by >10 s [SHOWN]. sigma_min is "chosen based on the frequency spectrum of the data" [STATED].
- More history input improves one-step error ~10x but worsens rollout; explained by consecutive-input differences being highly correlated with the target residual, so the net models a second-order difference [STATED + SHOWN in App E.4 on KS only].
- Limitation: tested on in-distribution test trajectories only; extrapolation to other viscosity untested [STATED].

DySLIM (2402.04467)
- Short-horizon training "overfits short-term dynamics"; one-step loss can give wrong invariant measure; Curr blows up past the trained horizon, Pfwd converges to the wrong attractor [STATED, Fig 1 qualitative]. Fix: MMD (rational-quadratic mixture kernel) between true and learned pushforward measures, conditional and unconditional terms.
- Their finding: unconditional regularisation is useful for small state dimension with large batches, and becomes uninformative as dimension grows [STATED, Sec 4]. One-step objective was too unstable on KS even with regularisation [STATED, Sec 5.2].
- Needs lambda and kernel bandwidth tuning [STATED].

MPNN (2202.03376)
- One-step training: small errors accumulate and the input distribution shifts after a few steps [STATED]. Fixes: temporal bundling (K steps per call, fewer shifts) and pushforward (2-step unroll, backprop last step only). Survival ratios improve with pushforward; Gaussian-noise training also improves stability but lowers accuracy [SHOWN, Fig 5]. NOTE: conflicts with PDE-Refiner, where pushforward did not help (different model/data).

Mikhaeil et al. (2110.07238): gradients of loss through chaotic RNNs explode exponentially with horizon (Thm 2); remedy: sparse teacher forcing [proof in paper; I read statement, not proof].

Jiang et al. (2306.01187): invariant-statistics losses (Sinkhorn on chosen summary statistics, or contrastive-learned features) preserve long-run statistics; I read abstract/intro only.

TimesFM (2310.10688): decoder-only; output patch longer than input patch to cut the number of autoregressive steps; on ETT 512-step horizon MAE falls monotonically with output_patch_len 8 -> 128 [SHOWN, Fig 3b]. Normalisation: only the mean/std scaling part of RevIN [STATED]. Limitations section does not discuss rollout collapse.

Timer-XL (2410.04803): says instance normalisation "leads to special problems in decoder-only Transformers (e.g., unmatched statistics in multi-step autoregression)" [STATED, App E]; the evidence given (Table 16) is 672->96 forecasting, not a long rollout.

Sundial (2502.00816): MSE gives "over-smooth predictions ... global-optimal for this loss", called mode collapse [STATED, App C.1]; TimeFlow (flow-matching) loss and multi-patch prediction (fewer AR steps); CRPS comparison across objectives [SHOWN, Table 7]; stationarisation re-normalisation [STATED].

GenCast (2312.15796): conditional diffusion on previous TWO states, fresh noise each step, trained on one-step, rolled out 30 steps; samples are sharp with matching spectra, ensemble mean is blurry like MSE models [SHOWN, Fig 2]. Weather, not chaotic ODEs.

KAFFEE (2605.31547): "DPC gap": open-loop multi-step likelihood objectives can penalise Jacobian-product volumes and so contract the learned core ("core collapse") [STATED, shown on AL-RNN stochastic Lorenz-96]. Relevance to us: warning about multi-step likelihood-style training; I did not read its experiments in full.

## 2. Mechanism map (consolidated)
M-A. MSE -> conditional mean -> per-pass contraction, compounded by scale equivariance.
- Evidence: Panda is MSE-only [SHOWN/STATED]; MSE minimiser is the conditional mean (textbook); literature observes mean collapse / blur [parroting, GenCast, Sundial: STATED/observed]. Our confirm5: one-step std ratios sine_noisy .92, ar2 .48, ar1_slow .42 match teacher-forced ratios, and Panda is scale-equivariant (output/input std flat across alpha 0.2-1) [observed, project doc]. Closed-loop late energy in all bands ~0 on stochastic series [observed].
- [OURS, inference]: scale equivariance means a fixed per-chunk gain rho<1 compounds geometrically (std_k ~ rho^k). Not directly tested.
- Alternatives: (a) exposure bias: contexts built from Panda's own output are off-distribution and cause extra shrinkage beyond rho^k; (b) chaos: after a few Lyapunov times the conditional mean of the future is genuinely near the mean for ANY MSE forecaster; (c) head design (mean-pooled tokens) limits what a 128-step head can output. 
- Test: compare measured per-chunk std decay with rho^k computed from teacher-forced ratio; if decay is faster, (a) contributes. Uses existing data.
- Confidence: High that MSE gives contraction on noise-driven series; Medium for compounding-by-equivariance; Low that this explains the chaotic-system collapse.

M-B. Off-manifold drift / distribution shift in closed loop (exposure bias).
- Evidence: Thermalizer theory + experiments (turbulence), MPNN survival results, DySLIM figure. For us: confirm5 shows EXCESS high-band energy ("roughness") on smooth deterministic series [observed, but bands carry <1e-4 of energy].
- Alternatives: roughness is a harmless artefact of tiny-amplitude bands; or drift is chaos-driven predictability loss.
- Confidence: Medium that drift matters for chaos; the literature evidence is on emulators trained one-step on high-dimensional flows, not on Panda.

M-C. Neglected low-amplitude spectral content.
- Evidence: PDE-Refiner Fig 4 [SHOWN on KS]; our confirm5: Panda's teacher-forced error/real ~1.0 in every band above band 0 on stochastic series, i.e. almost no energy produced there [observed]. Same phenomenon, different setting.
- Remedy in literature: iterative denoising with exponentially decreasing noise down to a sigma_min below the smallest relevant amplitude [SHOWN].
- Confidence: Medium-high that the same effect exists in Panda on noisy series; whether it drives long-run collapse is not isolated.

M-D. Number of autoregressive steps / bundling.
- Evidence: TimesFM Fig 3b (ETT), MPNN bundling, Sundial multi-patch. Panda already outputs 8 patches per call. Not tested on chaos.
- Confidence: Low-medium; plausible but only indirectly supported for our setting.

M-E. History correlated with target (second-order-difference trap).
- Evidence: PDE-Refiner, KS PDE with small dt, one-step input differences [SHOWN]. Transfer to our corrector (32 relative history values, chunk of 128, different dt) is unestablished. GenCast uses 2 states [STATED].
- Confidence: Low as a claim about our corrector; cheap to test (H in {0,2,8,32}).

M-F. Normalisation mismatch in multi-step AR (Timer-XL says so for decoder-only models) - [AUTH-SPEC/STATED without rollout experiment]; Panda's treatment unknown. Our confirm5 scale-equivariance result makes re-normalisation drift unlikely to be a separate cause, but not excluded. Confidence: Low.

M-G. Parroting / analog structure: simple analog forecasting matches or beats FM rollouts on attractor metrics [SHOWN, parroting paper]; our kNN beat Panda+corrector on valid metrics in low-D chaos [observed, confirm7]. Implication: "beats Panda" is not "SOTA".

## 3. Our corrector: good and lacking
Good (evidence):
- Restores tail spread and long-run statistics for Panda on chaos at 3584 steps (confirm4/7; medium-high). Consistent with the generative-vs-mean principle (GenCast, Sundial, PDE-Refiner).
- Unpaired design (trained on real windows) is supported by PDE-Refiner's "Error Prediction" baseline overfitting and by Thermalizer being unpaired. Modular and frozen-base, like Thermalizer.
- Beat our own Thermalizer-lite 6/6 (project doc; our implementation, not the authors').
Lacking:
1. Baseline: parroting/kNN (a published baseline) is >= us on chaos; the paper's claim must rest on regimes where analogs cannot work.
2. No drift-triggered selectivity. Thermalizer corrects ~140 of 10,000 steps with unchanged autocorrelation; ours corrects every chunk (roadmap: "gate fires on 100% of Panda chunks"; do-no-harm unmet). Our dc_abs (one-step consistency) is poor for v1 on chaos [observed, confirm7; partly circular for kNN].
3. [CODE] Network only models the first M=64 of 128 DCT coefficients; for k>=M denoise_coef uses the Gaussian skip path only (c_skip = s^2/(sigma^2+s^2), F padded with zeros). Probability-flow ODE for that path gives c_final = c0 * s/sqrt(sigma0^2 + s^2). So v1 leaves Panda's high-band content (near 0 on stochastic series) essentially unchanged and cannot restore it; v2 (noise_init) re-creates it as independent Gaussian noise at the correct per-coefficient variance but with no temporal structure or conditioning. [OURS, medium] This matches recipe choices (v2 on sine_noisy, ar2, quasi_periodic; v1 on chaos). Testable: spectrum of corrected vs real chunks above band 4.
4. Error model is isotropic Gaussian at a single sigma0 per series (same limitation Thermalizer states); roadmap already plans per-band sigma0.
5. No multi-chunk/distribution-level signal in training (DySLIM, Jiang, ChaosNexus); literature caution: gradients through chaotic chains explode (Mikhaeil), multi-step likelihood can collapse the core (KAFFEE), pushforward evidence is mixed (MPNN vs PDE-Refiner), unconditional MMD gets uninformative in high dimension (DySLIM).
6. Trained per series on its own history; cross-system transfer failed in the amortization test, but that test used this same unoptimised corrector (limited: 3 pool systems, 1 seed).
7. Stationarity assumed (parroting and our windows alike).
8. Evaluation: metric validity only on series where IAAFT/AR surrogates are separated from real; none on linear-stochastic series.

## 4. Not just chaos
- The contraction mechanism M-A is generic to MSE-trained forecasters; literature outside chaos (parroting paper: ECG, circuits, Kuramoto; Sundial/GenCast: general series, weather) supports the "mean collapse" idea qualitatively, but I found NO paper that measures >1000-step closed-loop rollouts of a TSFM on non-chaotic real series. Our confirm5 stochastic-series collapse is the only direct evidence here.
- Chaos-specific: Lyapunov-based claims, attractor KL; parroting works because the attractor is revisited. Where analogs fail (non-stationary, short context, high dimension, probabilistic outputs) is where a corrector has room.

## 5. Next steps (each with a falsifier)
1. No-training diagnostics: (i) rho^k vs measured std decay; (ii) spectrum of corrected chunks, bands >= M; (iii) per-chunk rate of drift (distance to library) vs chunk index.
2. Ablations on the corrector: M in {32, 64, 128}; H in {0, 2, 8, 32}; sigma0 per band.
3. Drift-triggered correction (Thermalizer-style gate) with do-no-harm test.
4. Parrot + kNN as mandatory baselines everywhere; add corrector-on-kNN (confirm8 B).
5. Only if 1-4 point to the per-chunk denoiser as bottleneck: closed-loop training with stop-gradient and a distribution term.
