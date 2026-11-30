# LS26 pre-registration (before any LS26 number), 2026-11-29
Why: LS25 showed Q-type gains without decision gains. Three checks of the competing explanations. Same forecasts as LS25 (FB v1 tail, steps 385-768; eval windows dev-reused; not confirmatory). Primary datasets electricity, traffic, solar; ETTh1/ETTh2/weather reported separately.

## Check 1: does scaling explain the Q gain?
Q (spectral x marginal distance relative to A, as before; steps 337-768, head = seasonal-mean head) for C (deployed), D (variance-matched), M (max-matched), N (iid noise). SCALE-EXPLAINS if median over the 3 primary datasets of (1-Q_D)/(1-Q_C) >= 0.5.

## Check 2: is timing the bottleneck? (phase swap)
Oracle-phase forecasts: tail amplitudes from the forecast, Fourier phases from the TRUE tail. A_op = that; C_op = 0.6 A_op + 0.4 projection(A_op); D_op = variance-matched A_op. Decisions as LS25 (peak, cu=5; reserve, r=0.5, cu=5). TIMING-BOTTLENECK if the projection helps with true phases but not with forecast phases: C_op beats A_op and D_op on reserve by >=5% mean cost reduction, 95% CI excluding 0 (series bootstrap), >=60% of series, while LS25 C vs D on reserve was negative.

## Check 3: scenario use (distribution of outcomes, not pairing)
Storage-need statistic of a trajectory z (tail, context-sd units): S(z) = max_t cumsum(z) - min_t cumsum(z) (storage range to deliver constant output at the context mean). Also peak max(z). For each dataset, compare the distribution over windows of S for each arm with the distribution for the truth: 1-D Wasserstein W (lower better), plus relative error of mean and 90th percentile. Arms A, C, D, M, N.
SCENARIO-USE benefit if C has lower W than D and than M in >=2 of the 3 primary datasets and mean W reduction vs D >= 10% (cluster bootstrap over series, 95% CI excludes 0). Secondary: paired per-window error |S(z)-S(y)|.

## Interpretation table (fixed)
Scale explains Q + no scenario benefit => realism metric gain is a scale effect, no decision value shown. Scale does not explain Q + scenario benefit => realism has value for scenario use, not for point-forecast decisions. Timing-bottleneck true => fix timing (phase) before claiming realism helps decisions. All three negative => realism unsupported as a decision-relevant property in these tasks.
No change to thresholds after seeing results; deviations listed.
