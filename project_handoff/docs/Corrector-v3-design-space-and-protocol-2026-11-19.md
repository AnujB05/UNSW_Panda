# Corrector v3: design space, evidence per axis, and iteration protocol (2026-11-19)
Written BEFORE any v3 code. Companions: Confirm9-results-findings-2026-11-19.md (what we observed), Corrector-theory-and-redesign-direction-2026-11-18.md (theory, candidates), Rollout-mechanism-map-v2 (papers), Plan-after-confirm9-2026-11-19.md (schedule).
Labels: [OBS] measured by us; [PAPER] stated/shown in a paper (see mechanism map for coverage); [OURS] our inference; [UNVERIFIED] recalled, not checked. Cost classes: S under 30 min, M about 2 h, L half a day or more (hardware dependent).

## 0. Protocol (what keeps the search honest)
1. Dev vs test. We have already seen test-system results for v3-lite. All design choices from now use DEV systems only; the 28 test systems, the regular test set and the real series are touched ONCE per frozen candidate. Test results are reported with the number of variants evaluated on dev.
2. Dev pool. Validation has only 11 chaotic systems plus FHN: too few. Proposal: add the 42 "ambiguous" dysts systems (never in pretrain or test; label disagreement does not matter for a generator metric) and the 25 near-duplicates are NOT used (too close to pretrain). Needs packing (they exist locally, not in the data zip). [OURS]
3. One axis at a time against v3-lite, paired per system, bootstrap over systems. Passing rule for an axis: median log-ratio CI excludes 0 on at least 2 primary metrics, no primary metric significantly worse, copy ratio >= 0.5, boundary jump <= 1.2. Then combine the top 2-3 passers and test the combination.
4. Budget: at most about 25 dev configurations in total; count them. Failed axes are logged, not hidden.
5. Metric set fixed now (one per failure mode, all reported, no post-hoc selection): occupancy kl_rg (only where validity-gated); dynamics consistency dc_abs and irrev (only where gated); scale preservation (per-chunk std ratio); SHORT-HORIZON skill (valid prediction time in Lyapunov times, first-chunk NRMSE); spectrum psd_hel2/w1 (regression check only: IAAFT matches them by construction, so they cannot show an advantage over IAAFT); gates: copy ratio >= 0.5, boundary jump <= 1.2. Winning means non-dominated against every non-copying baseline plus clear wins on at least 2 of {kl_rg, dc_abs, irrev, VPT}. Parrot is reported as a separate "copy" row.
6. Baselines in every table: Panda, flat_v2, AR, IAAFT-ctx, kNN on pretrain library (cw and md), kNN on OWN context (analog forecaster, not parrot copy: missing so far), parrot (copy row), per-system fitted corrector (upper bound), DynaMix [UNVERIFIED weights], Panda fine-tune, Thermalizer-lite.
7. Seeds: 3 pretraining seeds before any claim; one seed is fine for dev screening.

## 1. Questions the pending cells (F1, F2) answer, and how they re-rank axes
- F1 sigma0 line: picked top of grid (12) -> Panda erased, extend grid, promote B1/B2; picked low -> v2 is close to Panda, re-read confirm9 (surprising).
- F1 validity list: fixes which of kl_rg / irrev / sig_mmd / dc are primary (only gated ones count).
- F2 boundary_jump >> 1 -> C3 (overlap/inpainting) to Tier 1; about 1 -> demote C3.
- F2 VPT / first-chunk error: Panda high, v2 near 0 -> B1 promoted; v2_anneal recovering VPT without losing statistics -> B1 is a real lead.
- F2 band0..3: persistent misallocation in low bands -> C2 (capacity/data) and A3 (prior) up; near 1 -> down.

