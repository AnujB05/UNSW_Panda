\documentclass[10pt,a4paper]{article}
\usepackage[margin=1.75cm,top=1.5cm,bottom=1.5cm]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{microtype}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,array,tabularx}
\usepackage{graphicx}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,fit,calc}
\usepackage[numbers,sort&compress]{natbib}
\usepackage[hidelinks]{hyperref}
\usepackage{enumitem}
\usepackage[font=footnotesize,labelfont=bf,skip=2pt]{caption}
\setlist{nosep,leftmargin=1.2em}
\setlength{\parskip}{2pt}
\setlength{\parindent}{0pt}
\setlength{\bibsep}{1pt}
\usepackage{titlesec}
\titleformat{\section}{\large\bfseries}{\thesection}{.5em}{}
\titleformat{\subsection}{\normalsize\bfseries}{\thesubsection}{.5em}{}
\titlespacing*{\section}{0pt}{5pt}{2pt}
\titlespacing*{\subsection}{0pt}{3pt}{1pt}
\newcommand{\ci}{c_{\text{ctx}}}
\newcommand{\sg}{\mathrm{sg}}
\newcommand{\E}{\mathbb{E}}
\newcommand{\last}{x_{\text{last}}}
\begin{document}
\fontsize{11}{13.4}\selectfont

\begin{center}
{\Large\bfseries Reliable Long-Horizon Forecasting with Pretrained Forecasters: Type-Specific Rollout-Trained Correction, Routing and Denoising}\\[5pt]
ISP-I \quad Anuj Bhadbhade \quad 23904\\
Supervisors -- Prof.\ Chiranjib Bhattacharyya (IISc) and Prof.\ Flora Salim (UNSW)
\end{center}

\section{Introduction}
Pretrained forecasters such as Chronos \cite{ansari2024chronos}, TimesFM \cite{das2024timesfm} and \emph{Panda} \cite{lai2026panda} are used zero-shot, but each has a finite prediction horizon; longer forecasts are made by feeding predictions back as context (\emph{chaining}), which lets errors compound. Long horizons matter, e.g.\ for weather services \cite{bauer2015nwp,lam2023graphcast} and power planning \cite{hong2016load}. \textbf{Question:} can a pretrained forecaster's long rollouts be made reliable on real series, and if not, why? \textbf{Method:} a small net trained on its own rollouts, one per series type, chosen by a router and followed by a light denoising refiner.

\textbf{The story so far.} (1) Chained Panda is beaten by a seasonal average at long horizons. (2) A net trained on its own rollouts closes the gap, cutting Panda's error by about 13\%. (3) The net does not yet gain from Panda's forecast, which isolates the training objective as the source of the improvement; whether the base forecaster adds value, e.g.\ on chaotic data where Panda is strong, is the next question. (4) Per-type nets help slightly and wrong-type nets do not, which motivates a router; forecasts stay too smooth, which motivates the refiner. Router, refiner, chaotic data and a second forecaster are the next steps (Section~\ref{sec:road}).

\section{Background}
\begin{itemize}
\item \textbf{Foundation forecasters.} Chronos and TimesFM are trained on broad real-world corpora. Panda \cite{lai2026panda} treats patches as delay vectors (cf.\ Takens \cite{takens1981}), applies a fixed random polynomial/Fourier lift (cf.\ eDMD \cite{williams2015edmd}) and uses temporal and channel attention (cf.\ PatchTST \cite{nie2023patchtst}); it forecasts unseen chaotic systems zero-shot \cite{zhang2025zeroshot,gilpin2021chaos}.
\item \textbf{Simple baselines are strong.} Simple linear models match or beat Transformer forecasters on long-horizon benchmarks such as ETT and weather \cite{zeng2023dlinear}.
\item \textbf{Compounding error.} Models trained on clean inputs drift when fed their own outputs; remedies include scheduled sampling \cite{bengio2015scheduled}, DAgger \cite{ross2011dagger} and multi-step training \cite{venkatraman2015multistep}. Iterative refinement improves long neural-PDE rollouts \cite{lippe2023pderefiner}.
\item \textbf{Distribution vs.\ point error.} Surrogates such as IAAFT \cite{schreiber1996iaaft,theiler1992surrogate} preserve the empirical marginal exactly and match the power spectrum approximately, but are poor pointwise forecasts; regression gives low MAE but over-smooth forecasts.
\item \textbf{Regime conditioning.} Prototype-based conditioning (ProCTI \cite{rashid2026procti}, a preprint on imputation) is related motivation for conditioning on a series' regime; we use it only as inspiration for routing.
\end{itemize}

