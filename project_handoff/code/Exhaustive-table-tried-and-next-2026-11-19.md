# Exhaustive table: everything tried, why it did / did not work, what to add or change (2026-11-19; updated with V3Q-V3U and the V3V plan)

Scope: all runs recorded in the project docs plus V3H-V3P. Regime tag: **C** = chaotic, **N** = non-chaotic (stochastic, periodic, quasi-periodic, real), **B** = both / untested split. Confidence is for the "why" column, not for the observation. Rows say which system set they come from, because sets differ: *toy* = 3 systems, own-system corrector; *LH* = 3-6 long-horizon systems, own-system corrector; *conf* = synthetic series, 8 per type; *test* = held-out test split (n valid per metric); *dev10* = 10 clean dev chaotic systems; *dev53* = full dev pool (11 val + 42 "ambiguous", label uncertain). One seed everywhere. No row below has a confidence interval over seeds.

## 0. Read this first (what the whole table says)

1. **Observed.** No learned corrector variant beats a context-only surrogate (IAAFT of the context) on any validity-passing metric on chaotic systems. Panda adds little in the pretrained v2 pipeline (flat_v2 ~ v2). This holds for v2, calibrated v2, projected v2, surrogate-started v2, and A3.
2. **Observed.** What the corrector reliably does: repairs Panda's collapse (kl_rg 24/24, tail KL 6/6 own-system) and restores amplitude/spectrum on stochastic series. Bars that are easy to clear (Panda collapses; AR/IAAFT-level statistics).
3. **Observed (V3P, new).** `dc_abs` is set by phase coherence of the low/mid DCT band (coefficients below ~32-64 of 128), not by the high band; and dc has a ceiling near 6.7 nats that random-phase generators already reach.
4. **Observed (V3O).** The only non-copying generator that went below IAAFT on dc on all 10 dev systems is an in-context NVAR fit (median ~0.7 nats, 2/10 by >=1 nat; Chua is an existence proof on both dc and KL), but it is unstable on most systems.
5. **Inference (medium).** The missing ingredient is **system-specific local dynamics from the context** (flow information), not spectrum, marginal, high-band noise or stitching. Everything the corrector currently has is a pooled prior over 51 systems plus 32 history samples.
7. **Observed (V3Q-V3U, 2026-11-19/20).** The pretrained corrector behaves as a pooled texture/marginal prior, not a dynamics model: real history gives no dc benefit (V3Q); mid-band denoising skill is real and generalises, low bands 1-15 have skill <= 0.06 (V3R); the 32-sample history holds predictive information only when the system is fitted in context (R2 up to 0.8-0.9 on 18/53 systems; pooled predictors and the net about 0, V3S); pooled MLPs at history 32-512 also fail on unseen systems but underfit even training systems (V3T); an in-context ridge base plus the pooled denoiser FAILED the pre-stated rule (0/10, V3U).
8. **Observed (V3V).** dc follows amplitude within a system (Spearman +0.89): ridge alone gets dc 3.82 at stdr 0.07, and after amplitude calibration its dc (5.91) is no better than IAAFT (5.67). The in-context linear base route is closed under the pre-stated rule. No dc gain should be quoted without stdr; V3O NVAR's dc gain must be re-checked (amplitude-matched dc).
6. **Not established.** Whether any learned component can add to a good in-context dynamics model; whether non-chaotic regimes need a different method (parrot / seasonal baselines beat all learned arms on deterministic periodic series).

## 1. V3P result (just in) and its reading

**Setup.** Real data, no model. Take the real last 1792 steps, apply an operation to the chunked (128) orthonormal DCT coefficients (k=0 never touched), compare one-step kNN-judge error (dc_abs) against the real first 1792 steps. dev53 (all systems), medians. Validity: identity dc median 0.15 (<=0.5 required: **passes**); identity >0.5 on 4/53 systems (Bouali2 0.66, CSTR 0.66, MarhlCalcium 0.62, SprottI 1.00).

| operation (dev53 medians) | dc | kl (joint) | meaning |
|---|---|---|---|
| identity | 0.15 | 0.075 | floor |
| hi_zero64 (zero coefs 64-127) | 0.64 | 0.19 | smoothing high band |
| hi_sign64 (random sign, coefs >=64) | 0.89 | 0.20 | incoherent high band |
| hi_shift64 (roll coefs >=64 by 5 chunks) | 0.97 | 0.20 | high band from wrong chunk |
| hi_sign32 | 3.84 | 0.79 | band 32-127 incoherent |
| hi_sign16 | 5.65 | 1.81 | band 16-127 incoherent |
| lo_sign16 (coefs 1-15) | 6.26 | 2.62 | |
| lo_sign64 (coefs 1-63) | 6.65 | 3.10 | |
| lo_shift64 | 3.61 | 0.61 | right amplitudes, wrong chunk |
| all_sign | 6.68 | 3.01 | all phases random |
| iaaft_real (contiguous surrogate) | 5.90 | 1.43 | |

