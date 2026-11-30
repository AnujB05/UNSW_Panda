# ProCTI (arXiv 2609.37632v1, NeurIPS 2026): reading notes and what it suggests for our corrector, 2026-11-25
Source: user attached PDF; all 23 pages viewed (13 main+refs, appendix A.1-A.7). Citations inside the paper NOT checked. Nothing here was run.
Paper: Rashid, Le, Masood, Batista, Seneviratne x2 (Sydney / UNSW). Task: diffusion-based imputation of missing entries inside a window (gaps of average length 6 at train r=0.15, test r=0.1-0.7; also whole-attribute drop).

## What the paper does (stated by the paper)
- Token per (t,k) = [x, keep-mask]; window query = mean of token embeddings; learnable prototype bank P (M=32) retrieved by multi-head cross-attention -> regime vector r_b (per attribute) = W_r c_b.
- Conditioning follows FGTI (frequency-aware): high-frequency component h_hf and dominant-frequency component h_dom of the observed window; regime vector injected ONLY into the dominant-frequency branch: h_dom + alpha*r_b, alpha learnable (final ~0.09; sweep 0.1 vs 0.3).
- Standard DDPM epsilon-prediction loss; imputation output X*M + X0_hat*(1-M).
- Theory: Lemma 1 (conditioning on informative Z lowers conditional entropy), Prop 1 (score = local score + regime-guidance score, Bayes rule), Prop 2 (Bayes-optimal denoiser MSE with extra information is <= without it, strict iff Z informative), Prop 3 (equivalent conditions: I(Y;Z|O)>0 <=> Y not independent of Z given O <=> a function of (O,Z) beats any function of O).

## PROVEN vs NOT SHOWN
- Proven (standard, correct as read): Props 1-3 are statements about the Bayes-optimal conditional estimator/score. Extra information cannot hurt the Bayes-optimal MSE.
- Not shown: that the learned prototype module realises any of that gain; that Z is recovered from O at all; "provably improves imputation" in the abstract is about the optimal denoiser, not the trained network.
- Paper's own caveat (Prop 3): if Y is nearly a function of O (strong cross-channel redundancy, Stock/Weather attribute-drop) global conditioning cannot help and BRITS wins; indeed BRITS is best on Weather and Stock attribute-drop.

## OBSERVATIONS from the tables (reviewer reading; cause unknown)
- Table 1 (mean over r in {0.1,0.3,0.5,0.7}, 5 seeds), ProCTI vs FGTI MAE: Gait 0.313 vs 0.332, PhysioNet 0.259 vs 0.362, Weather 0.095 vs 0.113, Beijing 0.153 vs 0.159, Stock 2.223 vs 2.622. SDs overlap on Beijing/Gait.
- Table 8 (paired one-sided tests ProCTI vs FGTI): Beijing t-test significant in 4/8 cells, Wilcoxon 1/8; Gait 5/8; Wilcoxon minimum attainable p with 5 seeds = 0.031.
- INCONSISTENCY: Table 3 variant A (described as the FGTI base) differs from Table 1's FGTI: PhysioNet MAE 0.228 (A) vs 0.362 (Table 1 FGTI); Stock 3.26 vs 2.62; Weather 0.149 vs 0.113; Gait 0.322 vs 0.332; Beijing 0.157 vs 0.159. Against variant A the full model's gain is Gait 2%, PhysioNet 4%, Beijing 3%, Weather 36%, Stock 30%. Possible reasons (not checked): different tuning, different split (validation vs test), different averaging. So the headline "3-30% over FGTI" depends on which FGTI.
- Ablation variants are not monotone (Stock: B 2.63, C 2.47, E 2.27, G 2.86; PhysioNet: F best at MAE). Frozen bank (D) worse than learnable.
- Prototype utilisation: 31-32 of 32 prototypes get > half uniform attention; 27-29 prototypes needed for 90% mass; Fig 9 shows near-flat attention on some windows. So the bank behaves like a smooth learned bias more than a sparse regime selector (observation). No control with M=1 (single learned global vector), random/fixed prototypes with matched parameters, or capacity matching.
- Hyperparameters (bank size, alpha) chosen on held-out validation per Table 6; final tables on test.
- Setting is short-gap imputation inside windows of roughly 100 steps (read off figures; window length not found in text); not multi-hundred-step forecasting.

## Alternative explanations for ProCTI's gains (Rule 2)
1. Regime retrieval carries dataset-level structure (the paper's claim). 2. Extra learned parameters / a learned global offset on the dominant-frequency branch (no M=1 or capacity-matched control). 3. Better tuning of the ProCTI pipeline than of the FGTI baseline (the A vs Table-1 discrepancy). 4. Dataset-dependent: large gains only on Stock/PhysioNet/Weather, where baselines are weakest or numbers largest in scale.
Confidence in the paper's mechanism claim: low-medium. Confidence the technique is worth borrowing as a probe, not as a proven component: medium.

## What could transfer to our corrector (design ideas, UNTESTED)
I1. Forecast-as-imputation with a keep-mask: context and the trusted early part of the base forecast are "observed", the far suffix is "missing". Training with random masks gives a learned hand-off and works with any forecaster's output (forecaster-agnostic). Closest to our v4 net (forecast tokens + noisy-target slot).
I2. IAAFT as alternating projections (spectrum constraint, marginal constraint) and diffusion imputation as alternating (denoise, re-impose known part) are the same shape. A learned denoiser could replace IAAFT's hand-made projections; early forecast acts as the known part. Stage 2 already showed: full IAAFT projection of an R rollout reaches the distribution floor but kills VPT (R_proj VPT 5/0/0), while the hand-off (R for 512 steps, then surrogate) keeps VPT and matches the bar. Any learned version must beat that hand-off.
I3. Prototype bank as a soft, label-free router: replaces the oracle type router by attention over learned regime prototypes; paper's Prop 3 says it only helps if regime info is not recoverable from the window. Our pilot saw type-id conditioning HURT on held-out families (4.4x / 3.4x Panda on T2), so a soft version must be tested against P and PID, with the M=1 control the paper lacks.
I4. Frequency-aware conditioning (dominant + high-frequency components of the observed window) = a learned analogue of the spectrum anchor IAAFT uses.

## Open checks before building anything from this
- Cheap diagnostic: do unsupervised regime features (spectral summary, k-means prototypes on contexts) predict which arm is best per series, measured as routing regret vs the oracle?
- Does a single global vector (M=1) do as well as a bank in our setting?
