# Denoising go/no-go: pre-registration (v1 written 2026-11-25 ~03:40 IST; AMENDED v2 2026-11-25 ~09:50 Sydney) - both versions BEFORE any long-horizon row has been read
Status of data at v2: the Colab long-horizon queue (suite.py GPU version, SUITE_BASE F then G, NP/CPF/CPG, arms S:T1,S:T3,P,PID, seeds 0,1) was running; only training-loss lines had been seen by Claude. No rollout MAE, spread ratio or distribution metric from the v3 study has been looked at. The laptop queue (suite_master3) is also unread.
Provenance: design follows Outside-review-4 triage (accepted items 1-7). The reviewer's citations are UNVERIFIED; nothing below depends on a citation being correct. Literature on refinement and noise injection (PDE-Refiner-type, pushforward-type) is RECALLED, not read.
Amendment v2 reason (user question "are we sure we are doing the correct denoising thing? there can be multiple ways"): v1 tested only one role of denoising (residual sampler). A no-go there would not say "denoising does not help". v2 declares three roles with separate primaries and a multiplicity rule. Nothing in v1's rules for role A was changed.

## 1. Question (Rule 6)
Does a learned denoising component, used in any of three roles, improve LONG-rollout quality of a Panda-base regression corrector beyond what the regressor alone, a matched residual bootstrap, and an IAAFT-of-context skeleton give?
Roles (each is a hypothesis about what denoising is FOR):
- Role A (residual sampler): restore realistic variability/spectrum around the regressor's mean forecast. Target: distributional quality at steps 336-768. Needs a residual with learnable structure.
- Role RF (refine): after the regressor, apply 1-2 low-noise denoising steps starting from the regressor output (no high-noise sampling). Target: spectrum/detail without large variance injection, with pointwise error not worse.
- Role NZ (noise-augmented regressor): train the regressor with corrupted/self-generated history so chained rollouts are more robust to their own errors (exposure bias). Target: POINTWISE error at h336/h720. Needs no denoiser at inference.
Deferred (not tested here): D denoise the input context; E whole-horizon generator instead of chunk chaining; F joint single net (also demoted to a later comparison).
Competing explanations for any gain or non-gain:
- H1: the learned component captures structure (autocorrelation, spectrum, state dependence) that bootstrap/IAAFT cannot.
- H2: any distributional gain is just variance restoration (the bootstrap reproduces it).
- H3: the base regressor's residuals are essentially unpredictable at the relevant horizons, so there is nothing to learn.
- H4: gains come from the sampling/refinement wrapper (sigma0, calibration, step count), not the learned part (resembles the earlier v3/v4 outcome; that is an observation about those runs, not proof for this design).
- H5 (for NZ): long-horizon error is not mainly exposure bias, so NZ changes little; or NZ only helps by shrinking the forecast toward the mean (check spread ratio).

## 2. Dependency on the regression study (must hold or this experiment is skipped/redirected)
Run only on the configuration chosen from the long-horizon rules L1-L6 (doc Suite-longhorizon-design-and-readout-rules-2026-11-25):
- Base form: CPF if L3 supports it for the type, else CPG.
- Type scope: only types where the regressor satisfies L2 (do-no-harm, <=1.03x Panda at all h). If no type satisfies L2, no corrector-based role is tested; report "base not improved" and consider Panda-only refinement (arm A as base) as an exploratory item.
- Prior stated now: because Panda beat every trained arm at the first chunk on T1 and T2, the honest prior is that most roles fail on T1/T2; the best case is T3 (ETT).
- Dev systems only; test split untouched until one final check (section 9).

