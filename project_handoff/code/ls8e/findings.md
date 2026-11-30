# LS8e findings: can the chaotic (C) proximal arm be made to converge? (2026-11-29; dev data, 200 C stop windows, XW family, no test sets)
Run: ls8d/ls8e_run.py (checkpointed, out/ck), output ls8e/out/ls8e_runs.csv. Pre-reg: claude/LS8e-preregistration-2026-11-29.md.
## Deviation (registration error, found at analysis)
The pre-registered criterion compares B vs 2B for B in {2000, 6000, 12000}, but the grid {2000, 6000, 12000, 24000} has no 4000, so the 2000 comparison is impossible; I used 2000->6000 (3x) as an extra row. 6000->12000 and 12000->24000 are valid doublings.
## Observations (loss change %, dQ, dc between consecutive budgets; lr 0.02 / lr 0.05)
l=1.0: 6000->12000: 2.0%/0.8%, dQ -0.016/-0.008, dc +0.0098/+0.009, lr gap at 12000 -0.019. 12000->24000: 1.7%/0.8%, dQ -0.015/-0.007, dc +0.0107/+0.009, lr gap -0.012.
l=10: lr 0.05: 6000->12000 loss 4.2%, dQ -0.002, dc +0.006; 12000->24000 loss 1.1%, dQ -0.001, dc +0.002. lr 0.02: loss still falling 18% and 17%, dQ -0.029/-0.016, dc +0.021/+0.021. lr gap at 24000: -0.004.
Trajectory l=1, lr 0.05: Q 0.355, 0.331, 0.323, 0.316 and c +0.054, +0.070, +0.079, +0.088 for B = 2000..24000 (Q improves and accuracy cost grows together: motion along the trade-off, not a free gain).
## Reading against the registered criterion
- l=1: B=6000 (vs 12000) passes narrowly (loss 1.95% vs 2%, dc 0.0098 vs 0.01, lr gap 0.019 vs 0.02: all at the limit); B=12000 (vs 24000) fails on dc (0.0107 > 0.01, lr 0.02). Outcome (b)-like, but borderline.
- l=10: fails (lr 0.02 never converges inside 24000 steps). Yet lr 0.05 converges by 12000-24000 and both lrs agree within 0.004 Q at 24000, so the failure looks like slow convergence at the small lr, not a missing minimum. This is not the registered outcome; stated as inference.
## Inference and caveats
- LS8d's C results at 2000 steps were not converged: more steps move Q down and c up. The LS8d C comparison with the blend therefore compared the blend to an early-stopped (effectively milder) PROX; its win/loss is not interpretable.
- Alternatives: (1) slow drift is an optimiser artefact of cosine-lr Adam on non-smooth L1 terms; (2) there is a true minimum near Q~0.31 for l=1 not yet reached; (3) the objective has a long flat valley along the accuracy-realism trade-off, so any finite budget is a point on that path. Not distinguished here.
- Confidence: High that 2000-step C results are unconverged; Medium that l=10 converges to about Q 0.137, c +0.14 at lr 0.05; Low that l=1 is converged at 6000 (borderline, drift continues).
## Decision
C PROX can only be used with >= 6000 steps (l=1) or >= 12000 (lr 0.05, l=10); a re-run of the C family at 12000 steps, lr 0.05 would cost about 6 grid points x ~12 min x 4 families (~3 h). Not run: the proximal arm is not in the report and a payoff is unclear. Needs your call.
