---
name: methods-and-discipline
description: Standing rules for this project — scientific, estimator, code, and metric discipline, plus communication preferences
---
## Scientific discipline
- Pre-register decision rules, including verdict thresholds, before running any experiment; never adjust based on borderline p-values post-hoc (e.g. Burgers p=0.055 pressure to re-examine a DO NOT PURSUE verdict was correctly resisted)
- Maintain the append-only log with dated addenda — never silent rewrites of prior sections
- n_windows=20 minimum for confirmatory results; n=8 is pilot/exploratory only
- Retract cleanly and document the reason — five major retractions in this project, all properly recorded

## Estimator discipline (standing rule, affirmed July 2026)
- For any new analytical estimator, require (a) explicit literature citation and (b) literature-documented validity conditions (embedding dimension bounds, applicable regimes, parameter-selection guidance) checked BEFORE deployment on real data, not post-hoc
- Precedent audit: Rosenstein λ1, Grassberger-Procaccia correlation dimension, and permutation entropy were all deployed with parameter choices violating their own validity conditions, and all failed or were retired
- Positive counterexample: TDA persistent homology (Section 9) grounded embedding dimension in Takens' theorem before running and was gate-validated against known-topology controls
- The custom heterogeneity index (Experiments 24–26) is bespoke with no direct literature precedent as a named metric — flagged as such

## Code discipline
- Never reconstruct or guess implementations of existing functions or pipelines from memory — ask Anuj to paste the actual source first (five real bugs in one session B3c: transpose orientation, denormalization order, wrong keyword arg, mean-vs-median aggregation, wrong num_samples)
- Checkpoint loading (July 2026): trained checkpoints (baseline_100k, ablation_100k) do NOT load via `AutoModel(trust_remote_code=True)` — it silently resolves to stock transformers PatchTST and fails on rmsnorm
- Correct trained-checkpoint loading: `panda.patchtst.patchtst.PatchTSTForPrediction` + `panda.utils.train_utils.load_patchtst_model` (architecture from training-time config, strict state_dict load), then `panda.patchtst.pipeline.PatchTSTPipeline(mode='predict', model=<loaded>)`
- Verify `use_dynamics_embedding` against each checkpoint's `training_info.json` (baseline=True, ablation=False)
- Published Panda loads via `PatchTSTPipeline.from_pretrained(mode="predict", pretrain_path="GilpinLab/panda", device_map=device)`
- `ChronosPipeline.predict()` takes `inputs=` not `context=`; Chronos in fixed_experiments.ipynb uses num_samples=1
- Per-window MAE is aggregated via np.median (not mean) in the established harness
- Experiment code was historically delivered as downloadable .ipynb notebooks (Anuj maintains a GitHub repo); do not run experiments in the sandbox -- NOTE: the later LS-series phases were actually run in the cloud container with scripts
- Always checkpoint everything (long runs save per-arm results and resume after a stop)

## Metric discipline
- MAE is appropriate only at H<=128 (single pass, "weather not climate")
- For rollout-horizon claims (H>336) use correlation dimension fidelity or distributional metrics (CRPS, Hellinger, KL/D_stsp, weighted energy error from ChaosNexus/Zhang-Gilpin 2024)
- When distributional metrics disagree, investigate estimator fragility before accepting the outlier result — correlation dimension has failed most often

## Communication
- Anuj prefers short, plain-language text for team messages, and explicitly corrects verbosity and AI-sounding headings
- Formal/technical content goes in LaTeX with precise notation
- Anuj pushes back on overconfident claims (stale diagnoses, directional errors, unsupported inferences) and expects honest uncertainty
- The corrector must NOT be Panda-specific: it should work for any frozen forecaster (Panda, Chronos, ...)
- Corrector designs must not be chaos-only: they must also handle non-chaotic real series (ETT/Weather)
- Every mechanism in a corrector design needs a principled basis, not just a heuristic; state the basis or flag it as heuristic
