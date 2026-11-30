# HANDOFF — UNSW "Panda" project (written 2026-11-30)
Purpose: let a fresh Claude session (any account) continue with Anuj without re-explaining anything.
FIRST ACTIONS for the new Claude: (1) read this file, (2) read PROJECT_INSTRUCTIONS.md (and set them as the Project instructions), (3) read memory/ (who Anuj is, standing rules), (4) read docs/Design-audit-and-normalisation-check-2026-11-30.md, docs/LS29..LS31-findings, (5) ask Anuj what he wants next — the open options are in section 7.

## 1. Who / what
Anuj (IISc BTech, CSA), GToR practicum at UNSW with Prof. Flora Salim; day-to-day supervisor postdoc Toan Nguyen; IISc advisor Prof. Chiranjib Bhattacharyya. Project began as Panda-vs-Chronos mechanism hunting (five null tests) and became a **general long-horizon corrector**: take any base forecaster, context 512 -> horizon 768 (6 chained 128-step chunks), improve rollouts with the right metric per series type and no harm elsewhere; if impossible, explain why. Anuj wants honest critique, not narrative (see PROJECT_INSTRUCTIONS.md). He swears occasionally and dislikes verbosity/AI-sounding headings; explain in plain language, with a worked numeric example when asked.

## 2. Working discipline (standing)
Pre-register thresholds before seeing numbers; dev data only for selection; clean/untouched data for confirmation; effects <= ~3% treated as noise (our rule); checkpoint everything; retract openly; label OBS/PAT/HYP/SPEC; always >=2 alternative explanations; High/Med/Low confidence. Never guess existing code — read the source. Save durable findings as docs (project docs named like `claude/LSnn-findings-2026-11-29.md`).

