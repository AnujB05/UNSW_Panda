# Unified mechanism: regression base B + conditional denoiser D, on chaotic and non-chaotic types (design and pre-registered readings; written 2026-11-26 BEFORE any denoiser number)

Supersedes the arm definitions in Denoising-go-no-go-preregistration-2026-11-25 where they conflict (see Changes). Does not change that doc's controls or multiplicity rule.

## Question
Is one mechanism, B (type-specific regression) followed by D (denoiser conditioned on B's forecast), useful on both types: non-chaotic (ETT, weather) and chaotic (T1 dev systems)? Hypothesis (user's, not yet tested): regression carries the pointwise load on non-chaotic types and is harmless on chaotic ones; the denoiser carries the distribution on chaotic ones and may help on non-chaotic ones.

## Evidence so far (observations, dev data)
- Non-chaotic: B = ridge + net beats Panda by ~13% at h336/h720; Panda's forecast adds nothing beyond ridge (blend BL/RG 0.998 ETT, 0.991 weather). Spread 0.40-0.63 (truth 1), psd 1.7-2.1 (hand-off ~0.3 ETT / 0.9 weather).
- Chaotic (seeds 0 and 1 agree within 0.3%): B = Panda-anchored net RP/Panda 1.03 (h96, CI excludes 1), 1.003-1.007 (h336), 1.001 (h720); Panda-free RO 1.31-1.34 at h720. Panda spread 0.31, marg 0.61, psd 1.81. Hand-off (Panda 384 + IAAFT): spread 0.98, marg 0.165, psd 1.39, but MAE h720 1.28 x Panda. See Chaotic-lane-findings-2026-11-26.
- Literature (verified): PDE-Refiner authors report that training a model to predict its own prediction errors overfits (dominant frequencies dominate the error); their refiner is trained on noised ground truth.

## Changes vs the 2025-11-25 denoising pre-registration
1. D is trained on NOISED GROUND TRUTH: input y + sigma*eps, conditioned on (context, B's forecast for the same chunk, sigma); EDM-style preconditioning. Not on B's residuals. (Design asked for out-of-fold B forecasts; see Implementation addendum for the deviation.)
2. Both denoiser roles are tested on BOTH types (B passing do-no-harm is an input condition, checked first):
   - RF (light refiner): 1-2 steps at the lowest sigma levels, started from B's forecast.
   - A (sampler): full reverse process started from noise (or from B's forecast + sigma0 noise, variant A0), several samples, median sample for MAE and single samples for distribution.
3. B is the type's regression arm from the lanes: non-chaotic: RO (ridge + net) specialist; chaotic: RP (Panda-anchored). D is the same net recipe on both types.

## Arms (per type)
- B alone; B+RF; B+A; B+A0.
- Controls (not gated): residual bootstrap on B; hand-off (B for 3 chunks, then IAAFT of context); Panda chained; IAAFT-of-context.
- Rollout: each chunk's D output is fed back as context. Chaotic eval = 42 dev systems, 504 windows (gap_check windows); non-chaotic eval = the lane windows (ETT 28 series, weather 21). Seeds: 2 for D.

## Metrics
MAE h96/192/336/720 (context-sd units), spread ratio, psd, marginal Wasserstein, VPT. System/series-level bootstrap CIs (2000) of the mean log-ratio. Effects < 3% not interpreted (Panda varies ~0.6% between processes).

## Pre-stated readings (type-level means)
- DN1 (B do-no-harm, precondition): B <= 1.03 x Panda at every horizon on chaotic; B <= 1.0 x Panda at h336/h720 on non-chaotic. If it fails on a type, D is still run but its gains are reported as relative to B. (Chaotic h96 is 1.03 with CI excluding 1: borderline.)
- DN2 (distribution gain): D arm has psd <= 0.8 x B's psd AND marg <= 0.8 x B's marg AND spread within [0.6, 1.6] (spread outside this range does not count).
- DN3 (accuracy kept): D arm MAE <= 1.03 x B at h96 and h192, and <= 1.10 x B at h720 (more than 10% is reported as a failure).
- DN4 (beats cheap controls): the D arm beats BOTH the residual bootstrap and the hand-off on at least one of psd/marg at equal-or-better h96/h192 MAE. If the bootstrap or hand-off matches D, D adds nothing beyond variance restoration (H2).
- DN5 (conditioning matters): D conditioned on B's forecast <= 0.97 x an unconditioned-on-forecast D on h96 MAE.
- A role passes on a type only if DN2, DN3 and DN4 hold. Multiplicity: three D roles x 2 seeds x 2 types; report all, no selection after the fact.
Priors stated now (guesses, no data): chaotic A passes 30%, A0 35%, RF 10%; non-chaotic A 10%, A0 10%, RF 25%; DN4 failing (control matches D) 50% on non-chaotic.

## Competing explanations for any outcome
- H1 D learns structure (spectrum, state-dependent variance) that bootstrap/IAAFT cannot.
- H2 any distribution gain is variance restoration the controls reproduce.
- H3 B's residuals have no learnable structure at the relevant horizons.
- H4 the gain comes from the sampling wrapper (sigma0, steps), not the learned part.
- H5 (chaotic) the conditional distribution at long horizons is the attractor's, so D mostly regenerates it from the context and Panda's forecast adds little after the first chunks.

## Implementation addendum (2026-11-26, written before any denoiser number; script dn_chaos.py, chaotic type only first)
- B = RP_S_C seed 0, frozen. D = diagonal-EDM denoiser on a 128-step chunk in the DCT domain (hidden 384, 3 FiLM blocks, EDM c_skip/c_out/c_in, per-coefficient prior std from training chunks, loss weighted 1/c_out^2, sigma ~ exp(-1 + 1.4 N)). Inputs: noisy coefficients, B's forecast coefficients (rel. to last value, dropped with p=0.25 so one net also gives an unconditioned D), last 64 context steps rel. to last value. 6000 steps, batch 256, EMA, 2 seeds.
- Training triples: the 2000 train windows x 3 Panda-chain chunks used for RP (6000 triples; 1200 stop triples). DEVIATION: B's forecasts on these triples are IN-SAMPLE (B was trained on them), not out-of-fold. Mitigation observed: B's correction is small (mean|B-Panda| / mean|Y-Panda| = 0.11 on train triples vs 0.097 on stop triples), so in-sample vs held-out B differ little; still a caveat for any result that relies on D using B's errors.
- Role hyperparameters FIXED now, not tuned: A = pure noise start, sigma 6 -> 0.02, 8 Heun steps (Karras rho=7); A0 = B + 1.0 noise, 6 steps; RF = B + 0.15 noise, 2 steps; A_unc = A with B's forecast masked (DN5 comparison). Deterministic ODE sampler; samples differ through initial noise.
- Rollouts: 8 independent rollouts per arm (4 for RF); distribution metrics are means of per-rollout metrics; "_med" arms use the per-step median trajectory (MAE reading).
- Controls: bootstrap = B's forecast + a residual block (Y-B) drawn from training triples each chunk (in-sample residuals; 8 rollouts); hand-off_B = B chain 384 steps then IAAFT of the original context; Panda / IAAFT-context rows come from lane_chaos lane_rows.csv.
- Observation from the dry run (150 steps, 48 windows, meaningless for conclusions): pipeline runs end to end.

## Caveats stated now
Dev data only; 12 windows per chaotic system; one Panda checkpoint; one B checkpoint for conditioning; D trained for the same budget across types; no per-system specialists; eval systems are held out from training systems; in-sample B forecasts in D's training conditioning (see addendum); non-chaotic arms not yet implemented.
