# Cached checks C1-C3 (confirm11 caches, 12 dev chaotic systems, one run) - 2026-11-21

Rules were pre-stated in claude/Corrector-v4-redesign-plan-2026-11-21.md and in the cell header of c12_cached_checks_cell.py.

## C1 - D_stsp ceiling (fraction of series with D_stsp > 10.5; 144 series, 120 for acal/v2)
panda 0.69 | iaaft 0.08 | parrot 0.12 | h1_iaaft 0.04 | h4_iaaft 0.007 | acal_ref 0.225 | v2_ref 0.60 | nvar 0.50 | nvar_noisy 0.29 | h4_nvar 0.10 (96 series).
Reading (rule: >30% = ceiling may hide differences):
- acal_ref 22%: not binding. Earlier acal-vs-h4_iaaft D_stsp conclusions stand; if anything compression understates acal's gap. High confidence in this narrow statement.
- v2_ref 60%, nvar 50%, panda 69%: D_stsp comparisons among these are compressed near the ceiling and should not be over-read (D_H and kl_rg remain usable).
- Ceiling value 11.7 is still inferred, not numerically verified.

## C2 - oracle router incl. NVAR arms
Headroom = 0.26 nat (same as before NVAR arms). Rule (<1 nat) -> do not build a router/gate.
Caveats: median hides that 4/12 systems have large gaps (Chua 4.67, Lorenz96 4.65, BeerRNN 1.57, Anishchenko 1.46); oracle best-of has winner's curse; D_H best-of 0.064 vs h4_iaaft 0.065 (no headroom on D_H). Pattern (NVAR/DynaMix help only on systems learnable from 512 samples) unchanged.

## C3 - pointwise do-no-harm vs raw Panda (normalised MSE, median ratio arm/panda)
h: 96 / 192 / 336 / 720
acal_ref 1.63 / 1.67 / 1.89 / 1.96 | v2_ref 14.0 / 4.95 / 3.78 / 2.79 | parrot 1.56 / 1.82 / 1.79 / 1.81 | hold 13.05 / 3.76 / 2.86 / 1.87 | iaaft 9.6 / 4.5 / 3.4 / 2.4 | nvar 6.9 / 4.0 / 2.9 / 1.94 | nvar_noisy 8.8 / 4.7 / 3.1 / 2.2 | h4_nvar 1.00 / 1.00 / 1.00 / 1.41.
Fraction of systems <= 1.05x Panda: acal_ref 0.00 at every h, v2_ref 0.00, others <= 0.33 (parrot) except h4_nvar 1.00 at h<=336 (trivial: Panda's first 512 steps are the prefix) and 0.00 at 720.
Observations:
- The deployed corrector (acal_ref) fails do-no-harm at every horizon, including h=96, which lies inside chunk 1 where acal uses sigma0=0.5 (refinement regime). So even the small-sigma0 path degrades Panda's pointwise accuracy by ~1.6x.
- v2_ref (sigma0=12) is 14x worse than Panda at h=96, i.e. generator behaviour, as expected.
- h4_iaaft, h1/h2_iaaft and dynamix have no stored rollouts, so they were NOT tested. h4_iaaft equals Panda for h<=512 by construction; its h=720 behaviour is unmeasured.
- At h=720 every non-Panda arm has ratio ~1.8-2.4. Hypothesis (medium confidence): a variance-faithful sample that is uncorrelated with the truth has MSE ~ 2*var versus ~1*var for a conditional-mean forecast, so ~2x is the signature of sampling vs mean. Alternatives: Panda's long-horizon output is simply closer to the truth mean for reasons unrelated to variance collapse; the arms are also wrong in level/phase. Not isolated.
Implication: for pointwise metrics at long horizons a sample read-out cannot do no-harm on chaotic systems; the plan's MAP/posterior-mean read-out is needed for MSE/MAE, samples for distribution metrics.

## Decisions
- Corrector as deployed: not a corrector by property P2 (do-no-harm). Confidence: high on this data, one run, 12 systems.
- Router/gate: not built (C2).
- Next cheap test (not yet run): identity-limit sweep. For sigma0 in {0.05, 0.1, 0.2, 0.5}, first chunk only, measure MSE ratio vs Panda at h=96,128. Pre-stated: if ratio <= 1.05 only at sigma0 where output ~= input (changes nothing), refinement mode gives no gain; if ratio stays >1.05 at small sigma0, the learned denoiser itself biases Panda's chunk.
- Then: ETTh/Weather baseline-only harness (plan section 3 E-C).
