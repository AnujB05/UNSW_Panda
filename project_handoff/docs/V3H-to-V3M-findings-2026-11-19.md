# V3H to V3M findings (projection, phase-source ablation, hybrid, dc resolution, cross-channel), 2026-11-19

Setup: 10 dev chaotic systems (9 with D=3, CellCycle D=6; no D=1 system in dev), one seed, no CIs, Panda frozen. Corrector = v2 with annealed sigma0 + in-loop amplitude calibration ("acal"). Tail metrics use the last 2048 of 3584 rollout steps. All numbers are medians over systems.

## Observed
**V3H (project corrector blocks onto context amplitudes + sorted values, 512-step blocks).** kl_rg: acal 1.69, proj1/5/20 1.68/1.74/1.74, iaaft_ctx 0.875. sig_mmd 0.43 -> 0.30 (one-off, saturates at 1 iteration), iaaft 0.072. dc_abs 6.7 -> 6.6, iaaft 5.67. irrev about 0.70-0.75 for all arms. No convergence toward IAAFT with more iterations.

**V3K (hybrid = Panda first 128/256 steps, 64-step cross-fade, then iaaft_ctx).** Tail metrics identical to iaaft_ctx BY CONSTRUCTION (tail starts at step 1536), so they carry no new information. NRMSE over first H steps: Panda 0.512/0.720/0.855 (H=128/256/512); acal 0.568/0.933/1.211; hyb_p256 0.512/0.720/1.121; iaaft 1.42/1.38/1.41 (about sqrt(2), as theory predicts for any decorrelated faithful generator). acal is 11% worse than Panda at 128 and above 1.0 (worse than predicting the mean) by 512. Pre-stated rule: acal beats best hybrid on kl_rg on 1/10 systems (needs 7) -> corrector has no demonstrated role on chaotic dev systems.

**V3L (does dc_abs have resolution?).** dc_mean / dc_med / dc_noseam medians: floor 0.15/0.09/0.15; iaaft_real (contiguous surrogate of real) 5.61/6.47/5.61; ar_real 6.30/8.20/6.28; iaaft_ctx 5.67/6.54/5.63; acal 6.71/8.59/6.69; proj20 6.61/8.26/6.59; v2 6.90/8.77/6.89; Panda raw 4.40/6.14/4.40; parrot 0.45/0.18/0.47. dc_noseam equals dc_mean, top1 share is low (0.05-0.09) for surrogates. Contiguous surrogates are above floor on all 10 systems under every variant.

**V3M (cross-channel).** kl_joint / kl_chan / xc_err (cross-correlation error, lags 0/4/16): iaaft 0.875/0.907/0.077; iaaft_indep (independent phases per channel) 1.70/0.895/0.336; proj_comm40 (common-phase init) 0.870/0.904/0.079; acal 1.69/1.47/0.341; proj_corr 1.74/0.939/0.358; proj_panda 1.44/0.954/0.243; proj_shuf20 1.13/0.901/0.239; proj_real20 0.714/0.606/0.040. Panda raw row (kl 58) is collapse, ignore.

## Pre-stated readings
- V3L: contiguous surrogates clearly above floor -> dc_abs separates surrogates from real. Seam/outlier explanation of the 5.7-6.9 band rejected (noseam = mean). 
- V3M: iaaft_indep/iaaft kl_joint = 1.94 (>=1.3) and xc_err 0.336 vs 0.077 -> cross-channel phase structure is what makes iaaft_ctx good on joint kl_rg. proj_comm40/iaaft = 0.99 -> the V3J machinery mismatch (1.29) was the initialisation, now resolved.

## Inferred (confidence)
- iaaft_ctx's kl_rg advantage on D>1 is cross-channel phase structure: HIGH (a causal manipulation on the baseline: per-channel KL unchanged 0.907 vs 0.895, joint KL doubles, xc_err quadruples).
- The corrector's joint-KL deficit is mostly cross-channel: MEDIUM-HIGH. acal joint KL 1.69 equals iaaft_indep 1.70 and acal xc_err 0.341 equals 0.336. Not isolated for the corrector itself (needs a multichannel corrector or surrogate-started corrector). The corrector also has a per-channel deficit before projection (kl_chan 1.47 vs 0.91); projection removes it by construction (0.94).
- Nobody non-copying has the local flow (dc 4-7 nats above floor), and the corrector is worse than IAAFT and AR-of-real on dc: MEDIUM-HIGH, caveat ar_real is fitted on 1792 real steps, not the 512 context.
- Panda raw dc 4.4 cannot be read: dc_abs is two-sided (|log ratio|), a collapsed series can be too smooth. Signed log-ratio not yet computed.

## Retractions / corrections
- "Remaining gap is spectrum/marginal": rejected (V3H/J). 
- "Global vs block-wise projection mismatch": wrong, project_rollout is block-wise.
- "Corrector phases are worse than random" (V3J, 9/10): QUALIFIED. The shuffle start kept partial cross-channel structure (xc 0.239) and corrector phases carry none (xc 0.358 = independent). Do not state the original wording.
- "dc_abs band 5.7-6.9 is narrow": wrong framing. dc is a log ratio; 1 nat = about 2.7x in one-step squared error.

## Open
Multichannel or surrogate-started corrector; signed dc; D=1 systems (cross-channel absent, channel-independent corrector may compete there; none in dev); irrev resolution check; Panda-independence (Chronos and flat bases); seeds; hybrid evaluated on the middle of the rollout (steps 512-1536) which no tail metric scores.
