# Suite NP pilot (no Panda forecast) – interim observations, 2026-11-24
**IMPORTANT CORRECTION (added after first CP rows):** the table below compares NP arms only against hold and ridge. Raw Panda was not in the NP-stage references. The CP stage shows raw Panda first-chunk MAE = 0.396 (T1), 0.137 (T2), 0.813 (T3 ETT). So every NP arm (0.75-0.88) is ~2x (T1) and ~6x (T2) WORSE than Panda on the synthetic types; only on ETT is an NP specialist (S_T3 0.747) better than Panda (0.813). "Specialists beat pooled" below means better than other nets that are all far from Panda on T1/T2; it is not evidence of a useful corrector on those types.
Also: the T3 split in BOTH NP and CP runs is the old ETT-only split (28 series; CP log confirms `T3 ... 28 eval series`), so NP and CP twins ARE data-matched. The `_v2` rerun (with weather) is not matched to the CP run.

STATUS: interim, ETT-only T3, 2 seeds (PBIG 1). Setting: manifest in Suite-run-manifest-2026-11-24.

Metric: teacher-forced first-chunk (h128) MAE, context-sd units, mean over held-out series (T1 42 dev chaotic systems, T2 12 series from 4 held-out non-chaotic families, T3 28 ETT channel series, last 4 months).

| arm (s0/s1 avg) | T1 | T2 | T3 |
|---|---|---|---|
| hold | 1.056 | 1.075 | 0.997 |
| raw Panda (from CP stage) | 0.396 | 0.137 | 0.813 |
| pooled ridge G | 0.845 | 0.861 | 0.798 |
| S_T1 | 0.785 | 0.789 | 0.874 |
| S_T2 | 0.994 | 1.130 | 1.082 |
| S_T3 | 0.857 | 0.881 | 0.747 |
| P (pooled, no id) | 0.830 | 0.828 | 0.790 |
| PID (FiLM) | 0.834 | 0.849 | 0.777 |
| SH (shared enc + heads) | 0.836 | 0.842 | 0.779 |
| PBIG (s0) | 0.831 | 0.825 | 0.794 |
| CP S_T1 (s0, first CP row) | 0.421 | 0.166 | 0.804 |

## Observations
- Seed spread <=~1% (S_T2 ~0, P T3 0.5%).
- Among NP nets: specialists beat pooled on their own type for T1 (-5.5% vs P) and T3 (-3.7% vs best pooled PID; -5.5% vs P); pooled arms only slightly beat ridge G.
- S_T1 is also best NP net on T2 (0.789 vs P 0.828); S_T2 is worse than hold on T2 (1.13 vs 1.07).
- S_T1 on T3 is worse than ridge G (0.874 vs 0.798); S_T3 on T1/T2 is also worse than ridge.
- FiLM/heads vs plain pooled: helps T3 (-1.6%), hurts T2 (+2.5%); no clean win. PBIG ~ P (1 seed).
- First CP row (S_T1 s0): vs raw Panda it is +6% worse on T1 (0.421 vs 0.396), +21% worse on T2, -1.1% better on T3. i.e. the corrector on the type it was trained on (T1 held-out dev systems) does not beat Panda at the first chunk.
## Interpretations (hypotheses, not tested)
- Why do NP nets sit ~2x above Panda on chaotic/synthetic data while ETT is the only place they win? Candidates: (i) Panda is genuinely far better on short-horizon chaotic/regular dynamics and a 0.25M net from 30k windows cannot approach that; (ii) the objective/normalisation (per-window, L1, G+Delta) handicaps NP; (iii) train/stop/eval systems in T1/T2 differ more than ETT's train/eval segments. Not isolated.
- Pooling interference (medium); specialist advantage partly from type-matched G (open confound); T2 held-out families resembling T1 dynamics (low).
## Caveats
Weather missing; per-arm G differs; one eval protocol (teacher-forced h128); eval windows overlap; T2 held-out has 12 series (4 families); no router yet; CP so far 1 arm.
## Exp 0 (linear probe, ETT-only T3)
Diagonal gains tiny (T1 +0.026, T2 -0.30 overfit, T3 +0.050); off-diagonal negative -> uninformative at linear level. Rerun pending.