## 3. The frozen design (v1.1) in one page
Eval: per-window z-norm by CONTEXT mean/std (+1e-6), clip ±8 (applied to future too). Head = steps 1–384 (seasonal mean only); tail = steps 385–768. MAE720 = steps 1–720. Realism score Q on steps 337–768 (PSD distance + marginal Wasserstein; NOT a proper score).
Members: Panda (zero-shot GilpinLab/panda, chained 128-step), ridge head (x_last + (x−x_last)·W+b), rollout net (SNet d=96, 3 layers, patch 16, ridge base + transformer residual, zero-init output, rollout loss over 3 chunks; E trained on ETTh1/h2/m1/m2, W on weather; hand-assigned: electricity/traffic/exchange/Beijing/Melbourne -> E, solar -> W), seasonal mean (period from {24,96,144}, K=min(3,512//p) periods tiled).
FB (backtest selector): d = mean|M_k − median| / max(std(ctx),1e-3) over tails; tau=0.2644; if d>tau -> seasonal tail, else weights ∝ (1/(m_k+eps))^2 from a padded backtest (forecast 128 from xb=[x0×128, x[:384]], compare with x[384:512]). F = FB tail.
Realism V1: P = project3 (40 alternating iterations: rank-remap to context quantiles ⇄ impose context |rfft| amplitudes), P1 = P − mean(P) + mean(F), V1 = 0.6F + 0.4P1; output = seasonal head + V1 tail. Routed v1: pointwise decisions use F (or CM1 amplitude rescale), path decisions use V1.
Decision battery T1 peak, T2 per-step reserve, T3 storage range, T4 longest run above ctx q90, T5 ramp max|z_{t+24}−z_t|, T6 level-free range (+T7 dip duration, T8 ride-through energy in LS31); asymmetric cost cu=5:1; comparators D, M, N, CM1, CMV, ENSQ, QN, QB. Code: code/ (ls29_run.py, ls25_run.py, ls27_run.py, ls24_run.py, ls28_run.py, ls8b_lib.py, lane_ew.py, suite.py, ls15_run.py, corrpanda.py …). Diagram: code/ls32chk/fig/design.png.

## 4. What the evidence says (honest summary; details in the docs)
- OBS: Panda alone collapses spread (spread ratio 0.06–0.43) and has PSD error 1.7–3.4 vs 0.17–0.6 for context replay (docs/Distribution-deficit-survey).
- OBS: Realism stage reliably improves Q on clean data (LS29: Q 0.58/0.56 vs baseline; replicates), but Q is what it optimises. Under decision tasks the gain is mostly **amplitude** (parameter-free CM1 rescale beats V1 on peak/storage/duration/fluctuation; LS30) — matched-variance iid noise explains the ramp gain (LS30 S3). LS31: CRPS/energy gains vs deterministic F are added spread (E_R vs matched noise ≈ 0); variogram (temporal structure) gains small on dev (+6%), below bar on replication; persistence decisions U2 FAIL.
- OBS: LS29 C2 no-harm FAIL (T2 per-step reserve −3.7%). Accuracy of the full pipeline vs the seasonal mean (LS29 C4, descriptive): +0.6% Beijing, +6.8% Melbourne.
- OBS (Design audit, 30 Nov): the non-seasonal accuracy stack adds ≈0 over the seasonal mean alone (seasonal-only ≈ −2.1% tail MAE vs full); rollout net removable (+1.0%, noise); sign pattern of V1 gains/losses robust to robust-normalisation conventions on Beijing/Melbourne (section B of the audit doc). Normalising the future by context stats is an evaluation convention, not a proven-best choice.
- THEORY (not proven here): for mixing processes the long-horizon conditional mean tends to the climatological/seasonal mean, so MAE gains over seasonal are expected small; IAAFT-type projection preserves marginals+linear correlation but destroys nonlinear structure (irreversibility, state-dependent variance).
- Published correctors (ECHO, ELF, delta-Adapter, UEC-STD): all report MSE/MAE point accuracy at 96–720, compare vs backbones/other correctors, not vs seasonal means; none reports distributional realism; none uses Panda (docs/Published-correctors-survey). We have not reproduced their numbers.
- Confidence: realism-stage target (Q) replication High; "decision value from realism beyond amplitude" Low-to-negative; "usefulness proven" NOT established; "generalisable corrector" Medium at best for accuracy (≈ seasonal mean), unsupported for dynamics.

## 5. Anuj's latest open questions / ideas (30 Nov)
1. Realism stage is distributional only (IAAFT-like), lacks dynamics. He wants a **temporal recovery layer** after it: long rollouts that mimic how the system would evolve (not just close to seasonal mean, not just the right shape). Candidate mechanisms (all UNTESTED hypotheses): M1 seasonal+residual AR with innovation bootstrap; M2 analog / state-matched resampling; M3 phase-locked fluctuation; M4 in-context dynamics (NVAR/Koopman/delay embedding, gated); M5 multichannel grey-box ARX (ETT oil temperature vs load); M6 learned conditional generator. Evaluate with ensemble proper scores + dynamics statistics (irreversibility, ACF of |x|, return times, state-conditioned ramps) + the decision battery vs the forecast-free QB baseline.
2. A Perplexity prompt on "dynamics of real series without equations" was requested (may need to be re-issued).
3. Why train only on ETT and use everywhere; whether to drop the rollout net or repurpose it (audit says removable).
4. How published correctors get accepted: they claim MSE gains at 96–720 on benchmarks vs backbones, and (delta-Adapter) interval coverage; no seasonal-mean baseline.
5. LS32 plan (NOT yet pre-registered): net/member ablations, hybrid M1+M3 vs QB, surrogate dynamics test, exponent/tau/a ablations; update Part I report with LS29–LS31 and fix the unsupported rollout-training claim.

## 6. Environment
Container (cloud) used for the LS series: venv /home/claude/ls9/v; env SUITE_CPU=1 HF_HUB_OFFLINE=1 HF_HOME=/home/claude/hf; run scripts without -I. Not included in this bundle: HF cache, raw datasets (ETT, weather, electricity, traffic, solar, exchange from the usual public sets; Beijing = UCI id 501; Melbourne pedestrian = City of Melbourne open data), the venv, large .npz. Checkpoints (rollout nets, 6 .pt files): code/ls22/out/ck/RO_S_{E,W}_s{0,1,2}.pt. Laptop repo: Desktop\UNSW_Panda (= github.com/AnujB05/UNSW_Panda) has its own CLAUDE.md (duplicate-file rules, experiment index 1–45) and STATUS_NOTES.md; panda_longhorizon_gap/ holds the earlier laptop-run corrector work (3.5 GB, mostly untracked).

## 7. Options to propose next
(a) pre-register and run LS32; (b) temporal layer prototype M1+M3 vs QB; (c) update ISP Part I report; (d) second Perplexity prompt (decision pain points); (e) fetch delta-Adapter body/ELF and per-horizon UEC tables to settle the "how do correctors beat baselines" question.

## 8. What is NOT in the bundle (be honest with Anuj)
- All 201 project docs (claude/ folder) are now exported in docs/; DOCS_INDEX.md lists them. The 23 project data CSVs are now in data/ (byte-exact copies).
- transcript/session_d75b6390_raw.jsonl is only the last part of this working session (98 lines, post-compaction); earlier turns were summarised and are lost except via the docs.
- Excluded on request: startup (stealth-lab) and coursework memory. Also not exported: dro-course-project, adjoint-flow-matching-steering, recent-work (unrelated personal memory).
