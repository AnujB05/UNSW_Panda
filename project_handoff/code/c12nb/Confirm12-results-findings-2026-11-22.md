# Confirm12 results: does specialising the corrector help, or is conditioning the bottleneck? (2026-11-22)

Status: main run complete (cells 1-10) and audit (cell 11) complete; cell 12 (IAAFT projection) complete. One seed, 12 dev systems, 5 in-family; test split untouched. Protocol and pre-stated readings: `claude/Confirm12-design-and-readout-rules-2026-11-22.md`. All numbers below are from `results_confirm12/run.log` on the laptop. Everything is medium confidence at best (one seed, small n).

## Observations (what was measured)
- A2 sampling floor: another real trajectory of the same system (a perfect generator) scores median D_stsp 1.83 nat; h4_iaaft 7.13; Panda 11.69; IAAFT of the true tail 7.26. 69% of Panda's series are above the 10.5 ceiling. Bouali2's floor is 9.07 (D_stsp unreliable there).
- C1: independent-channel IAAFT is worse than multichannel IAAFT on D_stsp on 12/12 systems, median +0.81 nat (h4 hybrid), +0.82 (plain). >= 1 nat on only 5/12 -> pre-stated rule not met.
- Families (frozen before any model existed): fam1 = fingerprint cluster 2 (10 pretraining systems: DequanLi, GaspardNicolis, HaimNickel, JerkCircuit, LuChen, ParallelAutocatalator, SprottH/L/M/R); 5 in-family dev systems (BateHilker, CarrollRossler, CellCycle D=6, CoevolvingPredatorPrey, Lorenz96 D=4); 7 out-of-family. It is a fingerprint cluster, not an equation family.
- Denoising diagnostic (cell 7): masking the history changes held-out loss by < 1% for h32 models; h512 models show 0 or negative history gain (fam1-h512: -13%). Dev loss pooled-h32 0.870 vs pooled-h512 0.930.
- R1 (h512 vs h32, pooled, ci): NOT MET. D_stsp +0.005 (CI -0.07..+0.06); D_H -0.011 (9/12 lower); SWD lower on 12/12 by 0.015 (about 6%); cd_err slightly worse.
- R2 (fam1 vs pooled, in-family): D_stsp -0.06/-0.08 nat (not met), D_H worse (+0.05, 1/5 lower), kl_rg rule met at h32 (-0.60, 5/5 lower, CI -2.0..-0.15), SWD lower 5/5 (-0.03..-0.05, below threshold).
- R3 (fam1 vs random group of equal size): D_stsp not met (-0.05/-0.14), D_H worse, kl_rg rule met at both h (-0.86/-0.71, 5/5).
- R4: no failure outside the family (fam1 minus pooled -0.15 / -0.05 nat, worse on 2/7 and 3/7).
- R5 (one D=3 model vs per-channel): NOT MET. kl_rg worse (+0.40, 0/10 lower, CI +0.24..+0.72), SWD worse (+0.033), D_stsp +0.085, cd_err better on 8/10 (-0.035). Confound: the multichannel bank has 3x fewer training windows.
- R6: no arm beats h4_iaaft on all four metrics on any system (0/12, 0/5, 0/10, 0/3).
- R7 (pointwise, chunk 1): tweedie@sigma0=0.1 MSE ratio vs Panda 1.000-1.012 (PASS do-no-harm, but see inference 3); ODE@0.1 fails (1.19-1.25 at h32, 1.03-1.05 at h128); 16-sample mean read-out 18-35x Panda MSE at h32, 3.4-8.9x at h128, 0.57-0.77x of persistence.
- R8: NVAR fitted on the same data is worse than the best model arm on D_stsp (+2.32 pooled, +0.85 family, +0.35 own-system, n=3/3/1); NVAR own-system fit failed ("no admissible configuration") on 6/12 systems.
- Medians, in-family 5 systems: bar (h4_iaaft) D_stsp 7.22, D_H 0.063, kl 1.07, cd 0.39; model h4cor arms D_stsp 7.30-7.83, D_H 0.31-0.39, kl 1.1-3.9, cd 0.21-0.51. All 12 systems, pooled h4cor: D_stsp 8.43-8.48 vs bar 7.13; D_H 0.48 vs 0.065.

## Inferences (not directly established)
1. Neither longer history (R1) nor specialisation (R2) moves D_stsp by the 0.5 nat threshold. Low-medium confidence that conditioning/training distribution are not the main lever for this architecture.
2. Small, consistent signal for family training on kl_rg and SWD (5/5 systems, also vs a random group) but not on D_stsp / D_H / cd_err, and D_H is worse. One family, 5 systems, one seed, kl_rg seed spread 0.42: low confidence, worth a replicate.
3. The R7 "PASS" of tweedie@0.1 is vacuous: at sigma 0.1 the Wiener skip is about 1 for the low coefficients, so the step is a near no-op. It does not show the corrector can refine Panda.
4. In-family dev systems are the ones where pooled arms are already near the bar on D_stsp (7.3-7.6 vs 7.22), so R2 has little D_stsp headroom there; the test is weak for D_stsp. D_H has large headroom and family models are not better on it.
5. D_H is the consistent failure: every arm 0.31-0.62 vs 0.063 (5-9x), independent of history, training set and channel model. Hypothesis (untested): spectral mismatch from the DCT handling (coefficients >= 64 replaced by noise at pooled std; isotropic noise vs steep spectrum). Audit H7 tests whether a linear spectral post-filter closes it.