## 3. Arms (modular; single net deferred)
- A: Panda chained (reference).
- B: Panda + regression corrector (selected config). Deterministic.
- C: B + conditional residual denoiser D (role A). D predicts the next 128-step residual (truth - B output) given context, B output and Panda forecast; trained on MATCHED OUT-OF-FOLD residuals of B (2-fold split of train windows by system), EDM-style noise conditioning, Heun sampling with fixed small step count; K=8 sampled trajectories per context.
- D_boot: B + residual bootstrap: block-resample out-of-fold residual chunks of B from the same type, scaled by the same calibration as C; K=8. Control for H2.
- RF: B output refined by 1-2 low-sigma steps of the SAME trained D as in C (sigma range capped at the lowest decile of D's training sigmas; step count fixed in advance = 2). Deterministic given the net (K=1) and also reported with K=8 noisy init. Costs no extra training.
- NZ: the regression corrector retrained under the same stopping rule, with two training-time changes fixed in advance: (i) with probability 0.5 per training window the history-side forecast input F and the context tail are perturbed by noise drawn from the out-of-fold residual distribution of B (matched scale), (ii) otherwise clean. No other change. Single-factor contrast vs B.
- Controls reported but not gating: IAAFT skeleton; ridge twin (ridge base + same denoiser); matched-compute table (params, training steps, inference evaluations).
Reminder (review 4, accepted): sigma->inf limit of an L2-trained denoiser is the conditional mean, ours is an L1 regressor, so a single net is not equivalent to R; single net stays deferred.

## 4. Gate G0: residual predictability (run before training any D; applies to roles A and RF)
On out-of-fold residuals of B over 128-step chunks, per type: median lag-1 autocorrelation across windows; spectral flatness of the residual (1 = white); fraction of residual variance explained by a ridge model on (context features, B output) on held-out windows.
Rule: if median lag-1 autocorrelation < 0.2 AND spectral flatness > 0.8 AND ridge-explained variance < 5% on a type, the residual is close to white and unpredictable there; D is not trained on that type (H3 supported there) and roles A/RF are not tested there. NZ does not need G0.

## 5. Metrics (predeclared; trajectory and statistical metrics not merged)
Distribution window: steps 336-768 of the chained rollout (matches the L6 spread-ratio window); pointwise MAE at h96/192/336/720 (context-sd units).
- DM1 (primary distribution metric, roles A and RF): log-spectral distance = mean over frequencies of |log PSD(pred[336:768]) - log PSD(truth[336:768])|, Welch window 128, 50% overlap, fixed in advance; per series, averaged over channels and the 8 windows.
- MAE336/MAE720 (primary pointwise metric, role NZ): series-level means of MAE at h336 and h720.
- Secondary (reported, not gating): |log spread ratio|, occupancy KL on T1 (bins fixed from training data), one-step dynamical-consistency error, irreversibility gap.
- Gating MAE for stochastic arms = MAE of the ensemble MEAN (K=8); also report single-sample MAE and ensemble-median MAE.
Stochastic arms use identical K and identical sampling seeds.

## 6. Checkpoint/stopping rule (frozen now)
For each trained D record three checkpoints per run on separate validation trajectories (held-out SYSTEMS): best pointwise (ensemble-mean MAE), best DM1, best DM1 subject to MAE <= 1.03x B. The gating read-out uses the third. The first two are reported for the trade-off. Eval every 500 steps, patience 1000, cap as in suite.py. NZ uses the same stopping rule as B (held-out MAE).

## 7. Decision rules (type-level, seed mean over >=2 seeds, series are the unit for CIs; 95% CI by series-level bootstrap, 2000 resamples)
Role A, GO for a type requires ALL of:
- G1: C beats B on DM1 by >=15% relative (type mean) AND on >=60% of series.
- G2: C beats D_boot on DM1 by >=10% relative (type mean) AND on >=60% of series (rules out H2).
- G3: ensemble-mean MAE of C <= 1.03x B at h336 and h720 and <= 1.03x Panda (L2).
- G4: CI of the DM1 difference C-B excludes 0.
- G5: spread ratio of C within [0.5, 2]x Panda's (L6); inflating variance alone is already excluded by G2.
Role RF, GO for a type requires ALL of: RF beats B on DM1 by >=10% relative AND on >=60% of series; RF beats D_boot (same K) on DM1 by >=10% relative; MAE of RF <= 1.03x B at h336 and h720; CI excludes 0; spread ratio within [0.5, 2]x Panda's.
Role NZ, GO for a type requires ALL of: MAE336 AND MAE720 of NZ <= 0.97x B (type mean) AND better than B on >=60% of series; spread ratio of NZ not below 0.5x Panda's (excludes shrink-to-mean as the source of the gain) ; CI of the MAE336 and MAE720 differences excludes 0; MAE of NZ <= 1.03x Panda at all h (L2).
"Inconclusive" (report, do not interpret): all point conditions pass but the CI includes 0.
Multiplicity: three role claims are tested in a family; a role may be called supported only if its CI condition holds at Holm-adjusted family level 0.05 across the roles tested. Pre-declared primary role for the go/no-go headline: A (as in v1); RF and NZ are reported as pre-registered secondary roles, not as rescue analyses.
Overall wording allowed (frozen): "denoising role X helps / does not help on type T under this configuration". The statement "denoising does not help" is NOT allowed unless A, RF and NZ all fail on all tested types; even then it applies only to these designs.
Falsifiers: D_boot matches C (H2); G0 says residual white (H3); the gain exists only at an unconstrained checkpoint (trade-off not free); NZ gain accompanied by spread-ratio collapse (shrinkage, H5).

## 8. Expectations stated now (calibration record)
- G0 passes (residual predictable): T1 40%, T2 30%, T3 60%.
- Role A GO: T1 15%, T2 10%, T3 25%; on >=2 of 3 types 10%.
- Role RF GO: T1 15%, T2 10%, T3 20%.
- Role NZ GO: T1 20%, T2 15%, T3 30%. (Reason NZ is higher: it targets a known mechanism, chained error, but the first-chunk pilot says the base already beats the arms on T1/T2.)
- C beats IAAFT skeleton on DM1 on T1: 20%.
- Most likely explanation of any gain from A: H2 45%, H3 30%, H1 20%, H4 5%.
Confidence: low-medium that any role adds anything beyond regression + bootstrap; no result of ours supports it yet.

## 9. Build order and caveats
Build order (only after the long-horizon table is read against L1-L6): NZ first (cheapest, changes training only), then G0, then D (feeds RF and C), then bootstrap control. E, D-input and F deferred.
Caveats: 2 seeds only (finalist re-run with >=3 seeds before any claim); 8 overlapping windows per series; T2 has 12 series from 4 held-out families; ETT split is same channels, later months; out-of-fold residuals use train systems only; DM1 on chaotic series compares against one truth realisation (different attractor visits are penalised); NZ noise scale is tied to B's residual distribution (a different corruption would be a different experiment); Panda training-data overlap with dev systems still unchecked; one final test-split check is allowed once after GO, never for tuning.