\section{The gap: chained Panda loses to a seasonal average}
\textbf{Why Panda on non-chaotic series?} Panda's premise is that dynamics learned from chaotic systems transfer to unseen series, and real data test that premise; ETT and weather are the standard long-horizon benchmarks \cite{zhou2021informer,wu2021autoformer}. Atmospheric dynamics can exhibit deterministic chaos, as illustrated by Lorenz \cite{lorenz1963}, and seasonal series are dynamics plus a periodic drive. A failure is informative: it shows what chaos pretraining does not provide. We do not claim Panda should win; we ask how much a small correction recovers.

\textbf{Setup.} ETTh1/h2, ETTm1/m2 (28 series) and weather (21 series); context 512, rollout 768 steps = 6 chained chunks of 128; 8 windows per series from a held-out segment; MAE in context-sd units; 95\% CIs by bootstrap over series. Our \emph{seasonal mean} baseline averages the last 3 periods (periods 24/96/144 are given to it); it is our implementation of the seasonal benchmarks in \cite{hyndman2021fpp3}.

\begin{figure}[htbp]
\centering\includegraphics[width=\linewidth]{fig_gap.pdf}
\caption{Long-rollout MAE (mean over series). Panda is worse than the seasonal mean at all horizons on ETT and at $h{\ge}336$ on weather. On weather, hold-last-value also beats Panda up to $h{=}336$.}\label{fig:gap}
\end{figure}

\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{4pt}
\caption{Per-dataset MAE (context-sd units, mean over series; \textbf{bold} = lower) of chained Panda and the seasonal mean. Last column: Panda's excess MAE over the seasonal mean at $h{=}720$. ETTh2 is within about 1\% (comparable to the $\approx$0.6\% process-to-process variation of Panda).}\label{tab:ds}
\begin{tabular}{@{}l cc cc cc c@{}}
\toprule
 & \multicolumn{2}{c}{$h{=}96$} & \multicolumn{2}{c}{$h{=}336$} & \multicolumn{2}{c}{$h{=}720$} & \\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}
Dataset & Panda & seas.\ mean & Panda & seas.\ mean & Panda & seas.\ mean & excess\\
\midrule
ETTh1 & 0.690 & \textbf{0.616} & 0.775 & \textbf{0.706} & 0.862 & \textbf{0.763} & +13.0\% \\
ETTh2 & 0.862 & \textbf{0.829} & 1.002 & \textbf{0.997} & 1.163 & \textbf{1.150} & +1.2\% \\
ETTm1 & 0.718 & \textbf{0.673} & 0.815 & \textbf{0.733} & 0.906 & \textbf{0.788} & +15.0\% \\
ETTm2 & 0.691 & \textbf{0.665} & 0.811 & \textbf{0.761} & 0.996 & \textbf{0.944} & +5.5\% \\
weather & \textbf{0.816} & 1.039 & 1.146 & \textbf{1.119} & 1.250 & \textbf{1.181} & +5.9\% \\
\bottomrule
\end{tabular}
\end{table}

\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{4pt}
\caption{Per-dataset MAE (context-sd units, mean over series; \textbf{bold} = lower) of chained Panda and the seasonal mean. Last column: Panda's excess MAE over the seasonal mean at $h{=}720$. ETTh2 is within about 1\% (comparable to the $\approx$0.6\% process-to-process variation of Panda).}\label{tab:ds}
\begin{tabular}{@{}l cc cc cc c@{}}
\toprule
 & \multicolumn{2}{c}{$h{=}96$} & \multicolumn{2}{c}{$h{=}336$} & \multicolumn{2}{c}{$h{=}720$} & \\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}
