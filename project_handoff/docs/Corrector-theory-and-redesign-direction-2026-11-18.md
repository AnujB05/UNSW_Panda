# Corrector: theoretical good/lacking and redesign direction, 2026-11-18
Companion to claude/Rollout-mechanism-map-v2-from-full-papers-2026-11-18.md. Labels: [established] textbook/proven; [paper] stated or shown in a paper (I read statements, not proofs); [ours] our inference; confidence in brackets.

## A. What the corrector is, mathematically
D(x; sigma | h) is trained by denoising score matching on real chunks, so by Tweedie it estimates E[x0 | x0 + sigma*eps, h]; (D - x)/sigma^2 is the score of the noised real conditional law of a 128-step chunk given 32 history steps (DCT basis, first M=64 coefficients through the network, the rest through a Gaussian Wiener skip). v1 runs the probability-flow ODE from sigma0 starting at Panda's chunk; v2 first adds N(0, sigma0^2) (SDEdit-like).

## B. Good (theory)
1. Tweedie/score identity [established]: exact-score limit transports the noised law to the real conditional law. A real generative-sampling justification that Panda's MSE head lacks.
2. Right object for long horizons [established + papers]: beyond a few Lyapunov times the conditional mean is uninformative; the useful output is a sample (GenCast, Sundial argue this). Elementary consequence: a correct sampler has pointwise MSE up to 2x the conditional-mean predictor's, so chunk MSE will rise even when the corrector is right (consistent with the rescale baseline doubling MSE on sine_clean, confirm5; not a proof of anything about our model).
3. Gaussian limit [established]: the Wiener skip is the optimal denoiser for a Gaussian prior; for linear-Gaussian series the AR baseline winning is expected.
4. Unpaired training [paper-supported]: PDE-Refiner's paired "error prediction" model overfit and gave no gain on unseen trajectories.
5. Thermalizer-style monotonicity [paper, statement read, proof not]: KL(mu_tilde || mu) <= KL(mu_hat || nu_s*) <= KL(mu_hat || mu) when the noise level is the KL-optimal s* and the score is exact (data-processing inequality). A "no worse in marginal law" guarantee exists in principle.

## C. Lacking (theory)
1. Misspecified error model [high confidence on the mismatch]: v1 assumes Panda's chunk = truth + isotropic Gaussian noise (adds variance). Panda's failure is shrinkage and missing energy (reduces variance). The monotonicity bound needs the KL-optimal level; ours is tuned on a validation score. Fix candidates: per-band gain G and noise Sigma in a likelihood p(x_P | x), estimated from teacher-forced Panda residuals (a few parameters per band, so far lower capacity than PDE-Refiner's paired model).
2. No control of the closed-loop chain's invariant measure [medium]: training controls the one-step conditional law only. DySLIM, Jiang, Thermalizer Eq. 4 all treat the invariant measure as the missing term. Thermalizer's bound is marginal, not path-law. v1 is a deterministic map (limit cycles possible); v2 injects noise but has no stationarity guarantee. Falsifier: spread of long-run statistics across random restarts.
3. Faithfulness vs realism is unprincipled (SDEdit trade-off, established): large sigma0 forgets Panda, small keeps its errors; nothing says keep Panda's information on early, predictable chunks. Posterior form p(x | h, x_P) proportional to p(x | h) p(x_P | x, h) is the principled version.
4. Finite memory [medium]: order-32 Markov. Takens makes this enough for deterministic low-D systems, not for long-memory series (ar1_slow).
5. High bands independent Gaussian [code, medium]: cannot represent amplitude modulation (bursts, volatility clustering) in bands >= M.
6. Possible memorisation regime [hypothesis, low-medium; general diffusion theory, not from the papers read]: the exact empirical-optimal denoiser is a softmax-weighted average of training chunks (a kernel analog method). A small-data network may approach it, making the corrector a smoothed kNN. Alternatives: undertrained (5000 steps); kNN simply matches the true analog structure of low-D attractors. Falsifier: distance from corrected chunks to nearest training chunk vs real-vs-real.
7. Chunk-boundary consistency not enforced (dc_abs poor for v1; partly circular for kNN).
8. No theorem characterising when correction helps.

## D. Redesign candidates (borrowable parts; none tested)
- Likelihood-guided posterior sampling with per-band gain/noise estimated from teacher-forced residuals; replaces hand-tuned sigma0, restores early-chunk fidelity (guidance toward Panda), addresses C1 and C3. Risk: statistics estimated teacher-forced may not transfer to closed-loop contexts.
- Full-band modelling and spectrum-aware exponential noise schedule (PDE-Refiner); amplitude of high bands conditioned on low-band state (addresses C5).
- Thermalizer-style selective application with a drift detector (denoiser residual at a probe sigma, or distance to library), calibrated on real-vs-real floors; enables do-no-harm.
- Retrieval/analog conditioning (k nearest continuations as conditioning, from the context or a library): can copy like kNN, interpolates beyond it. Novelty vs retrieval-augmented time-series diffusion work must be checked (I recall such work, not verified here).
- Degradation-matched training (cold-diffusion-style): corruption = gain + coloured noise matched to Panda's teacher-forced error statistics instead of isotropic noise. Low-capacity degradation, so should avoid PDE-Refiner's overfitting; hypothesis.
- Optional heavy: 2-chunk unroll with stop-gradient on the first chunk and a distribution term (signature-MMD or kl_rg), small lambda; guard against core collapse (KAFFEE) and avoid backprop through long chaotic chains (Mikhaeil).

## E. Candidate paper framings (honest)
F1 Retrieval-conditioned generative corrector wrapping any frozen forecaster. F2 Zero-shot corrector pretrained on many systems, using only the context, compared with context-only baselines (parrot, DynaMix, Panda, Sundial). F3 High-D / spatiotemporal regime where analogs fail (Thermalizer is the competitor). F4 Analysis/validity paper (mechanisms + parroting baseline + metric validity), weakest for a main track on its own.
Evidence now: kNN >= corrector in low-D chaos; amortisation failed with an unoptimised corrector; high-D untested (confirm8 D). So the framing decision depends on confirm8 D and B and on diagnostics D1-D3.

## F. Plan with gates (today 18 Nov; target mid-Jan; ICML deadline unverified)
1. Now to ~22 Nov: let confirm8 finish; no-training diagnostics: rho^k vs std decay; spectra of corrected chunks above band 64; nearest-training-chunk distance; parrot + kNN on every system. Gate G0 chooses F1/F2/F3/F4.
2. ~Weeks 1-3: confirm9 notebook: v3 components as ablations (likelihood guidance, full band, gate, retrieval), on chaos + noisy + Lorenz-96 + one real dataset; baselines Panda, kNN, parrot, AR, a real unconditional-diffusion Thermalizer, TSDiff-style refiner, DynaMix if available.
3. Weeks 3-5: breadth (>= 30 systems), >= 3 seeds, intervals, two bases (Panda, Chronos); properly optimised amortised/zero-shot version. Gate G2.
4. Weeks 5-7: theory section (monotonicity bound with estimated level; misspecification analysis; rho^k contraction model) and writing. Week 8 buffer.
Kill criteria: parrot/kNN >= v3 on every regime we can evaluate; zero-shot version fails to beat context-only baselines; time.
Open items: ask Toan/Flora what "better rollouts" means outside chaos; verify ICML 2027 deadline; check retrieval-augmented diffusion literature.
