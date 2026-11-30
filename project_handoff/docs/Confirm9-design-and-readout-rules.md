# Confirm9: zero-shot pretrained corrector pilot -- design and pre-stated read-out rules (2026-11-18)

Status: notebook built and stub-tested end to end (stub numbers are meaningless). No real result exists yet. Rules below live as constants in readout9.py and must not be edited after results are seen.

## Question (research-first)
Does ONE system-agnostic corrector, pretrained once on a pool of dynamical systems, improve Panda's long closed-loop rollouts on systems it never saw, and does it beat (a) Panda alone, (b) context-only generators (parrot, AR(24), IAAFT-of-context), (c) a plain pretrain-library analog (kNN, channel-wise and D=3 multichannel)?
Why interesting: confirm7/8 showed per-system kNN matches or beats Panda+corrector on low-D chaos. That does not decide whether a pretrained, amortised corrector can win ZERO-SHOT, which is the only regime where the corrector's training cost is paid once and where a per-system analog cannot be fitted.
Competing hypotheses: H1 pretrained corrector transfers (beats panda and context-only, maybe kNN); H2 transfer fails (corrector ~ smoothed memorised kNN, no gain off-manifold); H3 gain comes mostly from the base-free prior (flat_v2 arm matches v2), i.e. Panda adds nothing.
Distinguishing arms: v2 vs flat_v2 (is Panda needed), v2 vs knn_cw/knn_md (equal library), v2 vs parrot/ar/iaaft (context-only), regular and real strata (do-no-harm).

## Pool (frozen; sha256 75aa2da4...)
- 91 chaotic dysts systems kept (after screening and de-duplication, split by whole signature cluster): 51 pretrain, 11 val, 28 test (one extra: Torus, regular, test). 79 are 3-D, 11 are 4-D, 2 are 6-D. Only low-dimensional chaos is represented.
- Difficulty sweep: same systems at ~1, 3, 9 Lyapunov times per 128-step chunk. Realised values are narrower than nominal (level 9 median 5.4, many hit the 12-points-per-period limit); use realised chunk_lyap as covariate.
- Labels: db Lyapunov exponent mostly agrees with direct Benettin estimates (Lorenz 0.903 vs 0.905, Rossler 0.069 vs 0.071); the 0-1 test was unreliable and is not used as a label. Coullet was a clear db error. dysts has almost no truly regular flows (Torus; a few weakly chaotic/slow-fast ones are NOT relabelled regular).
- Regular stratum (constructed, measured exponent, |lam|*period < 0.05): van der Pol (2 stiffness), FitzHugh-Nagumo, Lotka-Volterra (borderline 0.049), coupled oscillators, Lorenz rho=160, Rossler a=0.1, 0.15, each with 5% and 20% observation noise. Split by family: test = vdp, lorenz rho160, coupled osc; val = FHN; pretrain = LV, Rossler periodic. Brusselator excluded (measured lam*period 3.5, almost certainly a transient from starting at the unstable fixed point; not re-run yet). Lorenz rho=100 not regular (0.11).
- Real stratum (test only, never pretrained): ETTh1, ETTh2, ETTm1, ETTm2 (HUFL, MUFL, OT), NYC taxi, machine temperature. Single trajectories, few non-overlapping windows (ETTh/taxi only 2-4 test windows); no chaos label; dataset-level only. ETTh1/ETTm1 and ETTh2/ETTm2 are the same sources at two resolutions. Possible pretraining contamination for any pretrained baseline (unverified). Electricity, Traffic, Weather, ECG not reachable from the sandbox.

## Method (v3-lite corrector, deliberately minimal)
Same EDM denoiser, orthonormal DCT, history-conditioned, probability-flow ODE per 128-step chunk. Changes: channel independent (D=1; any D works), no system embedding, pooled prior std (no per-system knowledge), 12000 steps, NOT tuned for size/steps. Two variants run: chaotic-only pretraining and mixed (chaotic + regular pretrain systems).
Known capability restriction: cannot use cross-channel coupling (confirm7/8 correctors saw all 3 channels).

## Fairness
Equal tuning budget only where a knob exists: sigma0 grid (4 v1 + 6 v2 = 10 evaluations) vs kNN key_len grid (10 evaluations), same validation systems (val systems, D=3, level 3), same score3. parrot (E=48) and AR(24) use fixed defaults. Corrector variant (v1 vs v2) chosen by validation score3. Judge (one-step kNN for dc_abs) fitted on other trajectories of the held-out system, never visible to arms.

## Pre-stated rules (readout9.py)
Unit = held-out system x level. Primary metric kl_rg (lower better). System win/loss vs a baseline: paired z over series > 2 in either direction, else tie. Validity gate: system counts for a metric only if IAAFT and AR surrogates of the real tail are >= 3x the real-vs-real floor. Aggregate per stratum: win/loss/tie, exact sign test, median log ratio with bootstrap CI over systems.
- GO: V beats panda AND best context-only AND knn_cw AND knn_md (>=60% of decided valid chaotic systems, sign p<0.05, CI of median log ratio > 0) AND regular do-no-harm (losses vs panda <= 25% of valid regular systems).
- PARTIAL: beats panda and best context-only, not the kNNs.
- NO-GO: otherwise.
Secondary metrics (psd_hel2, w1, dc_abs) are reported for direction agreement; MSE is a caution, not a decision metric.
Kill criteria carried over: parrot/kNN >= V in every evaluable regime; zero-shot fails vs context-only baselines.

## Intuition outputs (not decisions)
Spearman of per-system log ratio vs novelty, chunk_lyap, D, lam (bootstrap CI over systems); within-system difficulty slope (levels 1,3,9); D1-D3 no-training diagnostics (diag9.py) on up to 6 held-out systems: chunk std ratio vs teacher-forced gain rho^k, late-chunk DCT band energy (bands 4-7 unmodelled by the network), nearest-training-chunk distance ratio (copy-like << 1).

## Confounds and what would not be settled
- Corrector is unoptimised; a loss does not rule out an optimised version (losses weak, wins informative).
- Regime confounded with system identity; the sweep separates difficulty from identity only within systems.
- Channel independence may cost the corrector exactly where coupling matters.
- Chunk-boundary, finite-memory (H=32), and closed-loop invariant-measure issues unaddressed.
- Real-data results are a sanity check with very few windows.
- Panda path not yet run: all stub numbers are placeholders. D=4 and D=6 systems depend on Panda accepting those channel counts (to verify in the probe).
- Why the earlier difficulty sweep process died twice is unknown (restarted by watchdog).

## Files
confirm9.ipynb (11 cells), c9_code.zip, c9_data.zip (frozen pool, 225 MB), confirm9.py, readout9.py, diag9.py; builders pool.py, pool_select.py, lyap_direct.py, nc_pool.py.
