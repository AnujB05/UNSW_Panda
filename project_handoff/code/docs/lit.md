# Literature check for the v3 axes (2026-11-19, v2: full-text read)
Supersedes the first version, which came from fetch-tool summaries. All three papers were uploaded and read in full (text extracted with pdftotext; sections 1-4 and appendix of DynaMix, RATD through limitations, TimesFM-ICF through ablations/conclusion; figures not inspected visually). Labels: [PAPER] stated in the paper text; [OURS-INFERENCE] our deduction, not stated by the authors.

## 0. Corrections to the earlier version
- WRONG earlier: "baselines include ... Panda". [PAPER] DynaMix compares Chronos (t5 and bolt), Mamba4Cast, TinyTimeMixers, TimesFM, and custom-trained AL-RNN / Neural-ODE / reservoir computers. The word "Panda" does not occur in the paper. So DynaMix tables are NOT a cross-check of our Panda numbers.
- WRONG earlier: "Table caption T_C = 512". [PAPER] main 54-system results use T_C = 2000 (Fig 4, Table 9); T_C = 512 is Fig 23 / Table 10.
- Training-system list: still not named in the text [PAPER: "34 chaotic and cyclic 3D systems from Gilpin 2022, Fig 10"]. But the 54 TEST systems are listed (Table 9). [OURS-INFERENCE] the 34 training systems are the dysts 3D systems not in that list.

## 1. DynaMix (arXiv 2505.13192, NeurIPS 2025)
Facts [PAPER]:
- Model: J=10 AL-RNN experts, latent M=30, P=2 ReLU units, ~10k parameters; gating = single-layer CNN (3 channels, kernel 2) over the context + state-attention + 2-layer MLP + softmax. Context length flexible. Trained ~0.6M series of length 550, standardized, +5% Gaussian noise, context 500, sparse teacher forcing tau=10, MSE, RAdam, 2000 epochs on CPU.
- Evaluation: D_stsp = KL on binned state space (m=30 bins/dim for 3D; m=5 for Lorenz-96; m=20 empirical), D_H = Hellinger distance of smoothed power spectra, MASE over 10 steps; trajectories of T=10,000 steps; median +- MAD over 54 test systems. Their short-term error is only 10-step MASE.
- Ablations (Fig 9): removing CNN, attention, or too few experts (<5), replacing STF by BPTT, or restricting the corpus to Lorenz-type systems, all hurt. Swapping AL-RNN for clipped PLRNN changes little; LSTM/vanilla RNN/RC experts hurt.
- Empirical (Table 1): wins D_stsp on most datasets but loses Traffic (0.81 vs 0.40 Chronos-t5-base) and has worse MAE on ETTh1 (4.92 vs 3.22) and Traffic. Not a clean sweep.
- Custom-trained comparison (Table 6): DynaMix D_stsp 3.8 vs AL-RNN 3.86, Neural-ODE 3.43, RC 1.33 (RC clearly better on D_stsp); D_H DynaMix 0.16 is worse than all three (0.08-0.09).
- Lorenz-63 max Lyapunov 0.96 (DynaMix), 0.02 (Chronos), 0.87 truth. Lorenz-96 6D (Table 2): D_stsp 1.93 vs 12.74 Chronos-t5-base.
- Stated limits: non-stationarity, tipping points, multiscale, wrong embeddings (Fig 31); they say context parroting is a failure mode and cite Zhang & Gilpin.
- Weights/code: DynaMix-python and -julia repos named. Not tested here.
What this does and does not establish:
- Observed (their runs): a 10k-parameter model trained only on dysts 3D flows beats general TSFMs on binned KL and spectrum distance across 54 dysts systems.
- Not established: that it beats strong non-learned baselines (kNN analog, IAAFT, AR, parroting-aware copies). Their comparison set has no analog/surrogate baseline. Our confirm9 found IAAFT/AR matching psd/w1 "by construction" and parrot winning dc; DynaMix's D_H would likely be matched by a surrogate (hypothesis, untested).
- Not established: which component matters causally beyond the listed ablations; "corpus diversity" is tested only by a Lorenz-only restriction.
Overlap with OUR splits [OURS-INFERENCE from Table 9 names, normalised string match]: of our 29 frozen test systems, 10 are in DynaMix's 54-system TEST list (hence unseen by DynaMix): Hadley, HindmarshRose, ItikBanksTumor, Lorenz84, SprottS, SprottTorus, Torus, WindmiReduced, YuWang, YuWang2. 19 of ours are not in their test list, so are probably in DynaMix's TRAINING set or not in their 88 (cannot tell from text). Also 19 of our 52 pretrain and 2 of 11 val systems are in their test set (irrelevant for them, but fine). Consequence: a fair DynaMix comparison should use those 10 systems only (low power, n=10), or all 29 with the other 19 flagged as potentially seen by DynaMix.
Metric implication: their D_stsp is a coarse histogram KL (30 bins in 3D = 27k bins; with 10,000 points mostly empty bins, estimator sensitive). Our kl_rg (GMM, tail 2048) is not numerically comparable. Any head-to-head must recompute both with one estimator.

