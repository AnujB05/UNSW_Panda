# Roadmap: from a chaos corrector to a broader-system corrector (agreed 16 Nov 2026)

Goal (from Toan and Flora): the main paper should make a broader claim than chaos, i.e. a method applicable to a larger variety of time series, performing well (metrics to be defined). Time available: about 2 months (to mid-Jan 2027).

## Claim ladder (what we can defend; "better than all existing methods on any series" is not defensible)
1. Recipe: fit a small corrector on the series' own history; apply to any frozen forecaster's rollouts.
2. Do-no-harm: never worse than the base forecaster (within intervals) where the base does not collapse (requires a selective gate; our current gate fires on 100% of Panda chunks, so this is NOT yet true).
3. Wins on X of Y datasets against named strongest baselines under a stated protocol, with ties and losses reported.

## Where we are (chaos, observed)
- Panda collapses on 6/6 synthetic chaotic systems at 3584 steps; same-system corrector restores tail KL / swing size on 6/6.
- Beats rescale, tuned noise, Thermalizer-lite (6/6) and test-tuned parrot/DynaBase on 5/6 by mean tail KL (loses on Chen; Rossler margin small; Chen and Sprott-B oracle rows use rebuilt data). See Oracle-baselines-findings.md.
- Not shown: vs from-scratch in-system forecaster, distribution-aware fine-tune, real Thermalizer, TSDiff-style refiner, DynaMix/ChaosNexus; other backbones; real data; seeds; intervals/medians on the oracle comparison; copy-resistant metrics. Accuracy gains beyond in-system data: not supported. Cross-system transfer: failed.
- Literature (closed 14 Nov): closest are Thermalizer (frozen, gated, real-data prior, 2D turbulence, up to ~1e5 steps per its authors) and TSDiff Refine (unconditional prior refines black-box forecasts, short horizons, non-chaotic). No paper found combining frozen zero-shot chaotic foundation model + unpaired real-data denoiser + history conditioning + chunk-wise correction + gate (search-limited, not a novelty claim). See Literature-gap-check-2026-11.md.

## Stages (gates in bold)
Weeks 1-2
- Stage 0: run non-chaos diagnostic notebook (no corrector): Panda, Chronos on sine, noisy sine, quasi-periodic, AR(1), stochastic cycle, seasonal+trend, noisy Lorenz (+ real CSVs). Read against pre-stated rules: H1 general collapse (std ratio < 0.7 or PSD Hellinger^2 > 3x floor on most types); H2 chaos-specific; H3 phase/amplitude drift (std ratio ~1 but chunk MSE and ACF distance grow).
- Stage 1 starts: from-scratch in-system forecaster (same 150 trajectories); distribution-aware fine-tune (rollout loss + MMD); TSDiff-style refiner and proper Thermalizer (unconditional, classifier gate) on Panda, which also ablates history conditioning.
- **Decision D0 (end week 2): H1 / H2 / H3.**
Weeks 3-4
- Stage 1 finish: >= 3 corrector seeds; bootstrap intervals and medians for the oracle comparison; copy-resistant metrics (spectra, Lyapunov, correlation dimension).
- **Gate G1 (end week 4): corrector >= strongest equal-data baseline on >= 4 of 6 chaotic systems with intervals. If not: reframe as diagnosis of long-horizon collapse + modest corrector.**
- If H1: apply corrector to Panda and Chronos on the non-chaotic suite and real data.
Weeks 5-6
- Stage 3 (method improvements, each an ablation): per-DCT-band sigma0 (after a band-energy diagnostic); in-context backtest to set sigma0 without a validation set (use only data before the forecast origin; see delay-aware TTA audit on leakage); lambda-guidance toward Panda's forecast (min -log p(x) + lambda ||x - panda||^2) for predictable series; likelihood/denoising-residual gate.
- **Gate G2 (end week 6): improved variant never worse than base within intervals on series that do not collapse; better where they do.**
Week 7
- Stage 4: probabilistic/generative angle: per-sample correction of sampled Chronos paths; compare DynaMix, ChaosNexus, TSDiff forecasters; CRPS, calibration, spectra.
Week 8
- Write-up and buffer. Start drafting the chaos section from week 4, not week 8.

## Branches on D0
- H1: proceed as above (broad claim viable).
- H2 (flags only on noisy Lorenz): broad claim dead as stated. Pivot: characterise where and why collapse occurs (test the untested mean-regression explanation), chaos corrector as one tool; or look for a different broad gap (e.g. probabilistic forecasters). Decide with Toan/Flora.
- H3: a distribution-matching corrector is the wrong tool for phase/amplitude drift; need an anchoring or fine-tuning style method.

## Main risks
1. No gap outside chaos (kills the broad claim).
2. A from-scratch in-system model beats frozen Panda + corrector.
3. Non-stationary real data (method assumes roughly stationary windows; trend/regime shifts break it).
4. Tuning and reporting on the same metric (sigma0 is chosen on validation tail KL; tail KL is the headline).

## Metrics (to finalise with Toan/Flora)
Long horizon: tail std ratio, PSD Hellinger^2, ACF distance, marginal W1, tail KL (arm-vs-arm only, not comparable to Panda's paper), plus CRPS for probabilistic bases. Short horizon: MSE/MAE by chunk. Always report real-vs-real noise floors and a parrot baseline.

## Assumptions of the method (list agreed 15 Nov)
Stationarity/ergodicity; same-system training; finite memory (H=32); fixed sampling/channels; Gaussian corruption in an orthonormal DCT basis; Tweedie optimum reached; probability-flow ODE valid only if the start at sigma0 matches real+noise (Panda's error is structured, so sigma0 is a tuned knob); Panda's path information assumed worthless after a few Lyapunov times (false for predictable series); invariant-measure metrics ill-posed for periodic series.
