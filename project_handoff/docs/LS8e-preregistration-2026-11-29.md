# LS8e pre-registration: can the chaotic (C) proximal arm be made to converge? (2026-11-29; written before any LS8e number)
Item 1 of the agreed list (convergence, untouched test, seeds, published correctors). LS8d: C failed the convergence gate at 2000 steps (loss change 3.1% vs 6000 steps; dQ(lr 0.02) +0.037). E and W passed. Dev data, deterministic, no test sets used here.
## Question
Is the C failure a budget/step-size problem (fixable) or does the objective have unstable minima (L1 prox term + sorted-marginal + log-spectrum is non-smooth; chaotic windows may have flat/multimodal landscapes)?
Hypotheses: H-budget (more steps converge); H-lr (smaller final lr converges, big lr oscillates); H-landscape (results keep drifting with budget or depend on lr: no converged point exists).
## Design
Same 200 first C stop windows, same R, XW family, l = 1.0 (the LS8d gate point) AND l = 10 (the point most affected: LS8d XW l=10 Q 0.19). Budgets B in {2000, 6000, 12000, 24000} x lr in {0.02, 0.05}, cosine schedule as before. Metrics per run: loss (mean), Q and c on the 200 windows (ratios to BASE, geometric means).
## Criterion (stated now)
A budget B is CONVERGED at l if, for both lr: loss(2B) vs loss(B) <= 2%, |dQ| <= 0.02, |dc| <= 0.01, AND |Q(lr 0.02, 2B) - Q(lr 0.05, 2B)| <= 0.02. Check B in {2000, 6000, 12000} (needs 24000 as 2B for the last).
Outcomes: (a) some B converged at both l -> C XW family may be re-run at that B (separate step, new pre-registration); (b) converged at l=1 only -> restrict C claims to l <= 1; (c) none -> H-landscape: C proximal results are not interpretable and are dropped; report as unconverged.
## Guardrails
No claim about C PROX vs blend from this experiment (it uses no eval sets and no blend comparison). Time budget: if one run exceeds 20 min, stop and report partial.
