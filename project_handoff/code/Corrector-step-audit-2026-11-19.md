# Corrector step-by-step audit (2026-11-19): why each step exists, what is likely wrong, cheapest test

Basis: code read (exp/corrlib.py: Windows, EDMNet, EDMCorrector.fit/correct; diag/confirm9.py pretrain + cw_correct) plus all project results. Numbers marked PROXY were computed this session on the 213 systems in pool/ (one channel per window, 300 windows per system, normalised exactly as in training, DCT of chunk minus last history value). The real pooled prior comes from the 51 pretrain systems, so PROXY numbers show the scale of the effect, not its exact value. Nothing here is a new corrector result. "Suspected" = plausible from code and numbers, not tested.

## The corrector as configured (v2, pretrained, zero-shot)
Per channel (D=1), per 128-step chunk: normalise by the real 512-sample context -> subtract last history value (anchor) -> orthonormal DCT -> start = Panda chunk + N(0, 12^2) -> 20 Heun steps of the probability-flow ODE from sigma 12 to 0.005 (Karras rho 7) with D(x;sigma) = c_skip(s_j) x + c_out(s_j) F(...) -> F is a 3-block FiLM MLP (width 384, 1.1M params) that sees the first 64 coefficients, the last 32 history samples (relative to last) and the last value; coefficients 64-127 have F = 0 -> inverse DCT -> next chunk becomes history. Trained 12000 steps, batch 256, lr 1e-3 OneCycle, EMA 0.999, sigma ~ lognormal(-1, 1.4), 25% history dropout, on windows from 3900 channel series of 51 chaotic systems (chunk index k in 1..6 after a 512 context). No validation loss, no held-out-system loss, no hyperparameter tuning (stated in confirm9 header).

Consequence of sigma0 = 12 (arithmetic from the ODE, not an experiment): for coefficients with F = 0 the ODE gives x_final = s_j * eps. So coefficients 64-127 are independent Gaussian noise at the pooled std s_j whatever Panda or the history says. And sigma0 = 12 is a near-pure-noise start: v2 is a chunk GENERATOR conditioned on 32 samples, with Panda erased (flat_v2 ~ v2 supports this).

## Step audit

| # | Step | Why it is there | What we know | Suspected fault (hypothesis) | Confidence | Cheapest test |
|---|---|---|---|---|---|---|
| 1 | Bank: 51 chaotic systems, channel-independent D=1, 12 (level 3) or 6 trajectories each | zero-shot across systems | cross-system transfer was negative when tried on 3 systems; novelty correlates with loss (rho -0.47, n=24, uncorrected) | 51 systems and a 32-sample window do not identify the system; model learns a mixture over systems | Medium | E1/E4 below |
| 2 | Per-window normalisation by the 512 context | removes scale | works; Panda is scale-equivariant | none | High | - |
| 3 | Training windows k in 1..6; history always real | cheap | inference runs k up to 28 on own outputs | exposure bias: never trained on its own (drifted) histories; stats of own output drift | Medium | E7 (own-rollout/scheduled-sampling) |
| 4 | Anchor: chunk minus last history value | continuity | boundary jump 1.24 (IAAFT 1.58, AR 1.03) | first-sample continuity is learned, not enforced; minor | Low | jump metric |
| 5 | Chunk DCT (orthonormal) | isotropic noise stays isotropic; low/high split | V3P: dc driven by coefficients below ~32-64 | fixed 128-chunk grid; seams not the driver (V3L) | Medium | - |
| 6 | Pooled prior std s_j + Wiener skip | network only learns the nonlinear part | PROXY: pooled/median-system std = 1.2x (k=0), 1.7x (k=16), 2.2x (k=32), 4.8x (k=64), 26x (k=100), 50x (k=127); 63% of (system, coef>=64) pairs have system std < 0.2x pooled | one prior scale for 51 very different spectra; the skip is wrong per system, most at high k | Medium for mismatch size (PROXY), LOW that it drives the metrics: A3 with oracle band energies gave no gain | A3 already; see 7 |
| 7 | F = 0 for k >= 64; v2 refills with independent noise at pooled s_j | cheap | PROXY: injected high-band std 0.133 per sample vs real median 0.015 (9x); injected > 0.5x real one-step increment std on 54% of systems (median increment std 0.25); v2_lp64 (drop k>=64) changed nothing on kl/dc/w1 (8 systems); V3P: hi_sign64 costs 0.9 nats median, >=3 on 14/53 systems; dc_signed + (rougher) | adds roughly +50% one-step increment variance on a typical system (about 0.4 nats of dc by my arithmetic, unmeasured on the corrector itself); too small to explain a 6-nat gap | Medium (size), High that it is not the main dc driver | corrector with k>=64 scaled by per-series estimate; or sample k>=64 from the context spectrum |
| 8 | Noise schedule lognormal(-1, 1.4) with ISOTROPIC sigma | EDM default-like | P(sigma>12) = 0.6%, P(>5) = 3.1%, P(<0.05) = 7.6%, P(<0.01) = 0.5%. PROXY: median system coefficient std is 0.055 at k=63, 0.0096 at k=100 -> those coefficients rise above the noise only for the lowest ~9% / ~1% of training sigma | steep spectrum + isotropic noise means mid-band coefficients (k 16-63, where V3P says dc lives) get little denoising signal; the data scale per coefficient spans 4 orders of magnitude but sigma does not | Medium (arithmetic is exact; effect on metrics untested) | E2 (held-out loss per sigma bin and band); retrain with spectrum-shaped noise sigma_j = sigma * s_j, or log-uniform sigma |
| 9 | sigma0 = 12 (grid top, monotone, flat 8->12) | erase collapsed Panda chunk | only 0.6% of training samples have sigma>12 | start is in the data-poor tail; F at sigma>5 trained on ~3% of samples; and grid edge never explored | Low-medium | E3: sigma0 {8,12,20} with a retrain on wider schedule |
| 10 | F sees 32 history samples only | cheap, local flow | 32 samples = 0.75 Lyapunov time at ~43 samples/Lyapunov time; chunk = 3 Lyapunov times | cannot place itself on the attractor or identify the system; the chunk's slow coefficients depend on information outside the window; own-system corrector (full information about the system in weights) is far better than pooled | Medium | E4 (test-time fine-tune on the context) |
| 11 | M = 64 | speed | v2_lp64 no change | untested sizes 32/128 | Low | M ablation |
| 12 | EDM loss 1/c_out^2, EMA 0.999, AdamW lr 1e-3, 12000 steps | standard | untuned; no held-out-system loss; each series seen ~800 times | possible under/over-training; 1.1M params untested vs 5M | Unknown | E2 gives the held-out curve |
| 13 | Sampler: Heun, 20 steps, rho 7, sigma_min 0.005, ODE | ODE > SDE (toy) | steps/rho/sigma_min never swept; rho 7 puts ~20% of steps below sigma 0.055 (about 4 steps) where mid-band structure is placed | too coarse exactly where the structure forms | Low-medium | E3: 20/40/80 steps |
| 14 | Closed-loop chunking, own outputs as history | long rollouts | boundary jump ok; gain per feedback step on Panda <1; corrector KL drifts with horizon on 3/4 systems (O9) | no memory beyond 32 samples; errors accumulate | Medium | E1 (teacher-forced vs closed loop) |
| 15 | Channel independence | one model for any D | xc_err 0.34 vs 0.08 for IAAFT; joint KL equals independent-phase IAAFT | joint structure absent | Medium-high | multichannel |
| 16 | Add-ons: calibration, anneal | amplitude, short skill | calibration closes ~40% of log gap; anneal restores first-chunk NRMSE to 0.568 vs 0.512 | both are patches for the generator, not for dynamics | High (as patches) | - |

