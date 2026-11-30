---
name: overview
description: Panda vs Chronos practicum — purpose, people, state of the mechanism hunt and corrector arc (memory snapshot as of 28 Nov 2026; see HANDOFF.md for LS29–LS32 updates)
aliases: [Panda vs Chronos, UNSW practicum, Taste of Research]
---
## Purpose & context
- Anuj is a BTech student at IISc Bengaluru completing a UNSW Global Taste of Research Summer Practicum
- Prof. Flora Salim (UNSW) is academic lead; postdoc Toan Nguyen is day-to-day supervisor
- Project benchmarks and mechanistically investigates Panda (GilpinLab/panda, 21M-param PatchTST-based transformer pretrained on synthetic chaotic ODEs) against Chronos (amazon/chronos-t5-small, 20M-param T5-based, real-world data), on standard benchmarks and chaotic systems
- Central puzzle: Panda has a robust advantage over Chronos on Weather and non-chaotic Burgers (nu=1.0), but five mechanistic tests (channel attention, Koopman lift/eDMD, temporal attention, resolution dependence, distributional similarity) returned null/inconclusive
- Project values: strict pre-registration, append-only LaTeX log, explicit OBS/PAT/HYP/SPEC/EST labels, honest retraction, separation of observation from interpretation

## Flow-matching / exposure-bias arc (~Aug 2026)
- Pre-registered Chronos-comparison rollout benchmark (v3, n=8, published ckpt, 4 systems): DO NOT PURSUE (only 1/4 significant)
- Oracle-vs-autoregressive headroom test: significant compounding exposure bias in all 4 systems (p=0.0078) — PROCEED
- Flow-matching correction model (LOO CV over 8 trajectories): learnable structure on Lorenz, consistent failure on Rossler
- Correlation dimension said correction worsened attractor fidelity; KL (D_stsp) and weighted energy error said it improved in 3–4 systems; given estimator fragility, KL/energy judged more trustworthy
- Toan raised a predictor-corrector framework; lit check found TSDiff and CGFM adjacent; defensible novelty = real-data-trained, predictor-blind corrector for chaotic multi-step rollout
- Toan approved; believes A*-venue paper possible; shared Overleaf with Toan, Du, Flora
- Papers Toan asked Anuj to present: Self Forcing (2506.08009), ChaosNexus (2509.21802), Scheduled Sampling for Transformers (1906.07651), Neural CDEs as Correctors (2512.12116), UEC-STD (OpenReview vff4htYMrO), delta-Adapter (2601.20280), CGFM (2507.07192)

## Mechanism-hunting arc (through ~July 2026)
- A1 Koopman ablation (100k campaign): pre-registered gate FAILED; exploratory: ablation beats baseline on chaotic ODEs, baseline beats ablation on Burgers nu=1.0, ablation beats baseline on Harmonic — unexplained
- A3 (eDMD residual + Jacobian sensitivity) REJECTED the Koopman-linearization account
- A2a temporal-attention probes: running on Kaggle at last known state
- G1: Panda preserves rollout attractor dimension 2.2–8.5x better than Chronos
- Checkpoint confound resolved: all published-ckpt comparisons use GilpinLab/panda only

## Retractions on record
- Sensor heterogeneity bottleneck (83% -> ~4% at n=20); Harmonic oscillator advantage (explicit-Euler amplitude growth); Double-pendulum results (wrong Euler-Lagrange equations, since corrected)

## Direction / decisions
- Nov 2026: Toan's broader push — review correctors literature, then non-chaotic, probabilistic and generative forecasters; Anuj's aim: a method whose rollouts beat existing approaches on any time series (chaotic as first test bed); ~2 months remained as of 16 Nov 2026
- 25 Nov 2026: zero-shot across systems judged implausible; plan = per-type specialist correctors + router (oracle first), long rollouts expected to be where wins appear; stopped the broad v3 suite for a targeted ETT + weather long-rollout run
- 29 Nov 2026: paper claim = method beats existing correctors on almost all metrics, same architecture trained per dataset/family, no newly invented "frontier" definition; focus on base-agnostic distribution-realism corrector; wants proof distributional correctness is a real pain point (ChatGPT research prompt for use cases)