## 2. Axes (each: evidence, hypothesis + alternatives, change, test, stop, prior)
### A. Per-series information (system identification)  [main lead from confirm9]
A1 Own-context retrieval conditioning. Evidence: only parrot (copy) and per-system kNN reach dc_abs ~0.4-0.6, pooled corrector and cross-system kNN do not [OBS confirm7, confirm9]; parroting beats FMs on attractor metrics [PAPER]. Hypothesis H1: consistency with a held-out system needs its own context. Alternatives: (a) chunk stitching causes the dc loss; (b) sigma0 too large so v2 samples the generic prior; (c) dc_abs is circular with kNN. Change: condition the denoiser on the k nearest context windows and their continuations (delay-space match), trained by retrieving from the same training series with a temporal exclusion zone so copying the exact future is impossible. Risk: becomes a smoothed copy; guard with copy-ratio gate. Cost L. Prior: medium (the only axis with direct evidence, but our evidence is from the baselines, not from conditioning). Novelty vs retrieval-augmented time-series diffusion [UNVERIFIED, must check].
A2 Test-time adaptation: few gradient steps (or low-rank adapter) of the denoiser on windows of the context (about 350 overlapping windows from 512 steps), self-supervised. Evidence: none direct; motivated by H1. Alternatives to H1 credit: gains from extra optimisation, not system ID (control: adapt on a random other series). Cost M-L. Prior: low-medium.
A3 Context-adaptive prior std (per DCT coefficient, estimated from context chunks) replacing the pooled prior std and the Wiener skip prior. Evidence: pooled prior mismatch suggested by band misallocation in 3 of 6 systems [OBS D2]; IAAFT's win on spectrum metrics shows how much the context spectrum is worth [OURS]. Cost S. Prior: medium; cheapest to try.
A4 Condition on Panda's embedding (system ID from Panda's attention) or longer own-history H (32 -> 64/128). Evidence: flat_v2 ~ v2 means Panda's information is unused [OBS]; PDE-Refiner warns more history can hurt rollout [PAPER, KS only]. Cost M. Prior: low-medium.
A5 Cross-channel coupling (channel-independent -> multichannel, D-agnostic attention across channels). Evidence: gain vs Panda falls with D (rho -0.40) [OBS, correlation, confounded with novelty]. Alternatives: D=4/6 systems are simply harder. Cost L. Prior: low-medium.