Per-system counts (53): hi_sign64 <0.5 on 23, <1 on 27, >=3 on 14; lo_sign64 >=3 on 52, >=4 on 49; lo_sign64 >= iaaft_real on 53/53; Spearman(lo_sign64, iaaft_real)=0.95, Spearman(hi_sign64, iaaft_real)=0.66.

**Pre-stated reading (header): low band >= 3 nats while high band < 1, monotone in M.** Met: hi_sign64 median 0.89, lo_sign64 6.65, trend in M 0.89 / 3.84 / 5.65.

**Observed.** (a) Randomising the high band (k>=64) costs ~0.9 nats median; randomising k<64 costs ~6.7. (b) The cost grows quickly once the band starts at 32 or 16 (3.8, 5.7). (c) On 14/53 systems even hi_sign64 costs >=3 nats (Isothermal 8.85, Glycolytic 5.91, SprottG 5.84, ...), so the high band is not irrelevant for a quarter of the pool.
**Inferred.** dc measures coherence of coefficients below roughly 32-64 (time scales longer than ~4-8 samples); the corrector's dc (6.7 on dev10) is indistinguishable from all_sign (6.68).
**Alternatives.**
1. *Ceiling effect*: the judge's error saturates when the series is off the judge's manifold, so 6.7 = "decorrelated" and dc cannot rank random-phase generators (iaaft_real 5.9 is below the ceiling). Then the 1-nat corrector-vs-IAAFT gap sits at the ceiling and is weak evidence. Medium.
2. *Seams*: sign flips on per-chunk DCT create chunk-edge jumps; V3L showed seams do not drive dc for surrogates, but this was not re-checked for sign-flipped series. Low-medium.
3. *Systems with large dt*: if sampling is coarse, "low band" covers the whole dynamics and the high band is just noise. Part (c) cannot check (6/10 dev systems lack dt/lambda).
**Confidence.** High for the observation (manipulation on real data, 53 systems, identity validated). Medium for "dc = low-band phase coherence". Medium for the ceiling.
**What this retracts.** "Corrector fails on dc because of incoherent high-band noise" (the V3-lite hypothesis; already weakened by v2_lp64, now clearly not the main driver). **Not retracted:** the refilled high band may matter on the 14/53 systems where hi_sign64 >=3.
**Part (c)** printed ppl for 4 of 10 systems (Anishchenko 46, CaTwo 712, Carroll 47, Chua 38); no correlation test was possible (needs n>=5).

## 2. Master table of things tried

