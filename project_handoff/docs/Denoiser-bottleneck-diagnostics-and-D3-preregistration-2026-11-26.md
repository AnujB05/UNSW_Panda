# Denoiser bottleneck: diagnostics P1-P3 and a mask-trained inpainting denoiser D3 (pre-registration, written 2026-11-26 BEFORE any of these numbers)

Context: Denoiser-chaotic-findings and Denoiser-diagnostics-findings (2026-11-26). D1/D2 (EDM-style, DCT-domain MLP, 6000 Panda-chain training triples) do not pass DN2-DN4; the noise-start sampler is off-attractor even with the true past (teacher-forced marg 2.7x the IAAFT baseline, MAE like a random chunk); context statistics (D2) did not help. ProCTI (imputation) suggests: hard re-imposition of the known part and random-mask training.
Working hypotheses about the bottleneck (all unverified; the order is my belief): H1 D learned little beyond a diagonal-Gaussian prior (held-out loss 0.75 -> 0.63 from step 0); H2 low-sigma roles (RF, A0) cannot add variance by construction; H3 noise-schedule mismatch (sigma ~ exp(-1+1.4N) vs sampler start sigma 6); H4 samples are not anchored to the current state; H5 the chunk formulation itself.

## Part 1: cheap diagnostics (no training; script dn_diag.py; D1 seeds 0,1, teacher-forced contexts as in dn2)
(Results: Denoiser-bottleneck-diagnostics-findings-2026-11-26. P1 borderline-empty (marg 9%, MAE 10.5% better than Wiener-only), P2: D1 10-12% worse than Wiener-only on held-out at sigma >= 1 while 55-60% better on train, P3-UNANCHORED for D1_A.)
P1 Wiener-only sampler: D1's network output zeroed (only the Gaussian skip path), roles A and A0, teacher-forced chunk metrics (marginal distance, MAE, spread) vs D1_A / D1_A0 (rows in dn2/tf_rows.csv).
 Reading P1-EMPTY: D1_A within 10% of the Wiener-only sampler on both marg and MAE -> D learned essentially nothing at high noise (H1 supported). P1-LEARNED: D1_A marg <= 0.8 x Wiener-only -> D learned structure, bottleneck is elsewhere.
P2 loss by noise level: normalised EDM loss (all sigma, mask=1) of D1 (EMA) vs Wiener-only, on training triples and held-out (stop) triples, in sigma bins [0.02,0.1],[0.1,0.3],[0.3,1],[1,3],[3,10] (fixed noise seed).
 Reading P2: bins where held-out improvement over Wiener-only is < 5% = nothing learned there; if the [3,10] bin improvement < 5% while [0.1,1] is larger, noise schedule/high-noise training is the limit (H3); train/held-out gap > 15% in a bin = overfitting there.
P3 continuity: teacher-forced chunks k=1 and k=3: |first chunk step - last context value| and mean |step-to-step difference|, for truth, B, D1_A, D1_A0, D1_RF, Wiener-only A.
 Reading P3-UNANCHORED: D1_A first-step offset >= 3 x truth's (H4 supported); P3-ANCHORED: <= 1.5 x truth's.

## Part 2: D3 = mask-trained, inpainting-sampled denoiser (script dn_chaos3.py)
Changes vs D1 (everything else same: EDM preconditioning, DCT-domain MLP, hidden 384, 3 blocks, EMA, seeds 0,1):
 (a) Data: all 12000 RO training windows x 3 chunks = 36000 real chunks with TRUE contexts (no Panda calls; D1 used 6000 Panda-drift triples).
 (b) Conditioning: instead of B's forecast, a KNOWN PREFIX of the chunk (first k steps, k sampled from {1,16,32,64}, zeros elsewhere) + a binary mask of the known positions. Training prefix = truth + Gaussian noise std ~U(0,0.3) (imitates B's small early error). At test the prefix is B's first k steps. The network input also keeps the last 64 context steps (relative to the last value).
 (c) Sampling: inpainting - after every sampler step the first k time-domain positions are reset to the known prefix (noised to the next sigma level), as in RePaint-style conditioning; at the last step exactly the known prefix.
 (d) EARLY STOPPING (added 2026-11-26 before any D3 number, at the user's request "mindful"): held-out loss is computed every 250 steps on the 2000 held-out RO "stop" windows x 3 chunks = 6000 held-out chunks (series separate from the training windows' series is NOT verified here; they are the same stop windows used for earlier nets; the evaluation windows (504, 42 systems) are never used for stopping or selection). Score = MEAN over the five sigma bins [0.02,0.1],[0.1,0.3],[0.3,1],[1,3],[3,10] of the held-out normalised EDM loss (equal weight per bin, so the stop is not dominated by the low-noise bins where D1 already generalised; fixed noise seed; for the prefix net the monitoring prefix is true k=32 steps + noise std 0.15; for D3b no prefix). Stop when the score has not improved by >= 0.5% relative for 8 consecutive evaluations (2000 steps), minimum 1000 steps, maximum 12000 steps; the EMA weights at the best score are used. Rules fixed now; best step and per-bin held-out/Wiener-only ratios are logged for each net. Early stopping is applied identically to D3b and D3, so D3-DATA/ANCHOR are comparisons of equally-regularised nets; it is NOT applied to D1 (trained a fixed 6000 steps), so D3-DATA also includes "early stopping" as a difference; stated as a limitation of that comparison.
Arms: D3b = same 36000 chunks, no prefix, no inpainting (roles A and A0 with B start); D3 with k=1, 32, 64 roles A and A0. Evaluated teacher-forced (as dn2, all arms) and in the 768-step rollout (4 rollouts; D3b A; D3 A with k=1, 32, 64; D3 A0 with k=32).
 Reading D3-DATA (teacher-forced): D3b role A marg <= 0.7 x D1_A's marg on both seeds -> data scale/size (with early stopping) was a bottleneck.
 Reading D3-ANCHOR: D3 (k=1) role A marg <= 0.7 x D3b role A marg -> inpainting/anchoring matters. Also reported: first-step offset (P3) for every arm.
 Reading D3-PASS (rollout): any D3 arm meets DN2 (psd and marg <= 0.8 x B, spread in [0.6,1.6]) and DN3 (MAE <= 1.03 x B h96/h192, <= 1.10 x B h720) AND DN4 (beats residual bootstrap and hand-off_B on psd or marg at equal-or-better h96/h192 MAE).
Priors stated now (guesses): P1-EMPTY 55%; P3-UNANCHORED 35%; D3-DATA 40%; D3-ANCHOR 35%; D3-PASS 10%.

## Alternatives for any outcome
- If P1-EMPTY and D3-DATA hold: data size was the limit (not formulation). If P1-EMPTY and D3-DATA fails: capacity/architecture or the chunk formulation. If D3-ANCHOR holds but rollout fails: compounding remains. If D3 teacher-forced improves but rollout does not: the attractor-level statistics need block-level generation.
- B-prefix at test differs from the noisy-truth prefix at training (distribution shift).
- Marginal chunk metrics have a noise floor (same-system other-window row 0.297 marg).
- Early stopping may stop training before high-noise bins improve (score averaged over bins): reported per bin.

## Caveats
Dev data; 42 systems, 504 windows; one B; hyperparameters (k set, noise std, sigma schedule, sampler steps, stopping rule) fixed now; chunk-level psd is unreliable (IAAFT/noise-floor oddity) and is reported but not used for the D3-DATA/ANCHOR readings; the loss includes the known-prefix coefficients (loss is over the full chunk in DCT space, not masked to unknown steps).
