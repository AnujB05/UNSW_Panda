# confirm8 design and fixed read-out rules (written before results), 2026-11-18
Panda only. Follows confirm7 (kNN analog forecaster matched or beat Panda+corrector on every metric that passed validity). Judge unchanged (confirm7 all_metrics; one-step consistency model fitted on the full 24 train series).

## Sections
- A data efficiency: v1/v2 corrector vs kNN trained on 1, 3, 6 train series (24 = confirm7). Systems: lorenz63, rossler, halvorsen14, lorenz_obs_noise, quasi_periodic. Sigma0 taken from the confirm7 (n=24) selection, not re-tuned per n (caveat).
- B base ablation: corrector on Panda vs persistence vs kNN as the base; sigma0 re-selected per base with score3.
- C fairness: 12000-step corrector (confirm7 used 5000), sigma0 selected with score3 = score2 + log1p(state-space KL), optional extra seeds.
- D higher dimension: Lorenz-96, 10 variables, dt 0.02 (lambda1 about 1.19 in a short stub audit, about 3 Lyapunov times per chunk); needs Panda to accept 10 channels (checked in-notebook); validity gate re-run first.

## Fixed read-out rules
- Metrics count only where the confirm7 validity gate passed (kl_rg, dc_abs on chaos); D re-runs the gate.
- A niche: at n=1 and 3, on >= 2 of 5 systems, v1 or v2 beats kNN on kl_rg AND dc_abs (wins >= 6/8, |z| >= 2) while kNN is still better at n=24. Else no niche.
- B: Panda useful in-system only if Panda+corrector beats flat+corrector and knn+corrector with the same criterion. Also record whether knn+corrector beats knn alone.
- C: if the 12000-step, score3-selected corrector reaches kNN (no |z| >= 2 gap in kNN's favour on both metrics) on >= 2 of 3 chaotic systems, the confirm7 gap was training or selection; else it stands. One seed: close calls are undecided.
- D: report kNN's degradation vs Lorenz-63 and whether the corrector beats it.
- Report medians as well as means for KL.

## Caveats
8 test series, one seed (unless added), synthetic data. kNN has no tuning; corrector arms in B and C are tuned with score3 chosen by me after seeing score2 favours linear surrogates. Persistence base is uninformative by design. dc is partly circular for the kNN arm. In D, 10-D state-space KL and Lyapunov estimates are noisy and nothing was tuned for 10 dimensions.

## Build notes (stub tests only, not evidence)
All four sections run end to end on a stub predictor. Stub numbers must not be read.
