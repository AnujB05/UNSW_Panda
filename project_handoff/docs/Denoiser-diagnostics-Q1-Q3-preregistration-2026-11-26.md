# Denoiser diagnostics: is the failure a design fault? (pre-registration, written 2026-11-26 BEFORE any number)

Context: Denoiser-chaotic-findings-2026-11-26 (D variants A, A0, RF, A_unc, all one network "D1" conditioned on the last 64 context steps + B's forecast; none beat the hand-off). Hypothesis from the user: negative results are a denoiser-design fault, not a property of denoising. Candidate faults named (all untested): (a) D only sees 64 of 512 context steps, so it cannot see the long-run spectrum/marginal that the IAAFT hand-off copies; (b) chaining samples over 6 chunks compounds errors; (c) the 128-step chunk is the wrong unit; (d) no system identity; (e) overfitting on 6000 triples.

## Tests (dev data, chaotic T1, same 504 eval windows, script dn_chaos2.py)
Q1 - teacher-forced sample quality (no compounding). For each window and each chunk k=1..6, the context is the TRUE past (context + true continuation up to chunk k-1); D1 (seeds 0,1) draws one chunk with roles A, A0, RF, A_unc; compared with the true chunk k. Per-chunk metrics: marginal Wasserstein, log-spectral distance (Welch nperseg 64), spread ratio, MAE. References on the same contexts: B's forecast, IAAFT-of-context chunk (matches context spectrum+marginal by construction), and a noise-floor row (true chunk k of another window of the same system).
Q2 - context statistics. D2 = D1 + extra conditioning = 33 value quantiles and the log-Welch spectrum (65 bins) of the full 512-step context (standardised). Everything else identical (same 6000 triples, steps, seeds 0,1) so only the conditioning changes. Evaluated (i) teacher-forced as in Q1 and (ii) in the 768-step rollout (4 rollouts per arm; roles A, A0, RF) with the same metrics as the D1 rollouts.
Q3 - (no new run) read from Q1: how close the IAAFT-of-context chunk is to the truth at chunk-level marginal/spectrum, i.e. how much of the hand-off's gain is "copy the context statistics".

## Pre-stated readings (series-level means over chunks 3-6 for Q1; ratios)
- Q1-ON (D1 chunks are on the attractor when not chained): D1 role A has marg <= 1.5 x IAAFT-of-context AND psd <= 1.5 x IAAFT-of-context. Then chaining/exposure is the main problem for D1.
- Q1-OFF: D1 role A has marg >= 2 x IAAFT-of-context OR psd >= 2 x IAAFT-of-context. Then D1 cannot produce on-attractor chunks even with true context; the model/conditioning is at fault (does not say which). Between 1.5 and 2: inconclusive.
- Q2-HELPS (teacher-forced): D2 role A marg <= 0.8 x D1 role A's AND psd <= 0.8 x D1's (both seeds). Q2-HELPS (rollout): D2 passes the DN2 reading of the earlier pre-registration (psd and marg <= 0.8 x B, spread in [0.6,1.6]) with DN3 (MAE <= 1.03 x B h96/h192, <= 1.10 x B h720) for any role. If Q2-HELPS holds teacher-forced but not in rollout, chaining/exposure remains.
- If neither Q1-ON nor Q2-HELPS: the evidence favours the chunk-level denoiser formulation (or B-conditioning) itself being the limit; nothing above is a proof that denoising in general cannot work.
Priors stated now (guesses): Q1-ON 30%, Q1-OFF 45%; Q2-HELPS teacher-forced 45%, in rollout 20%.

## Alternatives for any outcome
H-a D2's gain (if any) comes from the quantile/spectrum features acting as a direct copy of context statistics (like IAAFT), not from learning dynamics; H-b overfitting is unchanged (same 6000 triples) so D2 may also overfit; H-c in-sample B forecasts in conditioning; H-d the metric (chunk-level marginal vs one true chunk) has a noise floor, hence the noise-floor reference row.

## Caveats
One B; D trained on the same 2000-window Panda-chain triples (no extra data in this round, deliberately: only the conditioning changes); sampler settings unchanged and untuned; one sample per window in Q1; 42 systems.