Dataset & Panda & seas.\ mean & Panda & seas.\ mean & Panda & seas.\ mean & excess\\
\midrule
ETTh1 & 0.690 & \textbf{0.616} & 0.775 & \textbf{0.706} & 0.862 & \textbf{0.763} & +13.0\% \\
ETTh2 & 0.862 & \textbf{0.829} & 1.002 & \textbf{0.997} & 1.163 & \textbf{1.150} & +1.2\% \\
ETTm1 & 0.718 & \textbf{0.673} & 0.815 & \textbf{0.733} & 0.906 & \textbf{0.788} & +15.0\% \\
ETTm2 & 0.691 & \textbf{0.665} & 0.811 & \textbf{0.761} & 0.996 & \textbf{0.944} & +5.5\% \\
weather & \textbf{0.816} & 1.039 & 1.146 & \textbf{1.119} & 1.250 & \textbf{1.181} & +5.9\% \\
\bottomrule
\end{tabular}
\end{table}

\textbf{Finding 0.} Seasonal-mean MAE / Panda MAE: ETT $0.92$ [0.88, 0.96] at $h{=}336$, $0.91$ [0.87, 0.95] at 720; weather $0.90$ [0.82, 0.99], $0.86$ [0.76, 0.96]. Panda wins only at short weather horizons. \textbf{Possible causes} (not yet separated): no seasonality in the pretraining data; compounding of chained errors; the baseline is given the period. This motivates asking which of these a training change can fix.

\section{Method}
\textbf{Idea.} Keep the base forecaster, add a small per-type net trained to be accurate \emph{when chained}, route each series to the right net, and refine the output. Figure~\ref{fig:pipe} shows the pipeline; M1--M5 detail each part.

\begin{figure}[htbp]
\centering
\begin{tikzpicture}[font=\scriptsize,node distance=5mm and 7mm,
 b/.style={draw,rounded corners=1.5pt,minimum height=7mm,align=center,inner sep=2pt,fill=gray!8},
 d/.style={b,dashed,fill=white},a/.style={-{Stealth[length=1.6mm]},thick}]
 \node[b](ctx){context $c$\\(512 steps)};
 \node[b,right=of ctx](rt){router\\(oracle $\to$\\runtime classifier)};
 \node[b,right=of rt](sp){type specialist\\corrector $r_\tau$\\(0.25M params)};
 \node[b,above=3mm of sp](F){base forecaster $F$\\(Panda)};
 \node[b,right=of sp](ro){chain $K$ chunks\\of $H{=}128$\\own preds fed back};
 \node[b,right=of ro](dn){denoising stage\\(refiner)};
 \node[b,right=of dn](out){768-step\\forecast};
 \draw[a](ctx)--(rt);\draw[a](rt)--(sp);\draw[a](F)--(sp);\draw[a](sp)--(ro);\draw[a](ro)--(dn);\draw[a](dn)--(out);
 \draw[a](ro.south)--++(0,-4mm)-|(sp.south) node[pos=.25,below]{contexts $\hat c_k$};
 \draw[a](ctx.north)|-(F.west);