## Alternatives for the null results (each could explain R1/R2)
(a) the MLP cannot use raw history (architecture/training limit); (b) the in-loop quantile calibration washes out model differences; (c) a wiring bug in the history path; (d) denoising loss dominated by high sigma, so the proxy misleads; (e) families not dynamically meaningful; (f) low D_stsp headroom in-family. Audit cell 11 addresses (b), (c) and partly (a)/(d).

## Pre-stated expectations vs outcome
Wrong: R1 expected supported (medium-low), R5 expected supported (medium-low). As expected: R4, R6, R7 (mean read-out worse than Panda), A2 floor small. Partly: C1 (direction yes, size 0.8 not >= 1), R2/R3 (kl_rg unexpected), R8 (NVAR weaker than expected).

## Audit results (cell 11, all 12 dev systems, laptop; log results_confirm12/audit.log)
- H1 history path: wired (output sensitivity to shuffled history 0.10-0.79 of the error scale). On TRAINING windows history is used (shuffled-history loss +3-15% for h32, up to +30% for h512). On held-out DEV windows the effect is about 0 (ratio 0.96-1.04; fam1-h512 slightly better with shuffled history). Hypothesis (medium-low): history is used to recognise trained systems (memorisation), not transferable. Alternatives: dev systems out of distribution; loss proxy hides a rollout effect.
- H2 null network (F = 0, Wiener skip + sampler noise + calibration only): D_stsp within 0.5 nat of the trained pooled-h32 on 12/12 systems (median +0.07). D_H slightly worse for the null (+0.07, about 3x seed spread) -> the network contributes a little on D_H and nothing measurable on D_stsp. Pre-stated reading: the wrapper dominates D_stsp, so R1/R2 on D_stsp cannot be read as evidence about conditioning or specialisation.
- H3 no in-loop calibration: D_stsp worse by median +1.43 nat (11/12 systems). The calibration step does most of the work.
- H4 history masked at every chunk: median -0.02 nat, within 0.5 on 12/12. History is irrelevant at rollout level.
- H5: the four ci arms give clearly different rollouts (mean |diff|/std 0.19-0.52), not identical or shared caches. Different samples, same metric values.
- H6: pooled-h32 reproduces the earlier acal reference (median -0.01 nat; per system within +-0.34; seed spread 0.21). No sign of a pipeline bug relative to earlier runs. (Consistency, not proof of correctness.)
- H7 spectral post-filter (diagnostic): D_H 0.516 -> 0.169 (bar 0.065), about 78% of the gap closes with a linear spectral filter; D_stsp 9.20 -> 10.47, kl_rg and cd_err worse. Confound: the filter was applied after calibration and breaks the calibrated amplitude distribution (H3: costs about 1.4 nat). Joint pre-stated rule not met. Supports (medium) that the D_H gap is mostly spectral shape; does not show fixing spectrum alone helps state-space metrics.
- Conclusion on "is it a bug?": no wiring/pipeline bug found. The negative R1/R2 D_stsp results are uninformative about conditioning, because D_stsp through this wrapper is insensitive to the network (H2). The calibrated, spectrally-roughly-right noise generator already reaches the same D_stsp.
- Cell 12 IAAFT projection (done, 12/12 systems, cached rollouts, no training). Medians D_stsp / D_H / kl_rg / cd_err: generator raw 9.20/0.516/2.05/0.646; generator+projection 9.41/0.122/1.64/0.632; null network+projection 9.38/0.122/1.68/0.631; independent-channel IAAFT (random phases) 9.34/0.068/1.71/0.626; bar h4_iaaft 7.13/0.065/1.13/0.487 (SWD NaN in the table, not computed here).
  - I1 (trained-proj vs iaaftI): median diff -0.02 nat, within 0.5 on 92% -> pre-stated reading met: the generator's phases carry no information beyond IAAFT with random phases, on D_stsp.
  - I2 (trained-proj vs null-proj): median +0.02, within 0.5 on 100% -> the trained network adds nothing over the wrapper after projection (consistent with H2).
  - Projection onto the context spectrum closes D_H (0.516 -> 0.122) and costs about 0.2 nat of D_stsp. Supports (medium-high for these systems) that D_H was a spectral-shape defect, not a dynamics defect.
  - The multichannel bar is worse for every channel-independent arm: trained-proj is higher than h4_iaaft by >=0.5 nat on 75% of systems (median +1.20). C1 showed the same gap between multichannel and independent-channel IAAFT, so cross-channel structure, not the generator, is the visible difference. Caveat: the generator here is channel-independent, so the gap is confounded with channel handling.
  - Alternatives: the metric D_stsp rewards the surrogate structure so strongly that any dynamical signal is below its resolution; the network learns dynamics only visible at shorter horizons than the rollout metrics probe; the pooled training is too diverse to specialise.
  - Net: on this evaluation the learned generator is indistinguishable from a spectrum+marginal surrogate. Not shown: that no dynamical information exists at short horizons (R7 pointwise: generator mean worse than Panda but 0.57-0.77x persistence).

## Next (decision table, written before the audit result)
- If audit shows wrapper dominance (H2 within 0.5 nat on >= 70%): R1/R2 unreadable; drop the calibration wrapper from the comparison and redo with a model that does not rely on it.
- If the network matters and history path is alive: specialisation/conditioning not the lever -> redesign line (confirm13 ladder: full-context time-domain conditional model, forecast as learned conditioning with a forecaster zoo and Panda held out, whitened Wiener preconditioning).
- If H7 closes D_H: the spectral mechanism (DCT cutoff/noise) is the first thing to replace.