### B. Faithfulness vs realism (use Panda where it is good)
B1 Horizon-dependent sigma0: small early (keep Panda's skill), rising to the learned value. Evidence: no VPT in v2 by construction; faithfulness-realism trade-off [theory C3]. Exploratory arm v2_anneal is in cell F2. Cost S. Prior: medium for short-horizon metrics; unknown for long-run.
B2 Likelihood-guided posterior sampling p(x|h)p(x_P|x,h) with per-band gain and noise estimated from teacher-forced Panda residuals. Evidence: error-model misspecification [theory C1, high confidence on the mismatch]. Risk: teacher-forced statistics may not transfer to closed-loop contexts. Cost M-L. Prior: medium-low.
B3 Thermalizer-style drift gate (apply correction only when drift is detected). Evidence: Thermalizer corrects about 140 of 10,000 steps [PAPER]; coupled_osc is a case where Panda alone is good and V is slightly worse [OBS]; do-no-harm unmet. Cost M. Prior: medium for do-no-harm, low for raw gains.
B4 Backtest selection on the context: choose among {Panda, v1, v2, ...} per series by pseudo-forecasting the last block of the context (zero-shot recipe). Evidence: confirm7 recipe chosen on a linear-friendly score was not validated [OBS]. Cost S. Prior: low-medium.

### C. Generator quality
C1 Full-band network and spectrum-aware exponential noise schedule (PDE-Refiner). Evidence: low-pass 64 changed nothing [OBS]; so high bands are not the main loss; PDE-Refiner's gain is on a PDE [PAPER]. Prior: low. Keep only as a control.
C2 Capacity, steps, data amount, EMA; augmentations (time-resampling to cover the difficulty range, amplitude/sign flips, channel permutation). Evidence: 1.1M params, 12000 steps, 3900 channel series [OBS]; novelty correlation [OBS]; memorisation hypothesis [theory C6, low-medium]. Alternatives: gap is not capacity but information (H1). Test: 2x/4x params, 3x steps; if no change, drop. Cost M-L. Prior: low-medium.
C3 Chunk-boundary consistency: overlapping chunks with the previous chunk inpainted (RePaint-style) or generation of 160 steps keeping 128. Evidence: dc_abs poor [OBS]; independence between chunks [theory C7]; boundary_jump measured in F2. Cost M. Prior: depends on F2.
C4 Chunk length L (64/128/256) and bundling. Evidence: TimesFM/MPNN/Sundial about fewer AR steps [PAPER, other settings]. Prior: low.
C5 History H in {0, 2, 8, 32}. Evidence: PDE-Refiner second-order-difference trap [PAPER, KS only]. Cheap ablation, prior low.
C6 Sampler: ODE vs SDE/churn, steps, sigma_max. Evidence: deterministic v1 could cycle [theory C2]. Cost S. Prior: low-medium (sampler tuning is a known quick win in diffusion generally; not evidenced here).
C7 Parameterisation (x0 vs v-pred vs flow matching; Sundial's TimeFlow). Prior: low.

### D. Training data and objective
D1 Pool composition: chaos-only vs mixed with regular and synthetic strata vs all 222 including stress systems; difficulty augmentation via dt resampling. Evidence: novelty correlation [OBS]; regular systems differ strongly (Torus novelty 6.4) [OBS]. Cost M. Prior: medium (diversity helps zero-shot in most amortised settings [OURS, general]).
D2 Degradation-matched training (cold-diffusion style): corrupt real chunks with Panda-like gain and coloured noise. Evidence: v1 fails to repair shrinkage [OBS]; PDE-Refiner paired error model overfits [PAPER]; low-capacity degradation might avoid that [hypothesis]. Prior: low-medium.
D3 Training on Panda's own rollouts (paired): EXCLUDED, PDE-Refiner shows overfit; keep only as a negative control if cheap.
D4 Stop-gradient multi-chunk / distribution term (DySLIM, Jiang). Evidence for: distribution-level losses in literature; against: Mikhaeil gradient explosion, KAFFEE core collapse, DySLIM unstable in higher dimension [PAPER]. Cost L. Prior: low; last resort.

### E. Hybrids with analogs
E1 Analog base: replace Panda by a context-kNN analog forecaster as the base, then the corrector (confirm8 B for the earlier per-system version). Evidence: flat_v2 ~ v2 so the base is interchangeable on kl [OBS]; kNN has good dc [OBS confirm7]. Cost M. Prior: medium.
E2 Candidate reranking: sample N chunk candidates, choose the one most consistent under an analog one-step model fitted on the context (a guidance form of A1). Cost M. Prior: medium for dc, risk of circularity with the dc judge: evaluate with irrev and a separate held-out consistency judge.

## 3. Order (by evidence per unit cost; adjust after F1/F2)
Tier 1: B1 (annealed sigma0), A3 (context prior std), C3 if F2 shows stitching, E1, dev-pool packing.
Tier 2: A1, A2, B3, B4, C6, D1.
Tier 3: A4, A5, B2, C2, D2, C5.
Tier 4 / controls: C1, C4, C7, D4, D3.
After single axes: combine top 2-3, then one frozen run on test. 3 seeds for the final candidate only.

## 4. What would convince a reviewer / what would kill the direction
Reviewer: non-dominated against IAAFT, AR, own-context kNN, DynaMix [UNVERIFIED], per-system fitted corrector, on validity-gated metrics, with short-horizon skill, copy gate, 3 seeds, held-out systems by cluster, breadth beyond chaos. Kill: no axis or combination beats IAAFT-ctx and AR on at least 2 of 3 primary validity-gated metrics under the gates -> fallback is the analysis paper.
Open items: ask Toan/Flora which metric defines a better rollout; verify ICML 2027 deadline; check retrieval-augmented TS diffusion and test-time adaptation literature; check DynaMix weights.
