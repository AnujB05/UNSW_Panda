# LS27 pre-registration (before any LS27 number), 2026-11-29
Goal (user): keep the decision-useful form of the projection (peak-magnitude benefit) and make the distributional gain translate into decisions. Same forecasts/windows/decisions as LS25-26 (FB v1 tail; dev-reused, not confirmatory).

## Part A: mechanism check (diagnostic, no pass/fail)
For each window: tail level m(z)=mean of z over steps 385-768 in context-sd units (context mean = 0). Report mean |m| of truth, base F, projection C; Spearman across windows between |m(truth)| and the storage-range S error of F and of C; share of S variance explained by |m|. Hypothesis H-level: the projection removes the level shift (m(C) closer to 0 than m(F)), which drives the storage-range understatement.

## Part B: variants (all built from the deployed mix 0.6F + 0.4 projection variant)
V0 = deployed projection P. V1 level-preserving: P1 = P - mean(P) + mean(F) per window. V2 low-band-preserving: FFT of tail (384 steps); components with index <= 3 (periods >= 128 steps, incl. DC) taken from F, the rest from P. No other variants will be tried.
Selection on DEV datasets (ETTh1, ETTh2, weather) only; evaluation once on electricity, traffic, solar.

## Requirements for a variant to be adopted (all must hold on the dev datasets for selection, then are reported on the primary)
R1 distributional gain kept: Q (vs A, as LS26) <= Q(V0) + 0.05.
R2 decision-useful form kept: peak-capacity cost reduction vs A (cu=5) >= (reduction of V0) - 0.05.
R3 scenario use: storage-range W1 vs truth <= W1 of A (not worse than the unmodified forecast) AND lower than V0.
R4 reserve (r=0.5, cu=5): cost no worse than A by more than 2%.
Selection: among V1, V2 the variant meeting R1-R4 on the dev datasets with the largest dev W1 reduction vs V0; if none meets all, none is adopted and the negative result stands. Primary result is reported against the same four requirements plus the pre-registered LS25 contrast vs variance-matched D (peak, reserve) as secondary.
Cluster bootstrap over series for CIs. No change to the variants, cutoffs or requirements after seeing results; deviations listed.