## Direct answers
- **Parameters wrong?** Untuned, and two confirmed mismatches by arithmetic (steps 6-8 and 9), but A3 (oracle band energies) and v2_lp64 argue the mismatches in 6-7 are not what limits dc/kl. The sigma-range and per-coefficient-SNR issue (step 8) has no direct test yet.
- **Training faulty?** Not shown to be buggy (EDM implemented consistently, c_out weighting standard). Faulty in design for our use: single-chunk denoising loss, real histories only, no held-out-system monitoring, no rollout-level signal, 51 systems.
- **Other step faulty?** The strongest suspect is step 10: the corrector never sees more than 32 samples of the series, so it cannot learn a series' own dynamics. This matches: own-system training works, pooled does not; embedding-only adaptation failed; NVAR (in-context fit) is the only generator that got dc below IAAFT on all dev systems; IAAFT uses the whole 512 context.

## Alternatives for the main diagnosis (step 10)
1. Missing in-context system identification (above).
2. Single-chunk training objective gives locally plausible chunks that are not dynamically consistent across chunks (exposure bias, step 3/14); would show as a good teacher-forced one-chunk dc but a bad closed-loop dc.
3. The dc ceiling (about 6.7 nats, V3P) hides improvement: the corrector may be better than random phases in ways dc cannot see.

## Experiments, ordered by information per cost
| ID | Test | Training? | Question | Reading |
|---|---|---|---|---|
| E1 | Teacher-forced one-chunk sampling: give REAL 32-sample history, sample the next chunk, compare dc/NRMSE/kl of single chunks vs real next chunk | no | one-chunk generator quality vs closed-loop accumulation | one-chunk dc near floor -> exposure bias; far from floor -> the generator/conditioning is the problem |
| E2 | Held-out-system denoising loss split by sigma bin and by DCT band, vs training-system loss | no | where the network is weak; train/test gap by system | weak mid-band at mid sigma supports step 8 |
| E3 | Sampler sensitivity: steps 20/40/80, rho 3/7, sigma_min, sigma0 | no | sampler coarseness | no change -> sampler is not the issue |
| E4 | Test-time fine-tune on the 512-sample context windows (a few hundred steps), then roll out | short | is missing in-context information the bottleneck | dc/kl move toward floor -> yes; amortization test (3 trajectories ~ scratch) says expect it to work on low-D systems |
| E5 | Context encoder: whole 512 context as conditioning (patch or retrieved windows) | yes | learned version of E4 | beats E4-free baseline on held-out systems |
| E6 | Spectrum-shaped or log-uniform noise schedule retrain | yes | step 8 | held-out loss at k 16-63 and dc |
| E7 | Own-rollout training (scheduled sampling, multi-chunk loss) | yes | exposure bias | closed-loop kl/dc, horizon drift |
| E8 | Multichannel network | yes | joint structure | xc_err, kl_joint vs IAAFT |

## Caveats
PROXY numbers use 213 pool systems (includes validation/test systems and non-pretrain ones), 300 windows each, one channel sampled; one realisation of the random windows. The sigma-coverage probabilities are exact for lognormal(-1, 1.4). The "+50% increment variance, ~0.4 nats" figure is arithmetic, not a measurement on the corrector. Chaotic-only evidence throughout; none of E1-E8 has been run.
