# Non-chaos long-horizon diagnostic (run 16-17 Nov 2026): do frozen forecasters collapse outside chaos?

Setup: closed-loop rollouts, 28 chunks x 128 = 3584 steps, 512 context, no corrector. Models: Panda (GilpinLab/panda, median forecast), Chronos-T5-small (amazon/chronos-t5-small, 8 samples per call, MEDIAN taken). 12 synthetic series per type, one seed, no CIs. Tail = last 2048 steps; all in context-normalised units. Floor = first vs last 2048 steps of the same real continuation. Parrot (E=48) as reference. Chronos made cell 4 take ~400 min on CPU (Panda ~0.08 s/call).

## Observed (tail std ratio arm/real | MSE at chunk 28; MSE of a constant at the context mean ~ 1.0)
| series | Panda | Chronos | parrot |
|---|---|---|---|
| sine_clean | 0.82 \| 1.63 | 0.99 \| 2.49 | 1.00 \| 0.12 |
| sine_noisy (noise 0.3) | 0.15 \| 1.00 | 0.46 \| 1.21 | 1.00 \| 1.56 |
| quasi_periodic | 0.96 \| 2.09 | 0.99 \| 1.64 | 1.00 \| 1.13 |
| ar1_slow (phi 0.97) | 0.09 \| 1.60 | 0.017 \| 1.33 | 0.81 \| 1.90 |
| ar2_stochastic_cycle | 0.010 \| 1.13 | 0.019 \| 1.12 | 1.01 \| 2.73 |
| seasonal_trend (non-stationary) | 0.13 \| 77.6 | 0.27 \| 89.7 | 0.53 \| 80.4 |
| lorenz_obs_noise (15%) | 0.11 \| 1.11 | 0.10 \| 1.03 | 0.89 \| 1.68 |

- Collapse (std ratio << 1) appears on every stochastic or noisy series (noisy sine, AR(1), AR(2) cycle, noisy Lorenz) for BOTH models, not only on chaos. It does not appear (in std) on deterministic periodic series.
- On deterministic periodic series (sine_clean, quasi_periodic) amplitude is kept but MSE grows above the series variance (1.6-2.5): phase/frequency drift (H3). Parrot is far better on sine_clean (MSE 0.12 vs 1.6 / 2.5).
- Chunk-0 std ratio is near 1 for noisy sine (Panda 0.92 = the noise-free forecast), then decays to 0.15 within ~6 chunks; for AR(2) it falls from 0.6 to 0.01 by chunk ~7.
- DCT-band energy: for stochastic series the loss is in almost all bands (even the lowest band down 15x on AR(1)), not only high frequencies. For sine_clean the ratio is >1 at high bands but the real energy there is ~0 (denominator tiny: not informative).
- Where parrot preserves variance on stochastic series its MSE is higher (1.4-2.7) than the near-constant forecasts of Panda/Chronos (~1.0-1.6).

## Verdict against the pre-stated rules
- H1 (general collapse): holds for stochastic/noisy series, not for deterministic periodic ones.
- H2 (chaos-specific): not supported as stated; collapse occurs on non-chaotic stochastic series.
- H3 (phase/amplitude drift): supported on deterministic periodic series.
- Refined hypothesis (untested): collapse tracks unpredictability (innovation noise or sensitive dependence), not chaos per se.

## Interpretation caveats (alternatives)
1. For linear stochastic series (AR(1), AR(2)) a decaying conditional mean IS the MSE-optimal point forecast, so "collapse" is not a model error there; it is the difference between forecasting (minimise MSE) and simulating (preserve distribution). A variance-preserving sample path has about 2x the MSE of the mean forecast. The objective for "better rollouts" must be stated.
2. Noisy sine: chunk 0 matches the optimal noise-free forecast but later chunks lose the sinusoid itself (0.92 -> 0.15), which mean regression alone does not explain; closed-loop feedback (own smoothed output as context), noise confusing phase estimation, and instance-normalisation effects are alternatives. Separate with teacher-forced vs closed-loop per-chunk std (corrlib.oracle_chunks).
3. Chronos result is partly my design: median over 8 sampled paths shrinks variance. A single sampled path (probabilistic mode) may not collapse. Untested.

## Flaws in the diagnostic itself (fix before reuse)
- Spectrum flag (PSD Hel2 > 3x floor) fires on nearly everything incl. parrot when the floor is ~1e-5; use absolute thresholds.
- seasonal_trend: std ratio and MSE confounded by trend (normalised by context stats); parrot also "collapses"; interpret separately.
- 12 series per type, one seed, synthetic only, no intervals; real data not run.

## Implication for the roadmap (decision D0)
A gap exists beyond chaos for stochastic/noisy series (broad claim viable), but it coincides with MSE-optimal behaviour of point forecasters, so the claim must be framed around distributional/simulation fidelity with MSE reported alongside. For predictable periodic series the failure is phase drift and a distribution corrector is the wrong tool (parrot beats both models). A predictability-aware gate or lambda-guidance becomes necessary.
