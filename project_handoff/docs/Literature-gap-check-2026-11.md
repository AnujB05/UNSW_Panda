# Literature gap check (10 Nov 2026), based on the full PDFs

Scope. Read in full (main text): Thermalizer (2503.18731v2), Context parroting (2505.11349v3), Panda (ICLR 2026 version, main text + Appendix F pieces), DynaMix (2505.13192v2, main text only), ECHO (2610.16433v1, main text only), DynaBase (2607.14937v1), Multistep penalty (2410.05572v1). Searched by text only, not read in full: ChaosNexus (2509.21802v2), Position paper (2602.16864v3), Implicit biases (2510.19236v1). Appendices of DynaMix and ECHO not read.

## Verified facts (observation level)
- Panda's own paper: GMM-KL vs Chronos-20M-SFT: Panda better at 512 (3.93 vs 4.72), tie at 2048 (5.63 vs 5.62), worse at 3072 (6.14 vs 5.93) and 3584 (6.39 vs 6.05). Tail-only metric (last 2048 of 3584 steps, Table 17): KL Panda 15.25, Chronos SFT 7.00, DynaMix 3.50; Hellinger 0.49 / 0.34 / 0.35. Alternative KL implementation (Table 15): Panda trails best baseline at every horizon by 11.9% to 32.9%. Authors attribute this to mean regression (their attribution, not tested) and say Panda struggles for lambda_max > 6. They also say a fair comparison to DynaMix is not entirely feasible.
- Thermalizer: unconditional denoiser on single-state equilibrium snapshots, black-box emulator, noise-level classifier gate, s_init and s_stop tuned per setting by brute force. Only 2D Kolmogorov and 2-layer QG fields. No low-dimensional ODE, no foundation model. Reports MSE curves, spectra, autocorrelation as figures, no scalar accuracy metrics. States isotropic Gaussian assumption as main limitation; lists other domains (even LLMs) as future work.
- Context parroting: copies the best-matching context motif. On 135 dysts systems (context 512, 300 steps) beats Chronos, Chronos-Bolt, TimesFM, TimeMoE, Moirai, DynaMix on sMAPE and attractor KL (figure only). Panda is not in the paper. Authors say parroting can "game" short- and long-term metrics and that they do not propose replacing foundation models. Hybrids with classical methods listed as future work.
- DynaMix v2: 10k-parameter MoE of almost-linear RNNs, trained with sparse teacher forcing on 34 3D systems. Beats Chronos, Mamba4Cast, TimesFM, TTM on Dstsp and D_H. Panda is not mentioned anywhere in this version. Chronos beats DynaMix on Traffic (Table 1).
- DynaBase: DynaMix reduces to a recursive affine nearest-neighbour map; alpha = 0 is exactly context parroting, which is periodic and cannot be chaotic (Thm 3); alpha about 1.01 gives chaos; one-step-MSE training pushes alpha below 1.
- ECHO: black-box corrector for frozen TSFMs on real-world series (ETT, Exchange, Weather, Electricity, PEMS08, Solar). Bounded gate (g_max 0.5), retrieval of 20 analogues, per-series ridge residual map from paired past errors. MSE gains 5.6% to 14.4% (macro) on 5 backbones; long-horizon (128-step recursive calls) 6.9% to 8.5% MSE; MAE gains small. No chaotic data. How base forecasts are produced during AnalogE pretraining is not stated in the main text.
- ChaosNexus (text search): Dstsp 1.206 vs Panda 2.369; sMAPE gaps within error bars; MMD ablation hurts fidelity. New model, not a corrector.
- Multistep penalty: training-side fix, FNO/UNET on 2D turbulence and Gulf Stream data. Not a corrector, not a foundation model.
- Position paper (text search): discusses exposure bias only in the sparse/generalised teacher forcing context; no mention of post-hoc correctors, denoisers or Thermalizer found by search.

## Retractions
- "DynaMix authors say Panda's training included variations of their test systems": came from a web version I do not have; not in the attached v2 PDF. Unverified.

## Verdict on the gap
- Original 4-way claim (real-data training, sharing, gating, correcting frozen chaotic forecaster): NOT supported. Thermalizer covers real-data-trained, frozen black-box, gated. ECHO covers gated + shared checkpoint on TSFMs. Our own test did not support sharing.
- Surviving narrow gap (medium confidence, search-limited): no paper found applies an unconditional, real-data-trained score-based prior to repair long-horizon rollouts of a frozen zero-shot chaotic foundation model, although Panda's own paper documents the long-horizon failure and rivals either train new models (DynaMix, ChaosNexus) or copy context (parroting).
- Accuracy (MAE) is not a gap: in-system baselines (MLP, kNN, fine-tuning) match our gain; ECHO's MAE gains are small; chaos caps pointwise error.

## Important mismatch to fix
Our rollouts are 6 x 128 = 768 steps (about 7 Lyapunov times on Lorenz). Panda's documented failure (mean regression) is at 2000 to 3584 steps. Our evidence is about earlier exposure-bias degradation, not the long-horizon collapse. Also our NND is blind to flat-line collapse and can be gamed by copying.

## Must-run before claiming
1. Panda's own long-horizon protocol (L_pred 512 to 3584, tail KL and Hellinger, Table 17 style) with and without the corrector.
2. Baselines: context parroting, DynaBase (alpha about 1.006 zero-shot), DynaMix, MMD-regularised fine-tuning, Thermalizer-style per-state denoiser with classifier gate.
3. Copy-resistant fidelity metrics (novelty of generated segments, Lyapunov exponent, spectra, correlation dimension).
4. Real data: Panda's double pendulum, eigenworms, 28-circuit recordings.
5. Gate selectivity on Panda (currently fires on 100% of chunks).
Falsifier: parroting or DynaBase plus a short-horizon handoff matches the corrector on fidelity and accuracy.