### 2A. Base-model diagnostics (no corrector)
| ID | What | Tag / set | Observed | Worked? | Why (evidence vs hypothesis; confidence) |
|---|---|---|---|---|---|
| A1 | Panda closed-loop long rollout | C / LH 6 | tail KL 4-17 vs floor 0.04-1.7; std ratio 0.06-0.63 (flat-line after ~1000 steps) | n/a (baseline) | Panda MSE-trained -> conditional mean (authors' own explanation, App. M); our MSE fine-tune did not fix it (consistent, not causal). HIGH on observation, MED on cause |
| A2 | Native single long call vs chunked | C / LH 6 | within ~3% | n/a | Collapse is not a chunking artefact. HIGH |
| A3 | Panda + Chronos on stochastic/noisy series | N / conf | std ratio 0.01-0.15 for both models | n/a | AR series: decaying conditional mean is MSE-optimal (not a "bug"). Noisy sine: chunk-0 ratio matches noise-free forecast (0.92) then 0.15 by chunk ~6: closed-loop feedback gain <1 (per-step gain sine_noisy 0.88, lorenz_obs 0.82, ar2 0.66). Mechanism of why gain<1 not found. Alternatives: own-output smoothness shift, mean reversion, instance-norm. LOW on mechanism |
| A4 | Deterministic periodic series | N / conf | amplitude kept; MSE 1.6-2.5 x variance; parrot MSE 0.06-0.12 | n/a | Phase/frequency drift. A distribution corrector is the wrong tool here. MED |
| A5 | Failure anatomy by DCT band | B / conf | stochastic: missing energy in all bands; smooth deterministic: excess roughness; Panda scale-equivariant at one step | n/a | Two failure modes; absolute size of roughness masked by tiny denominators. MED |
| A6 | Equal-data MSE fine-tune of Panda | C / LH 3 | short-horizon MAE and VPT improve; tail KL still 7.6-9.2; lorenz arm = null (best step 0) | partial | Fine-tuning fixes skill, not distribution; combination (FT + corrector) gets both. Only 3 systems, 1 seed, no distribution-aware arm. LOW-MED |
| A7 | Panda short-horizon skill | C / dev10 | NRMSE 0.51 / 0.72 / 0.86 at H=128/256/512 (1.0 = context mean) | n/a | Real skill for about 1.5-2 chunks. HIGH |

### 2B. Corrector core design
| ID | What | Tag / set | Observed | Worked? | Why / confidence |
|---|---|---|---|---|---|
| B1 | v1: probability-flow ODE from Panda's chunk, sigma0~1 | C, toy+LH | tail KL 17->1.0, 12.8->0.08, 10.9->1.9, 4.0->0.35, 14.8->2.1, 12.9->1.7 (6/6, CIs exclude 0, own-system, 150 trajectories) | yes (vs Panda) | Same-system prior restores tail statistics; MEDIUM that it is more than "a generator trained on the target system" (from-scratch baseline missing). Linear controls (low-pass, Wiener, rescale) do not reproduce it (high) |
| B2 | v1 on non-chaotic stochastic series | N / conf | ar2: cannot restore amplitude at any sigma0 3-20 | no | Flat start chunk cannot be repaired by a short ODE; not history (dropping history no help). MED-HIGH |
| B3 | v2: noise-initialised start (SDEdit-like) | N works / C regresses | stochastic: std .00->.93, PSD .56->.01; chaotic (5000-step, own-system): lorenz63 PSD .010 (v1) -> .122 | N yes, C no (own-system) | Noise start fixes collapsed start; throws away Panda's attractor information when Panda chunk is still on-manifold. MED. Start type should depend on regime (untested rule) |
| B4 | v2 pretrained on 51 systems, zero-shot (v3-lite), sigma0=12 (grid top) | C / test 24 | beats Panda kl 24/0/0, beats kNN; loses to IAAFT 0/20/4 kl, 0/24 psd/w1/dc; NO-GO | no (vs IAAFT) | Pooled prior lacks per-series information (MED-HIGH); psd/w1 cannot beat IAAFT by construction (high); copy ratio 11-12 (fine) |
| B5 | Panda's contribution inside v2 | C / test | flat_v2 ~ v2 (kl +0.03, 20/24 ties); cor_alone worse than from-start on 5/6 (own-system, sigma0=1-3) | contradictory across setups | At sigma0=12 Panda is erased (boundary solution); at sigma0~1 Panda start is useful (late8 worse than from-start on 5/6). Do not state "Panda adds nothing" without the regime. MED |
| B6 | Cross-system transfer, own-system -> other | C / LH | partial KL help, destroys accuracy | no | System info is the point. HIGH on observation |
| B7 | Amortised backbone + system embedding | C / toy | embedding-only adaptation fails (Wiener-level loss); full FT = scratch with 3 trajectories | no | 8-dim embedding too weak. Regime where transfer helps (very few samples) not reached; pool of 3 too small. MED |
| B8 | Data scaling | C / toy | 5 trajectories give most of fidelity gain on lorenz/rossler | yes | Low-D systems are easy to fit; vdp needs more. MED-LOW |
| B9 | SDE vs ODE; Tweedie one-step | C / toy | ODE better; Tweedie 1.9-77x worse at sigma0=2 | ODE wins | Consistent across 6 configs, one corrector, one schedule. MED |
| B10 | Active-early / late start | C / LH 6 | late8 worse 5/6; late1 ~ from-start | - | Panda early output = on-manifold init (hypothesis); alternatives: low-freq carry-over, history anchor. LOW-MED |
| B11 | Gate (distance of chunk from clean-chunk prior) | B | AUROC ~1 but fires on ~100% of Panda chunks | no | Detects "model-generated", not "collapsed". Needs a near-correct predictor benchmark. HIGH |
| B12 | Frequency-split (pin trusted bands) | B / conf | worse than unsplit | no | Trusted set estimated teacher-forced; under feedback the low band collapses too. MED |
| B13 | Failure-mode rule (v1 vs v2 by mode) | B / conf | mislabels lorenz_obs_noise and quasi-periodic | no | Not validated |
| B14 | lambda dial (blend corrected and flawed) | N / conf | clean frontier only on lorenz_obs_noise (lam 0.75 best PSD, lower MSE than 1); none on sine; ar2 amplitude not restored | partial | Dial helps only when both ends are partly right. MED |
| B15 | Annealed sigma0 (0.5 -> s_v2 over 6 chunks) | C / dev | first-chunk NRMSE 0.568 vs Panda 0.512 (1.11x); long-run kl equal to v2 | yes for short horizon | Restores short skill at no long-run cost; but acal NRMSE 1.21 at H=512 (>1.0) |
| B16 | A3 context-adaptive prior (16 band-energy features) | C / dev8 | v3 vs v2 kl 0/4/4; oracle g 3.22 vs 3.30; wrong g 4.55 | no | Spectral summary as input + rescaled Wiener skip does not help; Bouali2 failure not due to g. Other per-series info not ruled out. MED |
| B17 | Low-pass M=64 (drop high-band noise) | C / test 8 | no change (kl 3.73 vs 3.91) | no | High-band noise not the main loss (MED-HIGH); V3P agrees |
| B18 | sigma0 selection | B | top of grid on 4/6 (LH), v2 grid monotone to 12 | - | Grid edge unexplored; plateau 8->12 (2.65 vs 2.64). Not a goal in itself |

### 2C. Post-processing, projection, surrogate-based variants (V3E-V3N)
| ID | What | Tag / set | Observed | Worked? | Why / confidence |
|---|---|---|---|---|---|
| C1 | Quantile-map v2 to context amplitude (post hoc; in-loop V3G) | C / dev10 | kl 2.63 -> 1.72 (ctx), 1.64 (oracle), 1.74 (in-loop); 10/10 improve; dc, irrev, sig_mmd unchanged | partial | Amplitude distribution shape (tails, skew, offset), not scale (V3F: std ratio flat, slope 0/10 systems). ~40% of log gap to IAAFT closed. HIGH on observation; MED on the share |
| C2 | Project corrector blocks onto IAAFT constraints (V3H) | C / dev10 | kl 1.69 -> 1.74; sig_mmd 0.43 -> 0.30; dc 6.7 -> 6.6; no convergence to IAAFT with iterations | no | Corrector phases carry no usable structure (cross-channel absent). HIGH on observation |
| C3 | Phase-source ablation (V3J) | C / dev10 | kl: proj_real20 0.71 < iaaft 0.875 < proj_comm40 0.87 < shuffle 1.13 < panda 1.44 < corrector 1.74 | - | Real phases best; corrector phases worse than a shuffled context and even than Panda's. Machinery mismatch resolved by V3M. MED-HIGH |
| C4 | Hybrid: Panda first 128/256 steps + cross-fade + IAAFT (V3K) | C / dev10 | NRMSE equals Panda for 256 steps; tail = IAAFT by construction; acal beats best hybrid on kl 1/10 | hybrid yes | Corrector has no demonstrated role on chaotic dev systems (pre-stated rule). Hybrid is a strong simple baseline we should report. HIGH |
| C5 | dc resolution (V3L) | C / dev10 | floor 0.15; iaaft_real 5.61; ar_real 6.30; corrector 6.7; noseam = mean; top1 0.05-0.09 | metric ok | Seam/outlier explanation rejected. Panda raw 4.40 is collapse (two-sided metric). HIGH |
| C6 | Cross-channel phase (V3M) | C D>1 / dev10 | iaaft_indep kl 1.70 vs iaaft 0.875, xc_err 0.336 vs 0.077; corrector acal 1.69/0.341; per-channel kl unchanged | - | Cross-channel phase structure is what makes iaaft_ctx good on joint KL: HIGH (manipulation on the baseline). Corrector's joint deficit same cause: MED-HIGH |
| C7 | Surrogate-started corrector (V3N, sigma0 0.1-2) | C / dev10, views full + ch0 | kl 0.875 -> 0.88/0.97/1.16/1.42/1.80; dc 5.67 -> 5.66 .. 6.35; irrev 0.746 -> 0.699 at sigma0>=1 (2/10 systems >=10%); 0/10 improve dc by 0.5 | no | Learned part adds nothing here: it degrades what the skeleton has as soon as noise is large enough to act. Same on D=1 view, so a multichannel corrector alone would not fix it. Untested: low-noise-trained net (part a of V3P), full-band net |
| C8 | NVAR free-run in context (V3O) | C / dev10 | full view: dc 4.83 vs 5.67 (<IAAFT on 10/10, median ~0.7; >=1 nat on 2/10), kl 5.75 vs 0.875 (ratio 6.6), irrev 0.675 vs 0.746, restarts median 14, failed 18%, NRMSE 1.21/1.33/1.36; Chua: dc 0.67 vs 3.95, kl 0.14 vs 0.53, no restarts, ppl 38 | fails rule; existence proof | Pre-stated GO rule failed. Hypotheses: short-horizon (32-step) selection criterion; 512 samples vs parameter count; sampling density (paper: ~40 per Lyapunov time; only 4 of 10 dev systems known); dc and KL decouple (bounded runs on wrong measure: AA, Atm, CaTwo no restarts but kl 3-15x worse). MED-LOW |
| C9 | Real-data surgery (V3P b) | C+ambiguous / dev53 | section 1 | diagnostic | section 1 |

### 2D. Baselines
| ID | Baseline | Tag / set | Observed | Notes (confounders) |
|---|---|---|---|---|
| D1 | IAAFT of context (multichannel, common phase) | C / test, dev10 | kl 1.23 (test), 0.875 (dev); sig_mmd 0.11 / 0.07; dc 5.64 / 5.67; irrev 0.91 / 0.75 | Cheap, per-series, copy ratio ~6; time-reversible by construction yet irrev not beaten by anyone. Reviewer's first question |
| D2 | AR(24) of context | B | kl 7.27 (test); matches corrector on PSD/ACF/W1 on linear-stochastic series (N) | PSD/ACF cannot separate a nonlinear corrector from a linear surrogate; AR well-specified on ar1/ar2 |
| D3 | kNN analog, per-system trained | C / conf | better than v1/v2 on every usable cell (kl halvorsen14 .25 vs 1.09, rossler .64 vs 4.59; dc .58 vs 3.1) | Privilege: trained on same 150 trajectories; dc partly circular for kNN |
| D4 | kNN analog, cross-system (cw) | C / test | kl 4.13, dc 6.13 | no better than v2 |
| D5 | Parrot (copy) | B | kl 0.55, dc 0.41, irrev 0.08; copy ratio 0.00; wins on sine_clean, quasi-periodic, rossler | Rules did not exclude copying; any claim needs copy ratio >=0.5. Fails on stochastic and non-stationary series |
| D6 | DynaBase | C / LH | unstable alpha>1 (KL up to 1e6-1e7); auto tally 5/0/1 invalid; at alpha=1: lorenz 2.4, halvorsen .20, chen 1.36 | Oracle best-of-grid on test: corrector best on 5/6 own-system (1.2x-3x; Rossler 1.2x within noise; Chen loses to parrot E=24) |
| D7 | Thermalizer-lite | C / LH | near no-op | weak stand-in for the real Thermalizer |
| D8 | Rescale / white-noise | B | restores std, not shape | worse than corrector 6/6 |
| D9 | NOT run | - | DynaMix, real Thermalizer, from-scratch in-system forecaster, distribution-aware fine-tune (MMD), seasonal-naive / seasonal-mean / persistence / climatology (N), Chronos as base for the corrector pipeline (only own-system E2) | needed before any claim |

### 2E. Metrics
| ID | Metric | Verdict | Evidence |
|---|---|---|---|
| E1 | kl_rg | usable on some systems; D=1 uses delay embedding (m=3, tau=4) | confirm7: IAAFT/floor >=3 on only 3/8 synthetic series; sensitive to joint structure when D>1 |
| E2 | psd_hel2, w1, acf | no discrimination vs surrogates | IAAFT-of-real at floor; 0 valid systems in test table |
| E3 | sig_mmd | low power as implemented (IAAFT/floor <3); ~0 for D=1 | cause not isolated |
| E4 | irrev | all arms 0.70-0.75 on dev10 incl. IAAFT; saturated (V3Q: 0.055 floor near-real, about 0.7 for every non-copying generator) | only metric where a dynamics-aware method should win; first non-trivial gain is NVAR (0.675 / ch0 0.357 vs 0.560) |
| E5 | dc_abs | resolution yes (V3L); mostly low-band coherence (V3P); ceiling near 6.7 (hypothesis) | partly circular with kNN baselines |
| E6 | MSE | correct sampler costs ~2x variance; "better rollout" objective must be stated | confirm3, confirm4 |
| E7 | VPT / NRMSE | test v2 0.018 vs Panda 0.398 Lyapunov times; v2_anneal 0.088 | only short-horizon metric; Panda wins |
| E8 | "accumulated error" (Toan) | definition unconfirmed | blocks the predictable-regime metric |

### 2F. Why the corrector ignores its history (V3Q-V3V; dev10 for Q/U/V, dev53 for R/S/T; one seed)
| ID | What | Tag / set | Observed | Worked? | Why / confidence |
|---|---|---|---|---|---|
| F1 | Teacher forcing (V3Q): real history, one chunk, sigma0 12/4, n 20/80 | C / dev10 | dc 7.04 vs closed-loop 6.90 vs iaaft 5.67; 0/10 systems >=1 nat below iaaft; real chunk + noise + denoise: dc 2.42 / 4.05 / 5.59 / 6.51 at sigma 0.1 / 0.3 / 1 / 3 | no | Exposure bias / closed-loop accumulation does not explain the dc gap (HIGH). Control missing: noise-only / Wiener-only (V3V). irrev saturated at about 0.7 for all non-copying generators |
| F2 | Denoising skill by sigma and band (V3R) | C+amb / dev53 | skill vs pooled Wiener: mid-band 32-63 at sigma 0.3: 0.52 train / 0.66 dev; 16-31 at sigma 1: 0.32 / 0.45; bands 1-15 <= 0.06; at sigma 12 only coef 0 has skill (0.56 / 0.62) | partly | Audit step 8 retracted (mid-band IS learned and generalises). Alternatives for the mid-band skill: adaptive spectral filter, manifold structure, few smooth systems (not separated) |
| F3 | Predictive information in the 32-sample history (V3S) | C+amb / dev53 | R2 bands 1-3 / 4-15: pooled ridge/quad 0.01 / -0.01; in-context ridge 0.30 / 0.19; system ridge 0.41 / 0.31; net at sigma 12 0.09 / 0.04; bimodal: 18/53 systems sys_quad >0.5 (ctx 0.91, net 0.02) | diagnostic | History is informative only when the system is known/fitted (medium-high); pooled prediction fails. The 18 systems are mostly oscillatory, so partly ordinary extrapolation, not chaos-specific (medium) |
| F4 | Pooled MLPs vs history length (V3T) | C+amb / dev53 | mlp32/128/512 R2 about 0 or negative on unseen systems (predictable group band 4-15: -0.07 / 0.10 / 0.12); bank-heldout only 0.13-0.21 (underfit) | no | T1 fails: the 32-sample window is not the limit in this recipe. Does NOT show pooling is intrinsically impossible (diversity vs 20k Panda systems, capacity, recipe). LOW-MED |
| F5 | In-context ridge base + pooled denoiser (V3U) | C / dev10 | dc iaaft 5.67 / ridge 3.82 / r0.3 5.90 / r1 6.37 / r3 6.86; kl ridge 55, r0.3 20.4, r3 3.37 (iaaft 0.875); stdr ridge 0.07; dc rises with sigma0 on 10/10 systems; r3 ~ v2_cl; ridge >=1 below iaaft on 4/10 only at stdr 0.07 | no (FAIL, pre-stated) | Denoiser at sigma0 >=0.3 raises dc on every system (medium, no noise-only control); ridge-alone dc may be amplitude collapse (alt. A); linear base too weak (nrmse128 0.73 vs Panda 0.58) (alt. C); ceiling near 6.7 (alt. D). HIGH that GO/PARTIAL fail |
| F6 | Controls for F5 (V3V): noise-only / Wiener-only, amplitude-calibrated ridge, sigma0 0.03-0.1 | C / dev10 | ridgeC dc 5.91 vs ridge 3.82 vs iaaft 5.67 (calibration removes ridge's advantage: VA CONFIRMED); rc0.1 5.42 ~ nz 5.64 ~ wi 5.70, at 0.3 rc 5.90 < nz 6.98 (8/10) but only 0.22 below Wiener; rcC0.3 dc 6.14, kl 3.84 (iaaft 0.875); both-ok (dc and stdr) 0/10 for every arm (VC CLOSED); Spearman(dc, stdr) within system +0.89 | no | dc tracks amplitude within a system (HIGH on this data). Linear in-context base + pooled denoiser closed under the pre-stated rule (HIGH); calibration crude, nonlinear base untested; earlier dc wins with stdr != 1 (V3O NVAR) need an amplitude check |
| F7 | System diversity vs budget (V3W B): correctors on 12 / 25 / 52 systems, 4000 steps, scored by R2 on dev | C+amb / dev53 | sigma 12 band 4-15 R2 0.022 / 0.036 / 0.037 (12000-step model 0.036); sigma 0.3 band 32-63 0.649 / 0.645 / 0.660 (12000 steps: 0.769); D1 gain +0.012, D2 +0.015 -> D3 fires | no (diversity) | Diversity 12-52 is not the lever (medium); training budget helps mid-band denoising (+0.11, not pre-stated); history use flat at about 0.04 for any budget; negative R2 on several oscillatory systems. Range only x4 vs Panda's reported 20k; one subset draw, one seed |
| F8 | Recipe screen at 4000 steps (V3X S1) + test-time fine-tune (TT) | C+amb / dev53, TT dev10 | no single-factor WIN (thr 0.03; noise 0.004): wide +0.023 den, sig_hi +0.025, h128 +0.016, pdrop0 +0.015; M128 / M32 / sig_lo LOSS; 3x steps +0.081 den, hist +0.001; every knob within +/-0.016 on history use (about 0.049); TT: band 4-15 R2 0.026 -> 0.104 (ridge 0.254), 8/10 systems better, verdict PARTIAL | partly | Denoising is budget-limited, history use is not recipe-limited (medium); in-context adaptation is the only lever that moved it (medium-low); ctxbase R2 not comparable; closed loop untested |
| F9 | Closed loop on dev10 (V3Y): pooled vs fine-tuned on own context (ftA 300 / ftB 1000 steps) vs fine-tuned on another trajectory (ftA_other) vs ctxbase on ridge base (b2r) | C / dev10, 3 series per system | kl: iaaft 0.90, pooled 2.57, ftA 2.81, ftB 2.90, ftA_other 2.78, b2r3 4.33 (b2r0.3 18.6); nrmse128: pooled 1.41, ftA 1.25, ftA_other 1.24, ftB 1.15, b2r0.3 0.77; Y1 no, Y2 none, Y3 generic | no | Fine-tune does not improve kl; its small skill gain is reproduced by another trajectory of the same system (system-level, not series-specific); different-system control missing; ctxbase gives ridge-level skill and amplitude but poor kl. Nothing improves on the acal_cl Pareto point (nrmse128 0.58, kl 1.69; earlier run) (medium) |


## 3. Corrector components: keep / modify / add

| Component (as is) | Evidence about it | Proposed change | Tag | Test that would decide it (falsifier) |
|---|---|---|---|---|
| Context normalisation | works; Panda scale-equivariant | keep | B | none |
| Chunked (128) closed loop | boundary jump 1.24 < IAAFT 1.58; stitching not the problem | keep; try overlapping chunks only if seams show | B | boundary jump / dc_noseam |
| Orthonormal DCT, pooled prior std, Wiener skip | A3 shows spectral side information adds nothing; V3N shows skeleton survives only at sigma0 <=0.25 | replace the pooled prior by an *in-context* prior only if it carries phase/flow information, not band energy | C | oracle-g style control with flow info |
| Network sees M=64 coefficients; >=64 refilled with independent noise | v2_lp64 no change; V3P: hi_sign64 costs 0.9 nats median but >=3 on 14/53 | M ablation {32, 64, 128}; keep for most systems, check the 14 | B | dc on the 14 systems vs rest |
| History (32 samples + last value, 25% dropout) | no history-off ablation on pretrained v2 | H ablation {0, 2, 8, 32, 128}; add long-range memory (context windows retrieved or compressed) | B | does dc drop with longer context conditioning |
| EDM training on single chunk denoising | low-noise regime under-trained (sigma<0.05 ~7.6% of samples) | low-noise-heavy schedule; rollout-level (multi-chunk unrolled) loss | C | V3P part (a) first (cheap) |
| v2 noise init at sigma0=12 | erases Panda; wins on collapsed starts; loses on chaos own-system | anneal / per-regime start rule; Panda prefix hybrid | B | NRMSE + kl on same systems |
| Channel independence (D=1) | cost = joint KL (xc 0.34 vs 0.08) | multichannel network, or common-phase surrogate skeleton | C D>1 | xc_err, kl_joint vs iaaft |
| Amplitude calibration in loop | closes ~40% of log gap to IAAFT | keep as the cheap recipe component | C | already measured |
| Heun ODE sampler, 20 steps | ODE > SDE (toy) | keep | B | none |
| (new) in-context dynamics module (NVAR / local linear / kNN-analog features) as conditioning or as the base | only NVAR shows dc below IAAFT on 10/10 systems; Chua both dc and kl | selection by long-run validity on the context (boundedness, KL to context) instead of 32-step error; stability guard; ensemble of configs | C | beats iaaft by >=1 nat on >=7/10 AND kl <=1.15x |
| (new) Panda skill prefix + surrogate/dynamics tail | hybrid matches Panda NRMSE for first chunk(s) | report as baseline; learn the hand-off | C | middle-of-rollout skill (steps 512-1536) is not scored by any tail metric |
| (new) drift-triggered selectivity (Thermalizer-style) | gate fires on 100% | trigger on measured drift from context statistics | B | do-no-harm on sine_clean / parrot-dominated series |
| (new) regime gate (predictable vs unpredictable) | parrot/seasonal win deterministic periodic; learned arms win collapsed stochastic | choose arm by in-context backtest (leakage check) or predictability estimate | B | held-out per-regime wins |
| (new) irreversibility objective | irrev unchanged by every variant | add time-asymmetry term / evaluate with resolution check | C | irrev floor and IAAFT gap |

| (new, V3Q-V3U) history conditioning | net uses ~no history in bands 1-15 (V3R/S); pooled predictors cannot (V3S/T) | do not widen the history window (T1 failed); feed an IN-CONTEXT quantity (per-series fit, test-time fine-tune) or retrain with it as input; start with V3V controls | C | in-context base + denoiser beats iaaft by >=1 nat on >=5/10 with stdr ok |
| (new) in-context linear base | ridge forecast carries R2 0.7-0.85 on the predictable group; shrinks amplitude (stdr 0.07) | needs amplitude calibration before any dc claim; linear base probably limited to oscillator-like systems | C (predictable group) | ridgeC (V3V VA) |

## 4. Chaotic vs non-chaotic status

**Chaotic.** Tried: B1-B18, C1-C9. Established (observed): Panda collapse; same-system corrector repairs it; pooled zero-shot corrector loses to IAAFT; cross-channel phase explains most of IAAFT's joint-KL edge; dc is about low-band coherence; NVAR gives the first dc below IAAFT. Open: dynamics-aware generator that is both stable and on the right measure; seeds/CIs; D=1 systems (none in dev); the 14/53 high-band-sensitive systems.
**Non-chaotic.** Tried: A2-A5, B2, B3, B12-B14 (synthetic, 8 series per type, own-type corrector). Established (observed): collapse on stochastic series, phase drift on periodic series, noise-start repairs amplitude, linear surrogates match the corrector on PSD/ACF/W1, parrot wins deterministic periodic. Open: any real-data result (6 real test series only, no dev/test real split), valid metrics (none passes validity on linear-stochastic series), seasonal baselines, predictability gate, the "accumulated error" definition. This side has no learned-method evidence at all beyond the synthetic stochastic repair.

## 5. Ranked next steps (question -> competing hypotheses -> distinguishing experiment -> gate)

1. **Is dc ceilinged?** H1 saturation; H2 resolution everywhere. Experiment: dc vs fraction of randomised coefficients on real data (interpolate hi/lo), plus the judge's error on i.i.d. shuffles. Cheap, no model.
0. **V3Y done (F9): fine-tune / ctxbase give no kl gain; skill gain is system-level. Remaining checks: different-system fine-tune control, seeds, non-chaos harness, Toan's metric, framing with Prof. Salim.** V3X S1+TT done (F8): no recipe WIN; fine-tune on context PARTIAL.** Next: closed-loop test of the fine-tuned corrector and ctxbase on dev10 (S2 or a new cell), fine-tune step/lr sweep, base36k. V3W done (A: dc is a saturating on-manifold score, matched dc leaves corrector-vs-iaaft gap robust; B: diversity 12-52 not the lever, budget is for mid-band).** Next: budget scaling (steps x3 / x9) with the same R2 proxies, then closed-loop kl / NRMSE on dev10 for the longer-trained model; re-report NVAR stdr; scale-invariant judge.
2. **Can in-context dynamics be made stable?** H1 selection criterion; H2 samples per parameter; H3 sampling density. Experiment: NVAR with long-run (boundedness + KL to context) selection, plus get dt and lambda for the 6 dev systems lacking them and test ppl vs dc (needs n>=5). Gate: dc >=1 nat below IAAFT on >=7/10 and kl <=1.15x.
3. **V3P part (a)** (`V3P_RUN=("a",)`): does a skeleton-started corrector at sigma0 0.01-0.05 move anything? Expected nothing (the pooled prior std exceeds sigma0 for most coefficients). If nothing: the learned part needs retraining, not tuning.
4. **Panda independence** (Chronos, flat base) and seeds for v2 (never replicated; v2-vs-v3 differences contain unquantified seed noise).
5. **Non-chaos harness**: real dev/test split, persistence / seasonal-naive / seasonal-mean / climatology / parrot, synthetic sweep (noise, trend, amplitude modulation, phase jitter), predictability gate.
6. **Ask Toan** the accumulated-error definition (MSE/MAE/sMAPE, normalisation, horizon, replace or add); ask Prof. Salim which framing she prefers.

## 6. Framing options (decision by about week 2)

| Framing | Evidence for | Evidence against | Confidence |
|---|---|---|---|
| Method paper (learned corrector beats strong surrogate) | calibrated corrector repairs Panda | loses to IAAFT on every passing metric; no role in V3K | LOW |
| Two-regime method (dynamics-aware generator + gate + Panda prefix) | NVAR existence proof; hybrid skill; parrot dominance on periodic | NVAR unstable; no non-chaos real-data results | LOW-MED |
| Diagnostic / benchmark paper (metric validity, surrogate ceilings, cross-channel phase, dc open problem, Panda collapse anatomy) | validity framework; V3H-V3P; many hard negatives | reviewers may want a method | MED |

## 7. Caveats and corrections

- Table 2C rows use dev10; C9 and part (c) use dev53 / dev subsets; do not compare numbers across sets.
- dev53 includes 42 "ambiguous" dysts systems whose chaotic label is uncertain; V3P conclusions should be re-stated on the 11 validation systems alone before quoting.
- Single seed, no CIs, anywhere. Pre-stated rules were fixed before results for V3J-V3P; confirm9's copy-gate rule was fixed after seeing results (disclosed).
- DynaMix training systems may overlap dev systems; 10 of 29 test systems are known to be in its test list.
- Retractions in force: "no cheap in-context fit reaches local flow" (too strong); "high-band blindness low support" (untested, not rejected; V3P now weakens it for dc); "corrector phases worse than random" (qualified: they carry no cross-channel structure); "as proj increased we got closer" (not supported for kl_rg).
