# D4: time-domain denoisers (no DCT) - pre-registration, written 2026-11-27 BEFORE any number

Context: D1-D3 (DCT-domain MLP, EDM preconditioning) do not pass DN2-DN4; D3-DATA and D3-ANCHOR failed (D3b_A marg 0.877 vs D1_A 0.875; D3 k=1 0.853-0.867); continuity was fixed by data but chunk marginal distance/MAE of noise-start samples were not (see D3-findings-2026-11-26). User request: try without DCT.
Question: is the DCT basis, or the MLP architecture, a bottleneck for generating on-attractor chunks? Two separate arms so basis and architecture are not confounded:
- T-MLP: the same MLP/FiLM network as D3 (hidden 384, 3 blocks) but operating on the chunk in the TIME domain (identity transform; EDM preconditioning with a per-step prior std instead of a per-coefficient one). Isolates the basis.
- T-Trans: patch transformer in the time domain (16-step patches; 4 context-history tokens from the last 64 steps + 8 chunk tokens carrying [noisy chunk patch, known-prefix patch, prefix-mask patch]; d=96, 3 layers, 4 heads, pre-norm, sigma embedding added to all tokens; zero-initialised output; ~0.3M parameters, the size of the regression nets used earlier). Isolates architecture (it differs from T-MLP in the network, not in the basis).
Everything else identical to D3: 36000 real chunks with true past, known prefix k in {1,16,32,64} with truth+noise (std U(0,0.3)) in prefixed nets, inpainting sampler, EDM loss weighting, noise ~exp(-1+1.4N), same sampler settings (A: sigma 6->0.02, 8 Heun steps; A0: start at B + 1.0 noise, 6 steps), same early-stopping rule (sigma-binned held-out loss, 8 x 250-step patience, min 1000, max 12000 steps).
Nets per architecture: no-prefix ("b", comparable to D3b) and prefixed (comparable to D3). Seed 0 only in this exploratory round (earlier seeds agreed to 1-2%); seed 1 only if something works.
Evaluation: teacher-forced chunk quality (as dn2/dn3; chunks 3-6; no-prefix nets: roles A, A0; prefixed: A and A0 with k=1,32,64) and 768-step rollout (4 rollouts; prefixed nets only: A k=1, A0 k=32) against B, residual bootstrap, hand-off_B.

## Pre-stated readings
- TD-BASIS: T-MLP no-prefix role A marg <= 0.7 x DCT D3b_A (seed 0: 0.877, i.e. <= 0.61) -> the DCT basis was limiting.
- TD-ARCH: T-Trans no-prefix role A marg <= 0.7 x T-MLP no-prefix role A marg -> architecture was limiting. (Also reported against D3b_A.)
- Sanity: MAE of noise-start samples with true past <= 1.0 (a random same-system chunk is 1.0) for any arm claimed to generate on-attractor chunks.
- Rollout pass: DN2 (psd and marg <= 0.8 x B, spread in [0.6,1.6]) + DN3 (MAE <= 1.03 x B h96/h192, <= 1.10 x B h720) + DN4 (beats bootstrap and hand-off_B on psd or marg at equal-or-better h96/h192 MAE), as in the earlier pre-registration.
- If neither TD-BASIS nor TD-ARCH: representation and (these two) architectures are not the limit; leading candidates become the chunk formulation and the training objective.
Priors stated now (guesses): TD-BASIS 15%; TD-ARCH 20%; any rollout pass 5%.

## Alternatives / caveats
- In the time domain the diagonal Gaussian prior (and so the EDM skip path) is much poorer than in DCT (steps are strongly correlated), so T-MLP may be worse for reasons unrelated to the "limit" of the basis idea; a worse T-MLP does not show the DCT basis is right.
- The white-noise schedule in time domain corrupts high frequencies first (smooth chaotic signals have little HF energy); this is a different noise geometry from DCT-domain noise, so basis and noise geometry are changed together.
- D1-D3 nets already fit the training data (train loss << held-out), so capacity to fit is not the question; generalisation is. A larger or more flexible net could overfit as well.
- One seed; one B; 42 systems/504 windows; chunk-level psd unreliable and not used for the readings.