## 2. RATD (arXiv 2410.18712, NeurIPS 2024)
Facts [PAPER]:
- Non-autoregressive diffusion (CSDI/DiffWave-style transformer); database D^R = whole training set (Electricity/Wind/Exchange/Weather) or class-balanced subset (MIMIC). History embedded by a frozen pretrained encoder (TCN chosen), L2 nearest k in embedding space, retrieved the FUTURE segments x[n:n+h] of matched windows; fed via Reference Modulated Attention (history, side info, concatenated references).
- Setup: history 168, horizons 96/192/336, averaged; n=256 per category and k=3 chosen; "simply increasing k does not show significant improvement"; larger database helps.
- Ablation (Table 3): no references vs random references: random is WORSE than none (Electricity MSE 0.379 -> 0.471); DTW/Pearson retrieval gives ~no gain or small; learned-embedding retrieval gives large gains (Electricity 0.379 -> 0.161 with TCN); the choice of encoder matters little.
- Limitations: transformer cost with many variables, ~10 h retrieval preprocessing.
Not in the paper [PAPER-absent]: autoregressive rollout, chaotic data, long horizons beyond 336, zero-shot across datasets (database comes from the SAME dataset's training split), exclusion of the query's own window when retrieving for training samples (not stated; I did not find it; leakage risk cannot be assessed from the text).
Relevance to axis A1 (hypotheses): (i) random references hurt, so a retrieval conditioner needs a relevance filter or the denoiser must learn to ignore; our kNN-analog arm is the non-learned analogue. (ii) Their gains are in-domain on stationary-ish benchmarks, where nearest-neighbour futures are informative; our held-out-system setting differs, and they offer no evidence for it. (iii) Retrieval-conditioned diffusion is not novel; our possible angles are closed-loop corrector use and held-out systems. Confidence: high on the facts above, medium on novelty (only literature I searched/read).

## 3. TimesFM in-context fine-tuning (arXiv 2410.24087, Das et al.; Google)
Facts [PAPER]:
- Continued pretraining of TimesFM so the context holds the target history plus up to n-1 in-context examples from related series; learnable separator tokens, cross-example attention, no absolute positional encodings; context groups built at time-series level or dataset level (n=50 examples per context in training); Wiki datasets excluded from this stage.
- Evaluation: Monash subset and ETT (ETTh1/h2/m1/m2, horizons 96 and 192) not seen in pretraining; claims ~25% MAE improvement over nearest baseline on ETT, comparable to per-dataset fine-tuned TimesFM; performance increases monotonically with the number of in-context examples (ETTh1/h2, Fig 7).
- Related examples are chosen by dataset/series membership (same dataset or same series), not by similarity search at inference time.
Not in the paper: autoregressive long rollouts, chaotic systems, distribution-level metrics, any failure analysis. Horizon is at most 192 on ETT.
Relevance (hypotheses): supports the idea that related-series examples in context help a pretrained forecaster (axes A1/A2), but for a short-horizon MAE objective in-domain. It does not tell us whether the benefit survives closed-loop 3,584-step rollouts. TAFAS (2501.04970) and arXiv 2602.20307 remain TITLE ONLY: not read.

## 4. Net effect on the v3 plan
1. Add DynaMix as a baseline only with a shared estimator and with the 10-system clean subset flagged; try the HF weights from the user's machine (sandbox download untested).
2. Do not claim novelty for retrieval-conditioned diffusion; frame A1 as closed-loop corrector with held-out systems, and keep the kNN-analog arm as the comparator.
3. RATD's random-reference result is a concrete falsifier for A1: a retrieval conditioner that is not better than "no reference" or hurts with random references is not using the references.
4. DynaMix's absence of surrogate/analog baselines means our IAAFT/AR/kNN results are an independent reason a reviewer would ask for them; this strengthens (not weakens) keeping them.
5. Still unchecked: test-time-adaptation papers; whether DynaMix training systems overlap our test set (inferred only).
