# V3N: surrogate-started corrector (findings), 2026-11-19 (revised after literature re-audit)

Design: skeleton = common-phase multichannel IAAFT of the real context (iaaft_ctx). The v2 corrector (unchanged weights, channel-independent) is applied to each surrogate chunk (x_init = surrogate chunk + noise sigma0, history from corrected trajectory), sigma0 in {0.1, 0.25, 0.5, 1, 2}. Two views: full (all channels, 10 dev systems, D=3 except CellCycle D=6) and ch0 (first channel only, D=1). Tail metrics, medians over systems, one seed, no CIs. Panda is not used (the base is the surrogate).

## Observed (full view; iaaft -> s0.1 / s0.25 / s0.5 / s1 / s2)
- kl_rg 0.875 -> 0.876 / 0.970 / 1.159 / 1.421 / 1.795
- xc_err 0.077 -> 0.076 / 0.079 / 0.087 / 0.120 / 0.177
- sig_mmd 0.072 -> 0.079 / 0.087 / 0.116 / 0.169 / 0.273
- dc_abs 5.672 -> 5.664 / 5.693 / 5.806 / 6.018 / 6.353 (0/10 systems improve by >= 0.5 nats at any sigma0)
- irrev 0.746 -> 0.746 / 0.747 / 0.720 / 0.699 / 0.699 (2/10 systems >= 10% better)
- dc_signed equals dc_abs everywhere: every arm is ROUGHER (larger one-step error) than the real tail, never smoother.
- Sanity check passes (s0.1 within 1% of iaaft on kl_rg). Bouali2 is the one system where kl_rg improves with sigma0 (2.05 -> 1.70 at s1), in both views.
- ch0 view: same pattern (kl_rg 0.699 -> 0.715 / 0.828 / 1.175 / 1.565 / 1.847; dc_abs 5.69 -> 5.77 ... 6.55). irrev 0.560 -> 0.490 at s0.1 then flat (13%, one seed). sig_mmd is about 0 for D=1 (no resolution there).

## Pre-stated reading
'survives' (kl <= 1.15x and xc <= 1.5x) holds only for sigma0 <= 0.25, where the corrector is close to the identity. 'adds' (dc lower by >= 0.5 nats on >= 7/10 AND sig_mmd or irrev lower by >= 10% on >= 7/10) fails at every sigma0. Per the pre-stated rule: the learned part adds nothing on top of the IAAFT skeleton AT THIS CONFIGURATION (dev, one seed). See the audit below: the configuration is handicapped in two ways that this test could not separate from "the learned part has nothing to add".

## Inferred (confidence)
- Moving sigma0 up interpolates monotonically from the skeleton towards the v2 corrector with no gain on any validity-passing metric. MEDIUM-HIGH for "no gain at sigma0 >= 0.1 with this network".
- CORRECTION to the V3M plan: the D=1 view shows the corrector does not beat IAAFT where cross-channel structure is absent either, so a multichannel corrector is NOT supported as a route to BEATING IAAFT, only to matching it. MEDIUM-HIGH.
- REVISED (was "high-band blindness: LOW support"): the earlier low-pass check (zero bands >= 64 of v2 output, dc 6.97 -> 6.94) only shows that INCOHERENT high-band noise is not what drives dc. It does not test whether a COHERENT high band is missing. [CODE] the network sees only the first 64 of 128 DCT coefficients; for k >= 64 the denoiser is the Gaussian skip path only, so the corrector cannot impose phase-coherent structure there (v2 refills it with independent Gaussian noise at pooled variance, per the mechanism-map v2 note). On an IAAFT surrogate the high band is already random-phase, so V3N could not show an effect even if the network were capable. Status: UNTESTED, not rejected. Test: band-oracle diagnostic (low band from arm X + high band from the real chunk, and the reverse; compute dc).
- Hypothesis (untested): dc measures staying on the attractor's thin manifold in a 6-step state space; needs an in-context model of the system's flow. LOW-MEDIUM.

## Literature audit (2026-11-19, after reading NG-RC in full) - items that bear on earlier cells
1. PDE-Refiner (read in full sections, doc: Rollout-mechanism-map-v2): refinement works at VERY LOW noise down to a sigma_min set by the data spectrum; standard cosine schedule ~ MSE baseline. Our training noise is lognormal(-1, 1.4) (median 0.37; about 7.6% of samples < 0.05 and about 0.5% < 0.01), and V3N swept sigma0 >= 0.1 only. The low-noise regime where such methods act is therefore both under-trained and un-swept. My statement that dc does not move even at 0.1 does not license skipping it.
2. PDE-Refiner: more history input can worsen rollout (second-order-difference trap). Our H=32 was never ablated (the mechanism-map step 2 ablation list: H in {0,2,8,32}, M in {32,64,128}) .
3. Thermalizer: corrects only when drift is detected (~140 of 10,000 steps); ours corrects every chunk. No selectivity cell exists for the V3 family.
4. NG-RC (Gauthier 2021): ~40 samples per Lyapunov time needed; dt matters for what a local-flow fit can do. dc_abs (kNN one-step judge) has never been stratified by samples per Lyapunov time (1/(lam*dt)); the registry has dt and lam, so this is a free covariate check.
5. Parroting paper: parroting is a published strong baseline and 'orthogonal capabilities' are the authors' own recommendation; our novelty gate (copy >= 0.5) excluded parrot post hoc (disclosed). A reviewer may still ask for 'beats parrot' where parrot is valid.
6. DynaMix: D_stsp binned KL and 10,000-step rollouts are not comparable to our kl_rg; its 34 training systems may overlap our DEV systems (only 10 of our 29 test systems are known to be in its TEST list). Any DynaMix run on dev would be contaminated in its favour; use only the 10 clean test systems and a shared estimator.
7. Reading coverage (honest): DynaMix, RATD, TimesFM-ICF, NG-RC read in full text (figures only partly); Panda, parroting, Thermalizer, PDE-Refiner, DySLIM, MPNN, TimesFM, GenCast read in rollout-relevant sections; Mikhaeil, Jiang, Sundial, Timer-XL, KAFFEE only by targeted grep; appendices and proofs mostly unread. The first literature pass (fetch summaries) had two factual errors, already corrected in the v2 literature doc.

## Open / next
- Cheap, no training: (a) V3N with sigma0 in {0.005, 0.01, 0.02, 0.05}; (b) band-oracle diagnostic; (c) dc_abs vs samples per Lyapunov time over existing results.
- Then: in-context dynamics baselines (cell V3O v2, NG-RC), H and M ablations, retraining with a low-noise-heavy schedule if (a) shows any movement, Thermalizer-style gate.
- Evidence ledger for the framing decision (diagnostic vs method) to share with Prof. Salim.
- Non-chaotic path still has no real-data split or baselines.