\end{tikzpicture}
\caption{Pipeline. The router picks a type-specific net; the net (optionally given Panda's forecast) is rolled out chunk by chunk, each chunk is refined, and the refined chunk is fed back as context.}\label{fig:pipe}
\end{figure}

\textbf{Chaining and rollout loss.} With a chunk forecaster $f$ ($H{=}128$ steps from a context $c$ of 512): $\hat y_k=f(c_k)$, $c_{k+1}=[c_k]_{H+1:}\oplus\hat y_k$. Teacher-forced training sees only clean contexts, $\E\|f(c_1)-y_1\|_1$. The \emph{rollout loss} trains on the net's own contexts ($\mathrm{sg}$ = stop-gradient):
\begin{equation}\label{eq:ro}
\mathcal{L}_{\mathrm{roll}}(\theta)=\tfrac1K\textstyle\sum_{k=1}^{K}\E\big\|f_\theta(\hat c_k)-y_k\big\|_1,\quad \hat c_{k+1}=[\hat c_k]_{H+1:}\oplus\sg\!\big(f_\theta(\hat c_k)\big).
\end{equation}
This is DAgger-like training on the learner's own state distribution \cite{ross2011dagger,venkatraman2015multistep}, not identical to DAgger.
\begin{itemize}
\item \textbf{M1 Base forecaster $F$.} Panda on each 128-step chunk, chained \cite{lai2026panda}. Its run-to-run variation is $\approx$0.6\%, so differences below $\sim$3\% are not interpreted.
\item \textbf{M2 Rollout-trained net.} A 248k-parameter patch transformer (EMA, AdamW, L1 loss, early stopping on held-out series) trained with Eq.~\eqref{eq:ro}, $K{=}3$. With $\ci=c-\last$ and a closed-form ridge forecaster $g$, three variants:
\begin{align*}
\text{Rollout net (no Panda input):}\;&\hat y=\last+g(\ci)+\Delta_\theta(\ci)\\
\text{Panda-anchored net:}\;&\hat y=\last+(F-\last)+\Delta_\theta(\ci,F-\last)\\
\text{Ridge-anchored net ($F$ as input):}\;&\hat y=\last+g(\ci)+\Delta_\theta(\ci,F-\last)
\end{align*}
The two Panda variants are trained on Panda-driven chains (4000 windows per type), so they see Panda's drift rather than their own.
\item \textbf{M3 Router.} One net per series type (ETT, weather) versus one pooled net. The router first uses oracle type labels; it is then replaced by a runtime classifier on context-only features (period strength, spectral flatness, lag-1 autocorrelation, ridge-explained variance, permutation entropy) that falls back to the pooled net when uncertain. Features never use forecast error, so no information from the future leaks into routing.
\item \textbf{M4 Denoising stage (refiner).} Regression yields smooth forecasts: since $\mathrm{Var}(y)=\mathrm{Var}(\E[y|c])+\E[\mathrm{Var}(y|c)]$, a conditional-mean forecast has spread ratio $\rho=\mathrm{std}(\hat y)/\mathrm{std}(y)\le1$, and drawing an uncorrelated sample instead would double the squared error. We therefore use a \emph{light refiner}, in the spirit of PDE-Refiner \cite{lippe2023pderefiner} and EDM-style noise conditioning \cite{karras2022edm}: a small network $D_\phi$ is trained to predict the noise $\varepsilon$ added to the \emph{ground truth}, $y+\sigma\varepsilon$, given $\hat y$ and the context, with $\sigma$ drawn from a noise range. Training on noised ground truth, not on the net's own errors, follows PDE-Refiner, whose authors report that predicting a model's own errors overfits because the dominant frequencies also dominate the error. At inference, the chunk $\hat y$ gets 1--2 denoising steps at the \emph{smallest} noise levels, so spectrum and detail are restored with little added variance. The conditioning forecasts $\hat y$ are out-of-fold (2-fold split by series), so they match the errors seen at test time. We choose this variant because it targets the measured gap (smooth forecasts, wrong spectrum) while keeping pointwise error nearly unchanged; the alternatives are a full residual sampler and a noise-augmented regressor. The refiner is skipped for a type whose residuals are essentially white (lag-1 autocorrelation $<0.2$, spectral flatness $>0.8$, ridge-explained variance $<5\%$).
\item \textbf{M5 Evaluation.} Series-level MAE ratios with 95\% bootstrap CIs at $h{=}336$ and 720, the spread ratio $\rho$, and Welch log-spectral distance (psd) on steps 336--768.
\end{itemize}

\section{Experiments}
\textbf{Baselines and why they matter.}
\begin{itemize}
\item \textbf{Hold-last-value.} The trivial floor: a forecaster that loses to it adds nothing beyond the last observation.
\item \textbf{Seasonal naive / seasonal mean} (background: \cite{hyndman2021fpp3}). The standard benchmark for seasonal data; Table~\ref{tab:base} shows it is hard to beat at long horizons. Beating it shows the model learns more than the periodic pattern.
\item \textbf{Linear AR(16) ridge} (our implementation, motivated by \cite{zeng2023dlinear}). Simple linear forecasters rival deep models on ETT/weather, so a deep correction must beat a linear one.
\item \textbf{Chained Panda} \cite{lai2026panda}: the model being improved. \textbf{IAAFT hand-off} (Panda for 384 steps, then a surrogate) \cite{schreiber1996iaaft}: reference for the spectrum a distribution-matching method reaches.
\end{itemize}
\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{4pt}
\caption{Baselines: series-level MAE ratio to chained Panda at $h{=}336/720$ (below 1 = better than Panda).}\label{tab:base}
\begin{tabular}{@{}lcccc@{}}
\toprule
& \multicolumn{2}{c}{ETT} & \multicolumn{2}{c}{Weather}\\
\cmidrule(lr){2-3}\cmidrule(l){4-5}
Baseline & 336 & 720 & 336 & 720\\
\midrule
Hold-last-value & 1.33 & 1.25 & 0.93 & 0.99\\
Seasonal naive & 1.04 & 1.00 & 0.94 & 0.91\\
Seasonal mean & 0.92 & 0.91 & 0.90 & 0.86\\
AR(16) ridge & 1.05 & 1.02 & 1.11 & 1.08\\
\bottomrule
\end{tabular}
\end{table}

Each step below builds on the previous one. Results are series-level MAE ratios (below 1 is better; CIs by bootstrap over series; rollout nets: mean of 2 seeds, others 1 seed).
\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3.2pt}
\caption{Long-rollout MAE ratios. ``vs Panda'' and ``vs seas.'' are series-level ratios at $h{=}336/720$ (below 1 is better); \textbf{bold}: 95\% bootstrap CI entirely below 1. $\rho$: spread ratio at steps 336--768 (truth $=1$). Weather: 21 series, ETT: 28 series.}\label{tab:main}
\begin{tabular}{@{}l cccc c cccc c@{}}
\toprule
& \multicolumn{5}{c}{ETT} & \multicolumn{5}{c}{Weather}\\
\cmidrule(lr){2-6}\cmidrule(l){7-11}
Arm & \multicolumn{2}{c}{vs Panda} & \multicolumn{2}{c}{vs seas.} & $\rho$ & \multicolumn{2}{c}{vs Panda} & \multicolumn{2}{c}{vs seas.} & $\rho$\\
 & 336 & 720 & 336 & 720 & & 336 & 720 & 336 & 720 & \\
\midrule
Panda (chained) & 1 & 1 & 1.08 & 1.10 & 0.18 & 1 & 1 & 1.11 & 1.16 & 0.47 \\
Seasonal mean (given period) & 0.92 & 0.91 & 1 & 1 & 0.75 & 0.90 & 0.86 & 1 & 1 & 0.82 \\
Rollout net, own type & \textbf{0.88} & \textbf{0.87} & \textbf{0.95} & \textbf{0.96} & 0.41 & \textbf{0.86} & \textbf{0.87} & 0.95 & 1.00 & 0.63 \\
Rollout net, pooled types & \textbf{0.90} & \textbf{0.90} & 0.98 & 0.98 & 0.38 & \textbf{0.88} & \textbf{0.89} & 0.97 & 1.03 & 0.59 \\
Ridge-anchored net & \textbf{0.90} & \textbf{0.88} & 0.97 & \textbf{0.97} & 0.49 & \textbf{0.86} & \textbf{0.88} & 0.95 & 1.02 & 0.67 \\
Panda-anchored net & 1.00 & 0.99 & 1.08 & 1.09 & 0.65 & \textbf{0.89} & \textbf{0.91} & 0.98 & 1.06 & 0.79 \\
Rollout net, 4000 windows & \textbf{0.90} & \textbf{0.89} & 0.97 & 0.97 & 0.42 & -- & -- & -- & -- & -- \\
Rollout net, other type & 1.12 & 1.06 & 1.22 & 1.16 & 0.25 & 1.00 & 0.98 & 1.10 & 1.13 & 0.32 \\
\bottomrule
\end{tabular}
\end{table}

\begin{figure}[htbp]
\centering\includegraphics[width=\linewidth]{fig_res.pdf}
\caption{MAE ratio to Panda at $h{=}720$, 95\% CIs over series. Dashed: seasonal mean. The Panda-anchored net (amber) is no better than Panda on ETT; the rollout net (green) is.}\label{fig:res}
\end{figure}

\textbf{E1. Training on rollouts closes the gap.} The rollout net beats Panda on both types at $h{=}336/720$ (ETT $0.88/0.87$, weather $0.86/0.87$; all CIs below 1; 93\% of ETT and 86--91\% of weather series improve) and beats the seasonal mean on ETT ($0.95/0.96$). On weather it matches it ($0.95/1.00$): the net wins on 18 of 21 series (ratio 0.95), and the remaining deficit is concentrated in 3 near-periodic series where the seasonal mean is almost exact. \emph{Result:} the gap is largely a training-objective effect. \emph{Next:} test whether the weather deficit comes from amplitude shrinkage or from the baseline's given period, and whether a seasonal input removes it.\\
\textbf{E2. Panda's forecast is not needed for this gain.} The Panda-anchored net matches Panda on ETT ($1.00/0.99$) and is 13--14\% worse than the rollout net; the ridge-anchored net is within 2\% of it. Training the rollout net on the same 4000 windows changes it by only 2\%, so this is not a data-size effect. \emph{Result:} the gain is attributable to rollout training alone, which gives a clean baseline to build on. \emph{Next:} test whether Panda's forecast adds value on chaotic data, where Panda is strong, and with a second forecaster.\\
\textbf{E3. Per-type training gives a consistent gain.} A pooled net is $\approx$2.6\% worse than the per-type net at $h{=}720$; a net trained on the other type is no better than Panda (ETT $1.12/1.06$, weather $1.00/0.98$). \emph{Result:} routing is worth a few percent between these two types, and mis-routing costs up to 12\%, so a router is justified. \emph{Next:} oracle router, then a runtime classifier.\\
\textbf{E4. The remaining gap is distributional.} All forecasts are too smooth ($\rho$ 0.4--0.8 vs.\ 1 for the truth; Panda 0.18 on ETT). Spectral distance psd (lower is better): ETT Panda 3.2, rollout net 2.1, seasonal mean 1.1; weather 2.2, 1.7, 0.7. The Panda-anchored net has the best spectrum but the worst MAE, so pointwise and distributional accuracy trade off. \emph{Result:} the error has moved from pointwise accuracy to spread and spectrum. \emph{Next:} the refiner (M4) targets exactly this gap.\\
\textbf{Caveats.} 49 series with 8 overlapping windows each (correlated channels make CIs optimistic); one Panda checkpoint; seasonal periods are given to the baseline; no chaotic series yet.

\section{Progress and next experiments}\label{sec:road}
\textbf{Goal:} for any pretrained forecaster, a type-specific correction that makes long rollouts reliable in the way each type needs (pointwise for non-chaotic, distributional for chaotic), or a clear account of why not.
\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Progress and next experiments.}\label{tab:next}
\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}p{2.3cm} >{\raggedright\arraybackslash}p{1.6cm} >{\raggedright\arraybackslash}X >{\raggedright\arraybackslash}X@{}}
\toprule
Step & Status & Question and expected output & Reason\\
\midrule
Gap; rollout net; Panda input; per-type vs pooled & Complete & E0--E3: the gap is established, rollout training closes it, and per-type nets give a further gain. & Foundation for the router and refiner.\\
More seeds; first-chunk baseline & In progress (seeds done for the rollout nets) & Are margins stable (seeds differ by $\approx$0.01)? Is the gain from rollout training or from size? Expect the rollout net clearly better than the same net trained on single chunks. & Isolates the cause of E1 (train/test context mismatch, Eq.~\ref{eq:ro}).\\
Refiner (M4) & Next & Can it restore spread and spectrum without losing MAE? Expect the spectral gap to the IAAFT hand-off to largely remain; small gains at best. & Regression leaves $\rho{<}0.8$ and psd 1.7--2.1, vs.\ $\approx$0.3 (ETT) / 0.9 (weather) for the hand-off.\\
Router (M3) & Next & Oracle vs.\ pooled vs.\ runtime classifier. Expect a gain $\lesssim3\%$ here, larger with more distinct types. & Pooled net is within 2.6\% of per-type; wrong-type nets are up to 12\% worse than Panda.\\
Chaotic data; Chronos & Next & Do the findings hold on chaotic series and another forecaster? Expect Panda to stay strong on chaotic series and the pointwise/distribution trade-off to persist. & Panda is trained on chaotic systems; the trade-off already appeared in earlier pilots.\\
\bottomrule
\end{tabularx}
\end{table}

\newpage
\small
\bibliographystyle{plainnat}
\bibliography{refs}
\end{document}
