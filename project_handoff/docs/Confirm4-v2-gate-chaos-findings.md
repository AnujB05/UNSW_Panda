# confirm4: noise-start (v2), gate, chaotic regression, 2026-11-17
Panda only, 8 test series per system, one seed, selections on 6 validation series, 5000 training steps, synthetic. v1 = ODE from the flawed chunk, v2 = noise-initialised start, v2+gate = v2 only when chunk std / reference < tau. Gate rule: within 15% (+0.02) of best validation score, lowest validation MSE.

## Tail metrics on test (PSD / ACF / W1 / MSE_all; median std ratio)
- sine_noisy: panda .261/.308/.733/.95 (std .17); v1 .077/.120/.103/1.34 (.87); v2 .014/.085/.034/1.54 (1.00); parrot .020/.030/.067/1.56
- ar2: panda .561/.610/.870/1.17 (.00); v1 .037/.228/.781/1.19 (.10); v2 .010/.100/.138/2.12 (.93); v2+gate .010/.097/.166/1.99 (fire .92); parrot .073/.216/.216/2.00. MSE 2.0 = price of a correct sampler.
- ar1_slow: panda .240/.422/.957/1.52 (.02); v1 .131/.287/.954/1.54; v2 .031/.114/.513/2.29 (.72); parrot .198/.328/.922/2.92
- lorenz_obs_noise: v1 .022/.124/.206/1.71 (.90); v2 .017/.125/.378/2.07; v2+gate .014/.140/.381/1.95 (fire .81); panda .245/.482/.799/1.18; parrot .091/.290/.431/2.01
- sine_clean: panda .003/.048/.219/.66; v1 .006/.074/.043/1.20; v2 .007/.096/.026/1.52; v2+gate .004/.048/.050/.79 (fire .11); parrot .000/.003/.012/.06
- quasi_periodic: panda .087/.189/.370/1.33 (.80); v1 .006/.049/.034/1.57; v2 .011/.064/.025/1.52 (gate tau inf); parrot .000/.007/.021/.48
- lorenz63: panda .144/.325/.726/1.15 (.19); v1 .010/.111/.394/1.51 (.81); v2 .122/.290/.902/2.00 (.70); v2+gate .123/.306/.513/1.40 (fire .66); parrot .091/.301/.440/2.01
- rossler: panda .045/.151/.275/1.11; v1 .006/.036/.209/.99 (.93); v2 .007/.057/.325/1.55; parrot .003/.028/.084/.96
- halvorsen (see caveat): panda .301/.450/.683/.75 (.09); v1 .023/.578/1.528/3.04 (std 1.65); v2 .165/.662/2.995/14.25 (std 2.04); v2+gate .090/.203/.466/.72 (fire .65); parrot .000/.002/.022/.10

## Reading
- Noise start fixes amplitude where Panda's chunk is collapsed and the series is stochastic (ar2, ar1_slow, sine_noisy; paired wins on PSD 8/8). Confidence: medium-high (8 series, one seed).
- v2 REGRESSES on chaotic systems: lorenz63 PSD .010 (v1) to .122 (v2), rossler worse on W1/MSE, halvorsen diverges. v1 is better on chaos and on lorenz_obs_noise (W1, MSE). So one start rule does not fit all. Hypothesis: use the flawed chunk as start when it retains attractor structure, noise start when it is collapsed. Untested.
- Gate: selective only on sine_clean (fire .11, MSE .79 vs .66 panda, vs 1.52 ungated; still +0.13 MSE) and halvorsen (suppresses the blow-up). tau inf (always fires) chosen on 3 types; a std-based gate cannot detect spectral-only failure (quasi_periodic).
- Parrot dominates sine_clean, quasi_periodic, rossler and (see caveat) halvorsen on every metric. Parrot also wins ACF on sine_noisy (.030 vs .085). Parrot copies context, so copy-resistance metrics are still missing.
- Panda MSE is barely below the context-mean predictor (zero): e.g. sine_noisy .95 vs 1.00.

## Caveats and flags
- HALVORSEN: parrot MSE .10 on every test series, identical long-lag autocorrelation (.82) for all 8, seeds 0 and 100. In this regeneration the series look like one periodic orbit, not chaos. Do not read halvorsen as a chaos regression. It also does not match the earlier long-horizon Halvorsen result (tail KL corrector .077 vs Panda 12.8); not reconciled (training steps, test sets, metric all differ).
- Chaotic systems were freshly simulated, not the earlier test sets; tail KL was not computed.
- v2 sigma0 for ar2 hit the grid edge (12).
- 9 systems x several metrics on 8 series: no multiplicity control.

## Next
1. Recipe with start type chosen on validation (v1 / v2 / gated), checked on test; verify the Halvorsen data (Lyapunov exponent).
2. Copy-resistance metric (novelty vs context) to deflate parrot wins.
3. Spectral gate signal (PSD distance to context), for quasi_periodic.
4. Chronos as base predictor and as baseline with the frozen recipe.
