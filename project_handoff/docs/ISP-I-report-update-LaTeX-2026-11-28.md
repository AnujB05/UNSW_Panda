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
\fontsize{10.5}{12.5}\selectfont

\begin{center}
{\Large\bfseries Reliable Long-Horizon Forecasting with Pretrained Forecasters: Type-Specific Correction, Routing and Reshaping}\\[5pt]
ISP-I \quad Anuj Bhadbhade \quad 23904\\
Supervisors -- Prof.\ Chiranjib Bhattacharyya (IISc) and Prof.\ Flora Salim (UNSW)
\end{center}

\section{Introduction}
Pretrained forecasting models such as Chronos \cite{ansari2024chronos}, TimesFM \cite{das2024timesfm} and \emph{Panda} \cite{lai2026panda} can forecast new series without retraining, but only a fixed number of steps ahead. For longer forecasts, the model's own predictions are fed back in as input (\emph{chaining}), and small errors build up. Long forecasts matter, for example in weather \cite{bauer2015nwp,lam2023graphcast} and power planning \cite{hong2016load}.

\textbf{Question.} Can long forecasts from a pretrained model be made reliable on real data, and if not, why? \textbf{Approach.} Train a small corrector network on the model's own long forecasts, one per type of series, and then fix the forecast's overall shape.

\textbf{What we found so far.}
\begin{enumerate}
\item On real data (ETT, weather), chained Panda is beaten by a simple seasonal average at long horizons.
\item \emph{Regression works:} a small network trained on its own long forecasts closes the gap (about 13\% lower error than Panda).
\item \emph{Reshaping works:} the net forecasts are too smooth; a simple step that matches them to the recent past's value distribution and cycle strengths fixes this, at some cost in accuracy. It was tested on the Panda-anchored net's forecast, not on the plain rollout net of item 2.
\item \emph{A linear mix works:} mixing the two forecasts with a weight per series type is enough.
\end{enumerate}
\textbf{Still open:} reshaping the plain rollout net's forecast (the combination that matters for ETT and weather); reducing the accuracy cost; comparison with published methods; tests on untouched data and on a second pretrained model (Section~\ref{sec:road}).

\section{Background}
\begin{itemize}
\item \textbf{Pretrained forecasters.} Chronos and TimesFM are trained on many real-world series. Panda \cite{lai2026panda} is trained only on simulated chaotic systems, yet forecasts unseen chaotic systems well \cite{zhang2025zeroshot,gilpin2021chaos}.
\item \textbf{Simple baselines are strong.} Simple linear models often match deep models on long-horizon benchmarks such as ETT and weather \cite{zeng2023dlinear}.
\item \textbf{Compounding error.} Models trained on clean inputs drift when fed their own outputs. Known remedies include scheduled sampling \cite{bengio2015scheduled} and DAgger \cite{ross2011dagger}.
\item \textbf{Accuracy vs.\ realism.} Averaging forecasts gives low error but over-smooth curves. Surrogate-data methods such as IAAFT \cite{schreiber1996iaaft} keep the value distribution and cycle strengths of a series but are poor point forecasts. The two goals trade off \cite{blau2018perception}.
\end{itemize}

\section{The gap: chained Panda loses to a seasonal average}
\textbf{Why test Panda on non-chaotic series?} Panda is trained on chaotic systems, and the question is whether what it learns transfers to everyday series. ETT and weather are standard long-horizon benchmarks \cite{zhou2021informer,wu2021autoformer}. We do not claim Panda should win; we ask how much a small correction recovers.

\textbf{Setup.} ETT (four datasets, 28 series) and weather (21 series). The model sees 512 steps and forecasts 768 steps ahead, in 6 chained chunks of 128. Error is MAE, scaled by each series' variation; 95\% confidence intervals come from resampling series. The \emph{seasonal mean} baseline averages the last three cycles (the cycle length is given to it) \cite{hyndman2021fpp3}.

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



\textbf{Finding.} The seasonal mean has lower error than Panda: ETT $0.92$ [0.88, 0.96] at 336 steps and $0.91$ [0.87, 0.95] at 720; weather $0.90$ and $0.86$ (ratios, below 1 = better). Panda wins only at short weather horizons. \textbf{Possible causes} (not yet separated): Panda never saw seasonal data in training; errors compound when chained; the baseline is told the cycle length.

\section{Method}
\textbf{Idea.} Keep Panda, add a small network trained to stay accurate \emph{when chained}, pick the right network for each type of series (the router), and finally adjust the forecast so it varies like a real series (Figure~\ref{fig:pipe}).

