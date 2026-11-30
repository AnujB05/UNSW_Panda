# Outside review 4 (ChatGPT) on regression + denoising design: triage, 2026-11-25
Source: ChatGPT reply to chatgpt_prompt_denoising_regression_design. Its reading-status claims are NOT independently checked (EDM and TSDiff "verified by reading", PDE-Refiner abstract only, DDPM recalled). Treat citations as unverified until we open them. User addition: it is NOT necessary to put everything in a single net; modular designs (separate regressor and denoiser) are allowed.

## Accepted (agrees with our evidence or is a clear improvement)
1. Stopping rule: MAE-of-mean alone is not fair for a distributional objective. Record 3 checkpoints per run (best pointwise, best distributional, best distributional subject to MAE <= 1.03x), freeze the rule, use separate validation trajectories. (accept; it is a design choice, not literature-established)
2. Valid-combination table instead of a full factorial (R has no sampling; D has no regressor, etc.). Accept: the "factorial" was not clean.
3. Controls: ridge twin (ridge + denoiser vs neural + denoiser), IAAFT-skeleton + denoiser, residual-bootstrap (Arm D) to show the neural denoiser adds more than variance, matched-compute reporting (params, training compute, inference evaluations).
4. Minimal go/no-go experiment before any wide factorial: Panda | Panda+regression | Panda+regression+conditional denoiser | Panda+regression+residual bootstrap, 8 trajectories per context for stochastic outputs, decision rules: C improves >=1 predeclared distribution metric over B consistently across held-out systems with <=3% MAE loss AND beats the bootstrap. (accept)
5. Residual-scale calibration (per type and base) and testing residual predictability (mean, variance, autocorrelation, spectrum) BEFORE building the denoiser; training on matched residuals from the actual base, with out-of-fold residuals to avoid in-sample overfit; real residuals + calibrated corruption as augmentation only.
6. Report sample / ensemble mean / ensemble median separately; K=8 screening, 16 shortlist. Chaotic-system caveat: separate trajectory metrics (MAE, VPT) from statistical metrics; do not merge into one score.
7. Base-form confound (G+Delta vs F+Delta) must be resolved first: this is already the running long-horizon study (CPF vs CPG).

## Not accepted / corrected
- "EDM large-sigma limit does not reproduce an L1 regressor" is correct in substance: the sigma->inf limit of an L2-trained denoiser is the conditional MEAN, our regressor is L1 (median). So a single net does not automatically replace our regressor; test a separate regression head/net first. (We had said "mean"; the L1/median point is a valid refinement.)
- Reviewer says our proposed noise schedule has "25% high-noise" -- we proposed nothing quantitative; the three-schedule comparison it suggests is reasonable but its numeric ranges are blank in the pasted text (formulas lost); we cannot adopt them until written out.
- Its table claims "R→D: Yes mean/sample/refine/hand-off" etc. without our data; treat as design suggestion, not evidence.
- "Priority 3 joint model" confidence medium-high is not supported by any result of ours (no joint result exists).

## Alternatives to the reviewer's ranking (ours)
- Modular is allowed: regressor net R (pointwise, Panda-base) + separate residual denoiser D conditioned on R's output (and optionally on Panda forecast) is the cleanest first test; joint single-net (shared backbone, regression head + EDM head) is a later comparison. Single-net-with-wide-sigma is demoted to an ablation (reviewer rank 5).
- Hand-off by horizon only after a measured crossover.
## Confidence
- Need for a bootstrap control and a go/no-go step: high.
- That denoising will add value beyond regression/IAAFT/bootstrap: low-medium (reviewer also says medium-low); no result of ours supports it yet.
## Status
Pre-registration for the denoising go/no-go to be written AFTER the long-horizon regression results are in (current queue: suite_master3). Reviewer's suggestion to pre-register before looking at running results is acknowledged; we have NOT looked at long-horizon rows yet.
