# Design-choice audit + robust-normalisation check (2026-11-30)

## A. Evidence status of design choices (frozen v1.1)
- Translation equivariance (features x-last): mathematical property, f(x+c)=f(x)+c; information about the level is NOT lost because the context is z-normalised (mean 0 => last = -mean(x-last)).
- Residual form last+ridge+transformer residual, zero-init output: standard design; project evidence (Ridge-only controls, 2026-11-26): net adds ~1-2% over ridge on ETT (medium), matters more on weather (low on why).
- Rollout-aware training: tested and NOT needed (high confidence, Ridge-only findings). Part I report still describes it as a design element -> reframe before submission.
- Net size (d=96, 3 layers, patch 16, 248k params), ridge alpha grid, hand-set periods {24,96,144}, exponent 2 in inverse-squared weights: conventions; no ablation found in project docs.
- tau=0.2644: median of disagreement d over ETTh1, ETTh2, weather (dev) by construction; not optimised for any outcome.
- Mix a=0.4: V1 MAE cost vs seasonal +1.6/+4.2/+6.5% at a=0.2/0.4/0.6 (LS30 S5): a trades realism against MAE; 0.4 is a preset compromise, V1 itself was chosen post hoc.
- Normalisation by context stats: no leakage; see B.

## B. Evaluation-convention check (Beijing + Melbourne; models unchanged, scoring re-expressed)
Z = as in LS29 (z-norm by context, truth clipped at +-8); Zu = z-norm, truth unclipped; R = robust (median, 1.4826*MAD with guard s>=0.1*sd) units, truth unclipped. Relative cost reduction of V1 vs F (+ = V1 better), series-bootstrap CI.
T1 bei Z .340 Zu .305 R .246 | mel .356 .325 .337
T2 bei -.036 -.036 -.034 | mel -.038 -.038 -.036
T3 bei .054 .054 .027 | mel .116 .117 .059
T4 bei .190 .074[-.186,.207] .074 | mel .344 .344 .344
T5 bei .370 .345 .274 | mel .317 .297 .307
T6 bei .374 .343 .278 | mel .374 .343 .355
MAE bei -.036 -.036 -.041 | mel -.090 -.090 -.093
Spread ratio std(F)/std(truth tail): bei .247->V1 .525; mel .703->.799, identical in all three conventions (affine invariance).
Z reproduces LS29 (T1 Beijing .340); T4 Zu = R (affine invariance), as implementation check.
Clip: Beijing 13.75% of windows have >=1 future step beyond 8 context-sd (0.13% of steps); Melbourne 6.25% (0.011%). MAD guard hit: Beijing 4.4%, Melbourne 0%.
Reading: signs of all six tasks and MAE unchanged in both datasets; T3 halves under robust units (level term); Beijing T1/T5/T6 shrink ~25-30%, Melbourne ~unchanged; Beijing T4 gain depends on the clip (+19% -> +7%, CI spans 0). Limits: input normalisation to the models NOT changed (needs retraining/re-inference), two datasets already seen, guard 0.1*sd arbitrary, diagnostic not pre-registered thresholds.
Files: /home/claude/ls32chk/robust_check.py, robust_out.txt, robust_rows.csv; flowchart fig/design.mmd, design.png.

## C. Drop-one-member check on FB (2026-11-30; 8 datasets: 6 dev reused + Beijing/Melbourne seen; tail MAE steps 385-768, point estimates, CIs not reported; effects <=3% = noise by our rule)
Mean normalised backtest weights per member are near-uniform (0.16-0.40): panda .16-.27, ridge .19-.27, seas .23-.40, net .23-.27; fallback-to-seasonal rate 0.23-0.66.
Subset vs full 4-member FB (+ = subset worse), mean over datasets: -net +1.0% (range -1.8..+3.6); -panda -0.1% (solar +12.3%); -ridge +0.2%; seas+ridge -0.3%; seas+net -1.3%; blend without seasonal +14.5% (solar +64%, electricity +17%, Melbourne +20%); seasonal mean ALONE -2.1% (i.e. better than the 4-member FB on average; worse on ETTh1 +4.3%, better on electricity -5.1%, solar -11.9%, Melbourne -7.0%).
Reading: no single non-seasonal member is individually needed; the whole non-seasonal stack adds ~0 over the seasonal mean on average (medium confidence; tau was tuned for 4 members; backtest weights noisy; datasets reused).
Published-corrector note: UEC on a seasonal base +0.2% vs base; best accuracy gain over seasonal anywhere in project ~2% (L1 stack). Long-horizon conditional mean tends to the (seasonal) climatological mean for mixing processes, so MAE gains over it are expected to be small beyond the predictability horizon.
