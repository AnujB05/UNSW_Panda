# Literature check on how to measure "usefulness" of the corrector (2026-11-29)

Source: Perplexity fact-check of 8 claims (pasted by Anuj), then our own verification of the references it marked "unverified recall".

## Verified by us (we opened the page)
- Scheuerer & Hamill (2015), Variogram-based proper scoring rules for probabilistic forecasts of multivariate quantities, Monthly Weather Review 143(4):1321-1334. Abstract: the energy score has limited ability to detect incorrectly specified correlations; variogram-based rules are proper and more discriminating for correlation structure. The retrieved page does not say "not strictly proper" (Perplexity's wording is unconfirmed).
- Pinson & Tastu (2013), Discrimination ability of the energy score, DTU Compute Technical Report 2013-15. Finding: for Gaussian processes the energy score worsens by only about 4-7% (bivariate) and under about 15% in higher dimension when correlation is misspecified; may hardly discriminate interdependence structures.
- From Perplexity's own retrieval: Gneiting & Raftery (2007) JASA 102(477) (proper scoring rules); Murphy (1993) Weather & Forecasting 8 (consistency / quality / value); Elmachtoub & Grigas (2022) Management Science 68(1) (SPO, regret evaluation, built for linear objectives).

## Existence confirmed only (titles found, content not opened)
Richardson (2000) QJRMS, skill and relative economic value of the ECMWF EPS; Jordan, Krueger & Lerch (2019) J. Stat. Softw. 90(12), scoringRules; Birge (1982) Math. Programming, value of the stochastic solution (doi 10.1007/bf01585113); Tang & Khalil, PyEPO (arXiv 2206.14234).

## Still unverified (Perplexity recall only)
Monotone value-in-quality for calibrated probabilistic forecasts in the cost-loss problem (Richardson 2000, Wilks 2001); Katz & Murphy (1997) book; Murphy (1988) / Schaefli & Gupta (2007) climatology benchmarks; GEFCom / Hong et al. baselines; TimeGAN, Jordon et al., Ni et al. metrics; Schaake shuffle / ensemble copula coupling decision-level evidence; ramp-forecast smoothing literature (NOT FOUND by Perplexity).

## Errors / gaps in the Perplexity answer
- The promised summary table (a) is missing.
- "The tail rescale uses context statistics, which can leak scale information" is wrong as a leakage claim: context statistics are available at forecast time. The valid concern is dependence from overlapping windows and arbitrary cost ratios.
- It found no decision-level evidence that statistic-matching post-processing improves decisions (claim 7, NOT FOUND): open, not confirmed either way.

## What it changes for us
1. Q (PSD / Wasserstein distance) is not a proper score of a predictive distribution; use CRPS (per step), energy score and variogram score on K-scenario ensembles. A deterministic forecast has CRPS = MAE, so one proper score covers both "MAE no harm" and "distributional gain".
2. Report decision value across a range of cost ratios (not only 5:1); skill relative to a climatological/context-quantile baseline.
3. Use non-overlapping origins or block bootstrap / Diebold-Mariano-type tests; our 8 overlapping windows per series are dependent.
4. VSS and regret are the standard value measures for optimisation decisions; our one-number statistics are not those.
