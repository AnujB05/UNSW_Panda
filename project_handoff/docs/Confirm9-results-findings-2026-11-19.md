# confirm9 results (zero-shot pretrained corrector, v3-lite), 2026-11-19

Setup: Panda frozen; one channel-independent corrector (D=1, pooled prior std, 12000 steps, untuned) pretrained on 51 chaotic pretrain systems (3900 channel series), applied to held-out systems (24 valid chaotic, 10 valid regular, 6 real). Variant picked on validation: v2 (noise_init). One pretraining seed, level 3 only (no difficulty sweep), 12 series per system (6 for nc, 2-8 for real). Sigma0 selection line not yet seen.

## Observed
- Pre-stated verdict NO-GO (beats panda, beats kNN on kl_rg; does not beat best context-only).
- Parrot copies context (copy ratio 0.00; others 5-12). With parrot excluded (CONTEXT_ONLY = ar, iaaft_ctx; post hoc, disclosed) V still loses: vs best context-only on chaotic systems kl_rg 0/23/1 (median log ratio -0.77), psd_hel2 0/24/0 (-1.29), w1 0/24/0 (-1.50), dc_abs 0/24/0 (-0.16). Verdict unchanged: NO-GO.
- Low-pass check (8 D=3 held-out systems, medians over systems; keep first 64 of 128 DCT coefs per chunk): v2 kl_rg 3.73 / psd 0.207 / w1 0.440 / dc_abs 6.97 / copy 11.2; v2_lp64 3.91 / 0.209 / 0.437 / 6.94 / 11.0. No change. IAAFT-ctx: 0.96 / 0.021 / 0.055 / 5.82 / 5.95. parrot: 0.56 / 0.034 / 0.075 / 0.38 / 0.00. knn_cw: 3.80 / 0.268 / 0.247 / 6.55 / 9.08.
- v2 vs flat_v2: kl_rg +0.03 (20/24 ties), w1 24/0/0 (+0.24), dc 23/0/1: Panda adds little.
- v2 vs Panda alone: kl_rg 24/0/0, w1 22/0/2, psd 18/3/3, but dc_abs 0/24. Panda alone collapses (std ratio ->0), so the win is a low bar.
- D2 (6 systems): v2 band energy misallocated in several systems (band 0 about 2x truth, bands 2-7 about 0.15-0.5x on BetaCellBurster/ExcitableCell; high bands hugely too high on ArneodoVolterra where truth energy is tiny). D3 distance for v2 about 11.4 on every system (constant): not informative about novelty.
- Covariates (n=24, uncorrected, correlation only): novelty rho -0.47 [-0.74,-0.09], D rho -0.40 [-0.66,-0.09], chunk_lyap and lam about 0 (chunk_lyap nearly constant at level 3).

## Inferred / hypotheses (with confidence)
- The high-band-noise explanation for the loss is not supported: truncating to 64 coefs changes nothing (8 systems, D=3, chunk-level DCT). Medium-high confidence the loss is not mainly high-band noise; caveat: small n, boundary effects of per-chunk DCT.
- The gap to IAAFT-ctx on psd_hel2 / w1 is expected by construction: IAAFT of the context preserves spectrum and marginal of the same series (confirm7 validity: IAAFT-of-real at floor on PSD/ACF/W1). These metrics cannot show an advantage over IAAFT. Only dc_abs, irrev, (kl_rg on a few systems) are validity-passing for nonlinear structure (confirm7); on dc_abs v2 (6.97) is not better than IAAFT (5.82).
- Dynamic consistency (dc_abs) near 0.4 is reached only by parrot (copy) and, in confirm7 per-system, by a per-system kNN (0.6); cross-system analogs (knn_cw) and the pooled corrector do not reach it. Hypothesis: consistency with a held-out system's dynamics requires system-specific information from its context; the pooled prior lacks it. Alternatives: chunk stitching discontinuities; sigma0 too large so v2 samples from the generic prior; metric dc_abs partly circular with kNN. Not tested.
- v2 starts from noise, so it discards Panda's short-horizon forecast; none of our metrics measure short-horizon skill (valid prediction time). A method matching long-run statistics but with no forecast skill would score well on our set.

## Not established
Sigma0 selection; seeds; difficulty slope; mixed pretraining; behaviour when context is shorter/longer; whether any corrector beats IAAFT on a validity-passing metric.
