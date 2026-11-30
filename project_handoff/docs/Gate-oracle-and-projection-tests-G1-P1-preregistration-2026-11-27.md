# G1 (switch-point frontier / oracle gate) and P1 (B-phase statistics projection): pre-registration, written BEFORE any G1/P1 number
Date 2026-11-27. Dev T1 chaotic, 42 series / 504 windows, 768-step rollouts, seed-free (B deterministic; surrogates seeded). No training. Test split untouched. Prompted by M1: neither learned arm kept the hand-off's distribution while lowering its cost.

## Questions
Q-G: Is there ANY hard B->surrogate switch point (or per-series oracle choice) that meets both M-DIST (marg ratio to B <= 0.40, |log spread| <= 0.25) and M-MAE (MAE h720 ratio <= 1.15, h96 <= 1.05)? If not, M-PASS is infeasible for hand-off-type methods and the M1 criteria were too ambitious (hypothesis: MAE cost of any sampled tail is irreducible; competing: the 384 switch is just badly placed for many series).
Q-P: Does a statistics projection that keeps B's phases (instead of random phases) improve on the random-phase surrogate tail at equal distribution? (hypothesis: B's late forecast still carries usable phase information; competing: B's tail is mean-reverted/collapsed (spread 0.36) so its phases are uninformative and P1 ~ hand-off.)

## G1 design
Arms: hand-off with switch s in {128, 256, 384 (existing), 512, 640}: B chain for s steps, then IAAFT of the REAL context (one-shot, 40 iterations, first 768-s steps of a surrogate rolled as in the existing hand-off). Metrics on the existing eval (marg/psd/spread over steps 336-768; MAE h96/h336/h720), ratios to B, series bootstrap CIs.
Per-series oracle gate (UPPER BOUND, uses truth to choose, not a method): for each series choose s in the grid minimising (MAE720/MAE720_B + marg/marg_B) on that series; report the same metrics. Also report the distribution of chosen s and the gain vs fixed 384.
Readings: G-FEASIBLE if some fixed s meets M-DIST and M-MAE. G-ORACLE-FEASIBLE if only the oracle does (then arbitration has headroom; a learned gate is worth trying). G-INFEASIBLE if neither (then M-DIST and M-MAE jointly unreachable for hand-off-type tails; supports the MAE-vs-distribution conflict explanation, medium confidence only, one surrogate family).

## P1 design
Arm P1: B chain for 384 steps (unchanged), then for steps 384-768 take B's own continued chain tail as the initial state and run 40 IAAFT iterations toward the context's statistics: target sorted values = context marginal quantile-interpolated to 384 points; target amplitude spectrum = context's rfft amplitude interpolated on the frequency axis (k/n) and scaled by sqrt(384/512) for the length change; phases initialised from the B tail. Control: same projection initialised with random phases (should reproduce ~hand-off numbers; sanity). Same metrics and ratios.
Readings: P-HELPS if MAE h720 is lower than the random-phase control with CI excluding the control and marg ratio stays <= 0.40; P-NEUTRAL if within noise (<3% effect treated as noise); P-HURTS if marg > 0.40 or spread leaves 0.78-1.28.

## Caveats stated now
Oracle selects on evaluation windows (optimistic by design). IAAFT length/spectrum rescaling in P1 is an approximation that may itself cost fidelity (a P1 failure is then ambiguous). Single surrogate family. Not a denoiser result; these tests locate where a working denoiser could add value.

## Not included
Training anything; non-chaotic types; learned gate; distribution-level training objective (see discussion of the user's idea, to be pre-registered separately if pursued).