\begin{figure}[htbp]
\centering
\begin{tikzpicture}[font=\scriptsize,node distance=5mm and 7mm,
 b/.style={draw,rounded corners=1.5pt,minimum height=7mm,align=center,inner sep=2pt,fill=gray!8},
 d/.style={b,dashed,fill=white},a/.style={-{Stealth[length=1.6mm]},thick}]
 \node[b](ctx){context\\(512 steps)};
 \node[b,right=of ctx](rt){router};
 \node[b,right=of rt](sp){small net\\for this type};
 \node[b,above=3mm of sp](F){Panda};
 \node[b,right=of sp](ro){chain chunks\\of 128 steps};
 \node[b,right=of ro](dn){reshaping\\step};
 \node[b,right=of dn](out){768-step\\forecast};
 \draw[a](ctx)--(rt);\draw[a](rt)--(sp);\draw[a](F)--(sp);\draw[a](sp)--(ro);\draw[a](ro)--(dn);\draw[a](dn)--(out);
 \draw[a](ro.south)--++(0,-4mm)-|(sp.south) node[pos=.25,below]{own outputs fed back};
 \draw[a](ctx.north)|-(F.west);
\end{tikzpicture}
\caption{Pipeline. The router picks a net for the series type; the net forecasts chunk by chunk, feeding its own output back. Finally the forecast is reshaped to match the recent past and mixed with the net's forecast.}\label{fig:pipe}
\end{figure}

\textbf{Chaining and training on its own forecasts.} A chunk forecaster $f$ predicts $H{=}128$ steps from a context $c$ of 512 steps. Chaining feeds its output back in: $\hat y_k=f(c_k)$, $c_{k+1}=[c_k]_{H+1:}\oplus\hat y_k$. Normal (teacher-forced) training only sees clean contexts, $\E\|f(c_1)-y_1\|_1$, but at test time the inputs are the model's own outputs. The \emph{rollout loss} trains on those instead ($\mathrm{sg}$ = stop-gradient, $K{=}3$ chunks):
\begin{equation}\label{eq:ro}
\mathcal{L}_{\mathrm{roll}}(\theta)=\tfrac1K\textstyle\sum_{k=1}^{K}\E\big\|f_\theta(\hat c_k)-y_k\big\|_1,\quad \hat c_{k+1}=[\hat c_k]_{H+1:}\oplus\sg\!\big(f_\theta(\hat c_k)\big).
\end{equation}
This is similar in spirit to DAgger \cite{ross2011dagger,venkatraman2015multistep} (learning on the learner's own inputs), though not identical.
\begin{itemize}
\item \textbf{Panda $F$.} Used chunk by chunk, chained. Repeated runs differ by about 0.6\%, so differences below about 3\% are not interpreted.
\item \textbf{Rollout net (regression).} A small transformer (248k parameters) trained with Eq.~\eqref{eq:ro}. Write $\ci=c-\last$ (context relative to the last value) and let $g$ be a simple linear (ridge) forecaster. The net predicts $\hat y=\last+g(\ci)+\Delta_\theta(\ci)$. A second variant, the \emph{Panda-anchored net}, also receives Panda's forecast $F$: $\hat y=\last+(F-\last)+\Delta_\theta(\ci,F-\last)$. The reshaping step below was built on this second net, because Panda's forecast is essential on chaotic series.
\item \textbf{Router (planned).} One net per series type (ETT, weather) versus one shared net. Types are first given as labels; later a classifier decides from the recent past only (cycle strength, smoothness, etc.), so no future information leaks in.
\item \textbf{Reshaping (projection) and linear mix.} A forecast that minimises error is a conditional average, and averages are smoother than reality: $\mathrm{Var}(y)=\mathrm{Var}(\E[y|c])+\E[\mathrm{Var}(y|c)]$, so the spread ratio $\rho=\mathrm{std}(\hat y)/\mathrm{std}(y)\le1$. Replacing it by an uncorrelated random draw would double the squared error \cite{blau2018perception}. Instead, for steps 385--768 the forecast $R$ is adjusted so that its value distribution and the strength of each cycle match the recent past \cite{schreiber1996iaaft}, keeping $R$'s timing of ups and downs. Call the result $P$. The output is the linear mix $(1-\alpha)R+\alpha P$, with $\alpha$ chosen per series type.
\item \textbf{Measures.} MAE ratios with confidence intervals at 336 and 720 steps; $\rho$ (1 = same variation as the truth); and psd, the distance between forecast and true cycle strengths (lower is better).
\end{itemize}

\section{Experiments}\label{sec:exp}
\textbf{Comparisons.} \emph{Panda} \cite{lai2026panda} (the model being improved); \emph{seasonal mean}, the standard benchmark for seasonal data \cite{hyndman2021fpp3}; and a \emph{linear (ridge) forecaster} \cite{zeng2023dlinear}. Three results follow: (1) regression works, (2) reshaping works, (3) a simple linear mix of the two works. Results are MAE ratios (below 1 is better); the rollout net is the mean of 2 training runs.
\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3.2pt}
\caption{Long-rollout MAE ratios at 336/720 steps. ``vs Panda'' and ``vs seas.'' are series-level ratios (below 1 is better); \textbf{bold}: 95\% bootstrap CI entirely below 1. $\rho$: how much the forecast varies compared with the truth (1 = same). Weather: 21 series, ETT: 28 series.}\label{tab:main}
\begin{tabular}{@{}l cccc c cccc c@{}}
\toprule
& \multicolumn{5}{c}{ETT} & \multicolumn{5}{c}{Weather}\\
\cmidrule(lr){2-6}\cmidrule(l){7-11}
Method & \multicolumn{2}{c}{vs Panda} & \multicolumn{2}{c}{vs seas.} & $\rho$ & \multicolumn{2}{c}{vs Panda} & \multicolumn{2}{c}{vs seas.} & $\rho$\\
 & 336 & 720 & 336 & 720 & & 336 & 720 & 336 & 720 & \\
\midrule
Panda (chained) & 1 & 1 & 1.08 & 1.10 & 0.18 & 1 & 1 & 1.11 & 1.16 & 0.47 \\
Seasonal mean (given period) & 0.92 & 0.91 & 1 & 1 & 0.75 & 0.90 & 0.86 & 1 & 1 & 0.82 \\
Panda-anchored net ($R$ below) & 1.00 & 0.99 & 1.08 & 1.09 & 0.65 & \textbf{0.89} & \textbf{0.91} & 0.98 & 1.06 & 0.79 \\
Rollout net (regression) & \textbf{0.88} & \textbf{0.87} & \textbf{0.95} & \textbf{0.96} & 0.41 & \textbf{0.86} & \textbf{0.87} & 0.95 & 1.00 & 0.63 \\
\bottomrule
\end{tabular}
\end{table}

\textbf{E1. Regression works.} Training the small net on its own chained forecasts closes the gap to the seasonal mean. It beats Panda on both types (ETT $0.88/0.87$, weather $0.86/0.87$ at 336/720 steps; confidence intervals below 1; most series improve) and beats the seasonal mean on ETT. On weather it matches the seasonal mean, which is almost exact on 3 near-periodic series. Giving the net Panda's forecast as input (the Panda-anchored net) did not help on ETT ($1.00/0.99$ vs.\ Panda) and helped less than the plain net on weather ($0.89/0.91$). On chaotic series the reverse holds: the net adds nothing over Panda, and a net without Panda is $1.3\times$ worse.\\
\textbf{E2. Reshaping works.} Forecasts from the nets are too smooth ($\rho$ 0.4--0.8; Panda 0.18 on ETT) and their cycle strengths are off. Reshaping (projection) the forecast to match the recent past's value distribution and cycle strengths, while keeping the forecast's timing, fixes this. Reshaping was applied to the Panda-anchored net's forecast $R$ (not to the plain rollout net, whose reshaping is untested). Numbers are errors relative to $R$ ($=1$; lower is better) for the value distribution and the cycle strengths, with the extra error at 720 steps (``accuracy cost''; development data, one run):
\begin{itemize}
\item \emph{Chaotic series} (42 systems): $0.19$ (values), $0.60$ (cycles), at 13\% accuracy cost. Random timing instead of Panda's costs 28--29\%.
\item \emph{ETT}: $0.80$ (values), $0.27$ (cycles), at 4\% cost.
\item \emph{Weather}: only the values improve ($0.84$).
\end{itemize}
\textbf{E3. A linear mix works.} Mixing $R$ and the reshaped forecast $P$ linearly, $(1-\alpha)R+\alpha P$, with a weight per series type, gives realism error and accuracy change of: chaotic $0.50$, $+6.0\%$; ETT $0.62$, $-1.0\%$; weather $0.81$, $-0.3\%$. A mix is not worse than either end, so nothing more complicated is needed so far. These accuracy changes are relative to $R$, which on ETT is about as accurate as Panda; they are not relative to the better plain rollout net.\\
\textbf{Caveats.} 49 series, 8 overlapping windows each (CIs optimistic); one Panda checkpoint; chaotic and reshaping results are development data, one run; ETT and weather test windows were reused during development, so they are not a clean held-out set.

\section{Progress and next experiments}\label{sec:road}
\textbf{Goal:} for any pretrained forecaster, a type-specific correction that makes long rollouts reliable in the way each type needs (pointwise for non-chaotic, distributional for chaotic), or a clear account of why not.
\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Progress and next experiments.}\label{tab:next}
\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}p{3.2cm} >{\raggedright\arraybackslash}p{2.2cm} >{\raggedright\arraybackslash}X@{}}
\toprule
Step & Status & Question / result\\
\midrule
Regression, reshaping, linear mix & Done (E1--E3) & Rollout net closes the gap; reshaping and a per-type mix make forecasts realistic, at about 6\% accuracy cost on chaotic series.\\
More seeds & In progress & Are margins stable?\\
Router & Next & Oracle vs.\ pooled vs.\ runtime classifier; expected gain $\lesssim3\%$ here.\\
Open problems & Next & Reduce the accuracy cost; predict the future's average level on ETT and weather.\\
Fair comparison & Next & Match published correctors (ECHO, ELF) on accuracy and beat them on realism; untouched data; a second forecaster (Chronos).\\
\bottomrule
\end{tabularx}
\end{table}

\newpage
\small
\bibliographystyle{plainnat}
\bibliography{refs}
\end{document}
