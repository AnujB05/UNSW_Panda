# Stage 2: long-horizon rollouts of the Stage-1 checkpoints - findings, 2026-11-24

Companion to claude/Experiment-queue-after-panda-reference-2026-11-23.md (L1/L2/L3 written before any number) and claude/Stage0b-A3-findings-2026-11-23.md. Inference only on saved checkpoints (seed 0, 0.25M net, 4000 steps): R = direct L1 regression; W2 = wide-noise denoiser; RC = residual denoiser (W2-style noise) trained around R's own forecast (the "regression for the mean, denoiser for the spread" idea). Dev systems A1 Bouali, A2 Rabinovich, A3 SprottH, HELD-OUT series only (15 univariate series per system, context 512, rollout 3584 = 28 chunks of 128). Test split untouched. Metrics: authors' D_stsp, D_H, plus kl_rg, cd_err, VPT (steps until RMS error > 0.5 sd), nrmse128. Bar = IAAFT surrogate of the context (single draw, seed 0).

## Arms
iaaft_ctx (bar), ar, hold, panda (raw, chained); R chained; R_proj / W2_proj / RC_proj = IAAFT projection of the rollout onto the context's spectrum and amplitude distribution; W2 sampled chained; W2s = W2 started from the surrogate chunk + sigma0 noise (sigma0 0.25/0.5/1); RC sampled; RCmean deterministic; h4R_iaaft = R for the first 4 chunks (512 steps) then the surrogate; h4R_W2 = R for 4 chunks then W2 chained.

## Observation: medians over 15 series per system (D_stsp / D_H / kl_rg / VPT / nrmse128)
| arm | Bouali | Rabinovich | SprottH |
|---|---|---|---|
| iaaft_ctx (bar) | 0.044 / 0.045 / 1.14 / 0 / 1.43 | 0.088 / 0.085 / 1.47 / 0 / 1.58 | 0.059 / 0.068 / 0.82 / 0 / 1.40 |
| panda raw | 4.12 / 0.227 / 61.7 / 12 / 0.69 | 4.79 / 0.225 / 63.4 / 79 / 0.48 | 3.29 / 0.206 / 61.6 / 70 / 0.87 |
| R chained | 0.78 / 0.151 / 46.8 / 91 / 0.13 | 2.08 / 0.378 / 23.8 / 50 / 0.63 | 1.09 / 0.232 / 14.0 / 63 / 0.70 |
| R_proj | 0.033 / 0.106 / 1.98 / 5 / 0.85 | 0.077 / 0.173 / 1.66 / 0 / 1.22 | 0.046 / 0.058 / 0.76 / 0 / 1.18 |
| W2 chained | 0.31 / 0.161 / 6.6 / 15 / 0.60 | 0.107 / 0.260 / 2.12 / 3 / 1.43 | 0.060 / 0.202 / 1.05 / 2 / 1.32 |
| W2s sigma0 0.25 | 0.070 / 0.064 / 1.08 / 3 / 1.38 | 0.028 / 0.079 / 1.23 / 0 / 1.51 | 0.021 / 0.076 / 0.71 / 0 / 1.38 |
| RC sampled | 0.150 / 0.272 / 3.41 / 34 / 0.22 | 0.318 / 0.173 / 4.20 / 16 / 1.08 | 0.121 / 0.181 / 1.66 / 45 / 0.83 |
| RC_proj | 0.033 / 0.106 / 1.12 / 2 / 0.67 | 0.077 / 0.173 / 1.50 / 0 / 1.32 | 0.046 / 0.058 / 0.69 / 0 / 1.15 |
| h4R_iaaft | 0.039 / 0.043 / 1.14 / 91 / 0.13 | 0.078 / 0.080 / 1.47 / 50 / 0.63 | 0.047 / 0.067 / 0.82 / 63 / 0.70 |

MAE on the 24 EV windows (single step, no chaining), as ratio to raw Panda (Panda absolute h32/h128: Bouali 0.302/0.529, Rabinovich 0.113/0.348, SprottH 0.127/0.622):
- h32: R 0.30x / 2.58x / 0.75x; RCmean 0.31x / 2.60x / 0.72x; RCsamp5 0.41x / 2.77x / 0.77x; W2 mean 0.68x / 6.8x / 5.2x.
- h128: R 0.22x / 1.37x / 0.77x; RCmean 0.23x / 1.37x / 0.76x; RCsamp5 0.30x / 1.49x / 0.75x; W2 mean 0.63x / 2.4x / 1.27x.

Arm-f (RC) training check (h32 MAE as multiple of its own regression forecast, forecast supplied): mean readout 1.024 (Bouali) / 1.007 (Rabinovich) / 0.959 (SprottH); 5-sample readout 1.34 / 1.07 / 1.03; shuffled forecast 9-10x worse (Bouali) - the net reads the forecast but, with the mean readout, improves on it by at most ~4% (SprottH), one seed.

## Pre-stated readings and outcome
- L1 (some non-bar arm beats iaaft_ctx on D_stsp AND D_H AND kl_rg on >=70% of systems; here 2 of 3): NOT MET. No arm clears the bar on more than 1 of 3 systems (R_proj, W2_proj, RC_proj on SprottH only; W2s0.25 on Rabinovich only), and those margins are small (e.g. D_stsp 0.046 vs 0.059) against a bar that is a single IAAFT draw with no seed spread, so even the 1-of-3 wins are not distinguishable from noise.
- L2 (R's MAE at h128 <= raw Panda on >=2 of 3): MET on the letter (Bouali 0.22x, SprottH 0.77x; Rabinovich 1.37x fails). In-system regression vs zero-shot Panda, so it says nothing about generalisation.
- L3 (denoiser arms not lower than R_proj by >=0.5 nat D_stsp on >=2 of 3): HOLDS (no arm is lower on any system). Caveat: D_stsp is near its floor (0.02-0.09) for all projected/surrogate arms, so a 0.5-nat difference is unattainable there; the rule is weakly informative. RCmean is worse than R_proj by 0.6-1.8 nat.

## Inference and confidence
- Medium confidence (three systems, consistent pattern): at this scale no trained arm beats the IAAFT-of-context bar on long-rollout distribution; raw chained regression keeps pointwise skill (VPT 50-91, and 91 vs Panda's 12 on Bouali in-system) but its long rollouts leave the attractor (D_stsp 0.8-2.1, kl_rg 14-47).
- Observation, not interpretation: pointwise skill and distribution fidelity trade off across arms (projected/surrogate arms: VPT ~0; raw R: poor distribution). RC sits in between (VPT 16-45, D_stsp 0.12-0.32) but is dominated on every reported metric by the free hand-off h4R_iaaft (R for the first 512 steps, then surrogate): same VPT as R and distribution equal to the bar on all three systems.
- Therefore the "do both" objective is already met by regression + hand-off to a surrogate, with no denoiser. This is a known-type hybrid (like the earlier h4_iaaft), so it is not a contribution of the denoiser.
- Low confidence on mechanism. Alternatives not excluded: (1) the IAAFT bar is simply very strong on smooth 3-channel-collapsed-to-1D chaotic series; (2) the denoiser nets are too small/under-trained (W2 on Rabinovich is near AR level at h32); (3) RC was trained on R's in-sample forecasts (residuals optimistic), so its spread is mis-calibrated; (4) D_stsp/D_H/kl_rg may saturate at the floor so they cannot rank the surrogate-class arms; (5) 15 series per system and one seed.

## What would change this
Falsifies "denoiser adds nothing": seeds + a bar with spread, then a W2s/RC arm lower than the hand-off bar by more than seed spread on >=2 systems; or a metric that is not at the floor (longer horizon, multichannel, unseen systems). Strengthens it: same outcome on the 12 dev systems and on Panda-conditioned runs.

## Not established
Anything about non-chaotic data (not run), Panda in the loop, other base models, other seeds, or generalisation of R/W2/RC to unseen systems (all nets trained and tested in-system).
