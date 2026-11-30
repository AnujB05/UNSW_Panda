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
{\Large\bfseries A Base-Agnostic Realism Corrector for Long-Horizon Forecasts of Pretrained Forecasters}\\[3pt]
{\large Part I: design, evidence, and limits}\\[5pt]
ISP-I \quad Anuj Bhadbhade \quad 23904\\
Supervisors -- Prof.\ Chiranjib Bhattacharyya (IISc) and Prof.\ Flora Salim (UNSW)
\end{center}

\section{Introduction and claim}
Pretrained forecasters such as Chronos \cite{ansari2024chronos}, TimesFM \cite{das2024timesfm} and \emph{Panda} \cite{lai2026panda} forecast a fixed number of steps; longer forecasts chain the model's outputs back in as inputs. Over hundreds of steps the chained forecasts become too smooth (their spread is a small fraction of the truth's), which matters wherever the shape of the forecast is used, not only its pointwise error (peaks, ramps, reserves \cite{hong2016load}).

\textbf{Question.} Can a small, base-agnostic corrector restore the realism of long forecasts without hurting accuracy, and what limits it? \textbf{Approach.} Two stages: an \emph{accuracy stage} (a learned forecaster, a stacking of forecasters, or a published corrector) and a \emph{realism stage}, a projection of the forecast onto the recent past's value distribution and cycle strengths, mixed in at a fixed strength.

\textbf{What the evidence supports (Part I).}
\begin{enumerate}
\item Chained Panda is beaten by a seasonal average on real data; a small rollout-trained net closes the gap (Sections~\ref{sec:gap}, \ref{sec:acc}).
\item The realism stage lowers the distribution error to about half (realism score $Q\approx0.5$; 1 = no change) on five different bases (Panda, seasonal mean, ridge, rollout net, Chronos) at close to zero MAE cost on most bases, and is better on average than variance rescaling, noise injection and spectral-only matching (Section~\ref{sec:real}).
\item It composes with accuracy stages: a published learned corrector (UEC-STD \cite{uec2026}, authors' code) cuts MAE by 5\% on average and adding the projection lowers $Q$ from 0.79 to 0.50 (Section~\ref{sec:pub}). A stacking of the four available forecasters fitted with an MAE loss cuts MAE strongly relative to a weak base (22\% on electricity, traffic, solar), but this is mostly forecaster \emph{selection}: picking the single best member on held-out windows and then projecting gives almost the same result (median $c$ $-0.012$ vs $-0.019$; the stack is not 0.02 better), and removing Panda from the stack changes nothing. A runtime rule needing no history (disagreement fallback to the seasonal mean, otherwise backtest weights) matches the history-fitted best member (mean $c$ $-0.051$ vs $-0.052$). Against the strongest simple reference, the seasonal mean, none of these arms is more accurate (median $+1.6$ to $+2.4\%$ after projection); what they add is realism at a smaller MAE cost than projecting the seasonal mean alone (Section~\ref{sec:pub}).
\end{enumerate}
\textbf{What it does not support.} (i) ``Never hurts accuracy'' for the projection alone: the cost is $+2\%$ to $+7\%$ on bases that are already accurate but flat (seasonal mean; Chronos on traffic and solar) and $3$--$9\%$ on chaotic series; an MAE-fitted stack or the fallback rule reduces it (electricity $+5.9\to+4.6\%$, traffic $+4.9\to+2.0\%$, solar $+2.4\to+1.7\%$ against the seasonal mean) but does not remove it. (ii) ``Better than published correctors'': UEC-STD beats the projection on MAE; the two are complementary. (iii) Downstream value: on six pre-registered decision tasks the projection beats rescaling on one (ramp sizing) and is matched on peak, duration and fluctuation; it hurts time-resolved reserve; a level-preserving form removes a storage-sizing loss (Section~\ref{sec:dec}). (iv) Four attempts to remove the cost with a gate or router failed (Section~\ref{sec:neg}).

\section{Background}
\begin{itemize}
\item \textbf{Pretrained forecasters.} Chronos and TimesFM are trained on real-world series; Panda \cite{lai2026panda} on simulated chaotic systems only, yet forecasts unseen chaotic systems well \cite{zhang2025zeroshot,gilpin2021chaos}.
\item \textbf{Simple baselines are strong} on long-horizon benchmarks such as ETT and weather \cite{zeng2023dlinear}.
\item \textbf{Compounding error} in chained models is classically handled by scheduled sampling \cite{bengio2015scheduled} and DAgger \cite{ross2011dagger}.
\item \textbf{Accuracy vs.\ realism.} Averaging gives low error but over-smooth curves; surrogate-data methods such as IAAFT \cite{schreiber1996iaaft} keep the value distribution and cycle strengths but are poor point forecasts; the two goals trade off \cite{blau2018perception}.
\item \textbf{Published correctors} we read (their own text): ECHO \cite{echo2026}, ELF \cite{elf2025}, $\delta$-Adapter \cite{deltaadapter2026} and UEC-STD \cite{uec2026} all optimise and report MSE/MAE (only $\delta$-Adapter also reports interval coverage); none reports spectral or marginal realism of long rollouts, and none uses Panda. Only UEC-STD has released code (checked today); the others are not compared (Section~\ref{sec:pub}).
\end{itemize}

\section{The gap: chained Panda loses to a seasonal average}\label{sec:gap}
\textbf{Setup.} ETT (four datasets, 28 series) and weather (21 series); the model sees 512 steps and forecasts 768, in 6 chained chunks of 128. Error is MAE in units of the context's standard deviation; 95\% intervals resample series. The \emph{seasonal mean} baseline averages the last three cycles (the cycle length is given to it) \cite{hyndman2021fpp3}. We do not claim Panda should win on non-chaotic data; we ask how much a small correction recovers.

\begin{figure}[htbp]
\centering\includegraphics[width=\linewidth]{fig_gap.pdf}
\caption{Long-rollout MAE (mean over series). Panda is worse than the seasonal mean at all horizons on ETT and at $h{\ge}336$ on weather.}\label{fig:gap}
\end{figure}

\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{4pt}
\caption{Per-dataset MAE (context-sd units) of chained Panda and the seasonal mean; \textbf{bold} = lower. Last column: Panda's excess over the seasonal mean at $h{=}720$. ETTh2 is within about 1\%, comparable to Panda's $\approx$0.6\% process-to-process variation.}\label{tab:ds}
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

\textbf{Finding.} The seasonal mean has lower error than Panda: ETT $0.92$ [0.88, 0.96] at 336 steps and $0.91$ [0.87, 0.95] at 720; weather $0.90$ and $0.86$ (ratios; below 1 = seasonal mean better). The same holds on electricity, traffic and solar (Section~\ref{sec:real}), so beating Panda is a weak bar. \textbf{Possible causes} (not separated): Panda never saw seasonal data; errors compound when chained; the baseline is told the cycle length.

\section{Method: two stages}\label{sec:method}
\begin{figure}[htbp]
\centering
\begin{tikzpicture}[font=\scriptsize,node distance=5mm and 7mm,
 b/.style={draw,rounded corners=1.5pt,minimum height=7mm,align=center,inner sep=2pt,fill=gray!8},
 a/.style={-{Stealth[length=1.6mm]},thick}]
 \node[b](ctx){context\\(512 steps)};
 \node[b,right=of ctx](base){any base forecaster\\(Panda, Chronos, net, \dots)\\chained to 768};
 \node[b,right=of base](A){accuracy stage\\(stacking, UEC-STD,\\or none)};
 \node[b,right=of A](B){realism stage\\project onto context\\statistics, mix $a{=}0.4$};
 \node[b,right=of B](out){768-step\\forecast};
 \draw[a](ctx)--(base);\draw[a](base)--(A);\draw[a](A)--(B);\draw[a](B)--(out);
 \draw[a](ctx.south)--++(0,-5mm)-|(B.south) node[pos=.3,below]{context statistics (values, cycle strengths)};
\end{tikzpicture}
\caption{Pipeline. Only the context and the base's forecast are needed; the realism stage is independent of the base's identity.}\label{fig:pipe}
\end{figure}

\textbf{Chaining and rollout training.} A chunk forecaster $f$ predicts $H{=}128$ steps from a context $c$ of 512; chaining gives $\hat y_k=f(c_k)$, $c_{k+1}=[c_k]_{H+1:}\oplus\hat y_k$. The rollout loss trains on the model's own inputs ($\mathrm{sg}$ = stop-gradient, $K{=}3$):
\begin{equation}\label{eq:ro}
\mathcal{L}_{\mathrm{roll}}(\theta)=\tfrac1K\textstyle\sum_{k=1}^{K}\E\big\|f_\theta(\hat c_k)-y_k\big\|_1,\quad \hat c_{k+1}=[\hat c_k]_{H+1:}\oplus\sg\!\big(f_\theta(\hat c_k)\big).
\end{equation}
Similar in spirit to DAgger \cite{ross2011dagger,venkatraman2015multistep}, not identical.

\textbf{Accuracy stage.} (a) \emph{Rollout net}: a small transformer (248k parameters), $\hat y=\last+g(\ci)+\Delta_\theta(\ci)$ with $\ci=c-\last$ and $g$ a ridge forecaster; one net per sampling-interval type (``E'': ETT, electricity, traffic, exchange; ``W'': weather, solar), assigned by hand. (b) \emph{Forecaster selection or stacking} over four forecasters (Panda, ridge, seasonal mean, net). Fitted versions use earlier windows of the same series: per-chunk convex weights by non-negative least squares (``L2 stack'') or by minimising MAE (``L1 stack''); a dataset-level choice of the single best member on held-out windows (``BEST1''). Runtime versions use only the context: equal weights, median, backtest-weighted (inverse squared MAE on a padded 128-step backtest, as in earlier work), and a \emph{disagreement fallback} (FB): if the members' mean absolute deviation from their median, in context-sd units, exceeds a threshold fixed on ETT and weather, use the seasonal mean, otherwise use backtest weights. Because these arms replace the base's tail, they are \emph{selection of a forecaster}, not a correction of one base; only the realism stage is applied to a given base's forecast. (c) \emph{UEC-STD} error corrector (authors' released code, adapted, Section~\ref{sec:pub}).

\textbf{Realism stage.} A forecast that minimises error is a conditional average, and averages are smoother than reality: $\mathrm{Var}(y)=\mathrm{Var}(\E[y|c])+\E[\mathrm{Var}(y|c)]$, so the spread ratio $\rho=\mathrm{std}(\hat y)/\mathrm{std}(y)\le1$; replacing the forecast by a random draw would double the squared error \cite{blau2018perception}. Instead, for steps 385--768 the forecast $R$ is projected (40 alternating steps: rank-remap to the context's value quantiles; replace Fourier amplitudes by the context's, keeping $R$'s phases \cite{schreiber1996iaaft}) to $P$, and the output is $(1-a)R+aP$ with $a$ fixed (0.4 unless stated). It uses nothing but the context and $R$. A level-preserving variant (V1) shifts $P$ so that its mean equals $R$'s mean before mixing; it is a post-hoc candidate adopted through a no-harm rule (Section~\ref{sec:dec}).

\textbf{Measures.} $c$ = MAE ratio $-1$ at 720 steps relative to the same cell's base (negative = better); $Q=\sqrt{\text{psd ratio}\times\text{marg ratio}}$, the geometric mean of the cycle-strength (Welch power spectrum) and value-distribution (1-D Wasserstein) errors relative to the base (1 = no change; lower = more realistic). Spread $\rho$, increment and autocorrelation errors, and four event measures (peak, exceedance, ramp, top-decile timing F1) are also reported where noted. Metrics use steps 337--768.

\section{Accuracy side: regression works}\label{sec:acc}
\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3.2pt}
\caption{Long-rollout MAE ratios at 336/720 steps (below 1 is better); \textbf{bold}: 95\% bootstrap CI entirely below 1. $\rho$: forecast spread relative to truth. ETT 28 series; weather 21 series; rollout net = mean of 2 runs.}\label{tab:main}
\begin{tabular}{@{}l cccc c cccc c@{}}
\toprule
& \multicolumn{5}{c}{ETT} & \multicolumn{5}{c}{Weather}\\
\cmidrule(lr){2-6}\cmidrule(l){7-11}
Method & \multicolumn{2}{c}{vs Panda} & \multicolumn{2}{c}{vs seas.} & $\rho$ & \multicolumn{2}{c}{vs Panda} & \multicolumn{2}{c}{vs seas.} & $\rho$\\
 & 336 & 720 & 336 & 720 & & 336 & 720 & 336 & 720 & \\
\midrule
Panda (chained) & 1 & 1 & 1.08 & 1.10 & 0.18 & 1 & 1 & 1.11 & 1.16 & 0.47 \\
Seasonal mean (given period) & 0.92 & 0.91 & 1 & 1 & 0.75 & 0.90 & 0.86 & 1 & 1 & 0.82 \\
Panda-anchored net & 1.00 & 0.99 & 1.08 & 1.09 & 0.65 & \textbf{0.89} & \textbf{0.91} & 0.98 & 1.06 & 0.79 \\
Rollout net (regression) & \textbf{0.88} & \textbf{0.87} & \textbf{0.95} & \textbf{0.96} & 0.41 & \textbf{0.86} & \textbf{0.87} & 0.95 & 1.00 & 0.63 \\
\bottomrule
\end{tabular}
\end{table}
Training the small net on its own chained forecasts closes the gap to the seasonal mean: it beats Panda on both types (ETT $0.88/0.87$, weather $0.86/0.87$) and the seasonal mean on ETT; on weather it matches it. Giving the net Panda's forecast did not help on ETT. A first-chunk-only twin of the net performs about as well, so the rollout loss itself is not what drives the gain (low-to-medium confidence); on ETT and weather Panda's forecast adds little beyond a ridge forecaster at long horizons (high confidence). The nets' spread is still low ($\rho$ 0.41--0.63).

\section{Realism stage across bases}\label{sec:real}
\textbf{Is the deficit real?} On ten evaluation sets (chaotic, ETT, weather, electricity, traffic, solar, exchange) Panda's tail spread is 0.06--0.43 of the truth's, its spectral error is 1.7--3.4 (a context-replay yardstick: 0.17--0.61), and Chronos-T5-small is similar (spread 0.03--0.71). The rollout nets reach 0.26--0.41. A collapsed forecast is MAE-rational (conditional mean), so the deficit is a property of the objective, not a bug of one model. Whether it hurts a real decision was tested only through proxies (below); no end-to-end task.

\textbf{Protocol.} Fixed $a{=}0.4$, nothing tuned, windows reused from earlier development; five bases (Panda; seasonal mean; chained ridge; rollout net; Chronos-T5-small on 8 series per dataset) on five datasets (ETT, weather, electricity, traffic, solar): 25 cells. Chaotic series are separate (29 untouched systems). All readings were fixed in written pre-registrations before the results were seen.

\textbf{Results.}
\begin{itemize}
\item \textbf{Realism} ($Q\le0.80$ required in 90\% of cells): met in 24/25 cells; typical $Q$ 0.43--0.62; the exception is solar with the seasonal mean (0.85).
\item \textbf{Cost} ($c\le+0.02$ in 90\% of cells): \emph{not} met (18/25). Misses: seasonal-mean base on electricity $+5.9\%$, traffic $+4.9\%$, solar $+2.4\%$; Chronos on traffic $+3.5\%$ and solar $+3.8\%$; two ETT cells at $+2.01\%$ (over the cap by 0.01 points). Cells below zero include solar with ridge ($-10.8\%$) and the net ($-6.2\%$). Chaotic: $+3.3\%$ (Panda), $+3.0\%$ (net) at $a{=}0.4$.
\item \textbf{Untouched chaotic test} (29 systems never used for selection): at $a{=}0.7$, $Q=0.49$ and $c=+8.8\%$ (development: $0.50$, $+6.0\%$); $Q$ improved on 29/29 systems. The gain reproduces; the cost is somewhat larger than on development data.
\item \textbf{Versus cheap alternatives} (mean over cells at $a{=}0.4$, $c$/$Q$): ours $-0.001/0.54$; variance rescale $+0.006/0.84$; marginal-only rank-remap $-0.016/0.67$; spectral-only $+0.013/0.59$; noise injection $+0.052/0.73$. At matched cost ours has lower $Q$ by $\ge0.03$ in 25/25, 17/25, 19/25, 22/25 cells respectively; the marginal-only remap is the strongest simple rival (equal marginal error, worse cycle strengths; better or tied on traffic and solar).
\item \textbf{Event-level proxies} (median over bases, ratio to base): peak error 0.63--0.77, ramp error 0.60--0.69; exceedance-rate error 0.88--0.97; top-decile timing F1 0.91--0.92 (worse). So the operator widens amplitudes and speeds up ramps but does not know \emph{when} events occur. On Chronos, timing F1 drops to 0.54 (weather) and 0.60 (solar).
\item \textbf{Alternatives to the sequential design.} Mixing an independent surrogate in parallel instead of projecting $R$ was worse in 84\% of cells at matched cost; a ramped weight did not help. A set of eight surrogate mixes has lower energy-CRPS than the deterministic base in 24/25 cells, but its median member loses accuracy on good bases; not claimed.
\end{itemize}
\textbf{Reading.} The realism gain is base-agnostic across five bases (high confidence for these five and these datasets). Its cost depends on the base: it is near zero when the base's forecast is weak or collapsed, and positive when the base is already accurate on strongly periodic series. One explanation (not isolated): the projection's timing information is worse than an already accurate base's. Alternatives: the context statistics are less valid for near-deterministic series; a few-series noise effect for Chronos. Low confidence on cause.

\section{Comparison with published correctors}\label{sec:pub}
\textbf{Scope (read first).} Of ECHO, ELF, $\delta$-Adapter and UEC-STD only UEC-STD (ICML 2026) has released code; the others have no repository in the paper texts we could fetch, and ECHO also needs a pretrained analogue module. We therefore ran (i) UEC-STD itself, using the authors' error-corrector classes and training recipe on our bases, and (ii) eval-time blend stand-ins for ELF/ECHO-style correction (blend toward a context-fitted ridge or seasonal forecast), which are \emph{not} reproductions. Adaptation of UEC-STD (disclosed): the base is chained in 128-step chunks, so the corrector sees [last 128 steps, chunk prediction] and corrects each chunk in-loop; trained per dataset and base on windows from the first 70\% of each series, coefficient chosen on the next 10\% from a grid we chose (their grid is not known to us; the chosen value hit the grid edge 1.0 in 7/12 cells, so UEC's gains may be underestimated); evaluation on the same held-out windows. Exchange rate excluded (too short). Electricity, traffic, solar; 12 cells.

\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Per cell: $c$ (MAE change vs the base; negative = better) / $Q$ (realism; lower = better). OURS: projection at $a{=}0.4$ on the base. UEC: UEC-STD corrector. UEC+O: projection after UEC. STACK+O: projection after the learned stacking. STACK+O uses the least-squares (L2) stack; the L1 stack is in the text. Stacking weights use all four forecasters, so for Panda rows it largely replaces Panda.}\label{tab:pub}
\begin{tabular}{@{}ll cccc@{}}
\toprule
Data & Base & OURS & UEC & UEC+O & STACK+O\\
\midrule
elec. & Panda & +.008/.44 & $-$.121/.63 & $-$.120/.36 & $-$.338/.32\\
& seas.\ mean & +.059/.57 & $-$.003/.95 & +.062/.57 & +.096/.66\\
& ridge & $-$.002/.52 & $-$.048/.72 & $-$.019/.46 & $-$.046/.47\\
& net & $-$.007/.53 & $-$.033/.85 & $-$.026/.51 & $-$.071/.48\\
traffic & Panda & +.006/.43 & $-$.168/.67 & $-$.144/.33 & $-$.293/.30\\
& seas.\ mean & +.049/.55 & +.001/.93 & +.056/.55 & +.012/.62\\
& ridge & +.011/.49 & $-$.031/.78 & $-$.005/.44 & $-$.035/.44\\
& net & $-$.031/.49 & $-$.080/.59 & $-$.061/.40 & $-$.123/.42\\
solar & Panda & $-$.006/.48 & $-$.043/.69 & $-$.037/.49 & $-$.388/.44\\
& seas.\ mean & +.024/.85 & +.014/1.01 & +.044/.86 & +.275/1.07\\
& ridge & $-$.108/.46 & $-$.110/.65 & $-$.182/.49 & $-$.326/.38\\
& net & $-$.062/.55 & $-$.010/.94 & $-$.068/.54 & $-$.101/.55\\
\midrule
\multicolumn{2}{l}{mean} & $-$.005/.53 & $-$.053/.79 & $-$.042/.50 & $-$.112/.51\\
\bottomrule
\end{tabular}
\end{table}
\textbf{Results.}
\begin{itemize}
\item \textbf{Their axis (MAE): UEC-STD is better than the projection} (lower $c$ by $\ge1$ point in 83\% of cells; Panda: $-12\%$ electricity, $-17\%$ traffic, $-4\%$ solar versus about 0\% for ours).
\item \textbf{Our axis (realism): the projection is better} (lower $Q$ by $\ge0.05$ in 12/12 cells; mean 0.53 vs 0.79). UEC leaves most of the deficit (median $Q$ 0.75).
\item \textbf{Composition.} Projection after UEC keeps most of UEC's gain (mean $c$ $-0.042$ vs $-0.053$) and lowers $Q$ to 0.50 ($Q\le0.80$ in 92\% of cells), but the extra cost stays within 2 points in only half of the cells (seasonal-mean bases $+2$--6 points).
\item \textbf{Metric scoreboard} over 10 metrics $\times$ 12 cells: ours or UEC+O is best or within 1\% in 82\% of pairs, but this is dominated by distribution metrics (100\% of cells for spectral, marginal, increment, autocorrelation, peak, ramp errors); for MAE it is 42\% and for top-decile timing 0\%. ``Better on almost all metrics'' therefore holds only if distribution metrics dominate the count.
\item \textbf{Equal data.} UEC trains on earlier windows of the same series, which our tools did not use. A learned stacking over the four forecasters, trained on the same windows, has a mean $c$ of $-0.114$ (L2 stack) or $-0.224$ (L1 stack) against UEC's $-0.053$; with the projection added, $-0.112/0.51$ (L2) and $-0.193/0.44$ (L1), against UEC+O $-0.042/0.50$. The L1 stack removes most of the seasonal-base cost (after projection $+3.7\%$, $+2.0\%$, $-1.4\%$ on electricity, solar, traffic with the seasonal base; the L2 stack gave $+9.6\%$, $+27.5\%$, $+1.2\%$), so the loss used to fit the accuracy stage mattered more than the choice of corrector. So with equal data the accuracy side is better served by choosing among forecasters than by learning a residual on one base (but see the controls below: most of this is selection, not a learned combination). Caveat: this is partly ``use a better forecaster'': the stack gives Panda near-zero weight on most chunks. The L2 stack failed where the base is already best (solar with the seasonal mean: $+0.275$ after projection); the L1 stack did not.
\item \textbf{One jointly fitted design} (weights and dose fitted together under a constrained rule: largest realism weight keeping validation MAE within 2\% of the MAE-only fit): mean $c=-0.220$, $Q=0.548$, better than the L2 two-stage comparator on every pre-registered reading. But a control added afterwards (L1 stack, then the fixed projection) gives $-0.193/0.444$: the joint fit picks a smaller dose (about 0.18) and a different point on the same accuracy--realism frontier, so the gain over the L2 comparator is the MAE loss, not the joint fit.\item \textbf{Earlier stand-in blends} (20 cells each): toward ridge or seasonal forecasts they lower MAE more than the projection ($-4.5\%$, $-11.4\%$ best) and leave $Q$ near 0.97--0.98; the projection then lowers $Q$ to 0.57 and 0.47 with the MAE gain kept in 70--80\% of cells.
\end{itemize}
\textbf{Rerun on six datasets, two seeds (LS22, pre-registered; readings met).} The L1-stack-plus-projection design (``COMB'') was compared with UEC-STD, the L2 stack and the projection alone on ETTh1, ETTh2, weather (stored development windows, not clean; ETTm unavailable), electricity, traffic and solar: 48 cells. Seeds vary only fitting-window sampling and UEC initialisation. Medians over cells ($c$/$Q$): UEC $-0.011/0.87$; L2 stack $-0.044/0.80$; L1 stack $-0.079/0.78$; projection alone $+0.007/0.51$; COMB $-0.044/0.46$. COMB lowers MAE in 77\% of cells, has $Q\le0.80$ in 96\% and a lower $Q$ than UEC in 100\%. The gain is concentrated on the Panda base (median $c=-0.23$) and about zero on ETT and on the seasonal base.

\textbf{Controls (LS23, pre-registered; reading failed).} Is COMB more than ``a better forecaster in the stack''? Over 36 cells (ETT/weather fit seeds 0,1; electricity, traffic, solar seed 1), COMB has median $c=-0.019$, the single best member (chosen on held-out windows) followed by the projection $-0.012$, and the stack without Panda $-0.017$. COMB was required to be 0.02 better than the best single member and was not (difference 0.007); Panda contributes nothing in the library. Net-training seeds 1 and 2 (existing checkpoints): median $c$ $-0.022$, $-0.017$ against $-0.019$ for seed 0; $Q\le0.80$ in 97\% of cells for both; MAE lowered in 72\% (seed 1; required 75\%, missed) and 75\% (seed 2).

\textbf{Runtime selection (LS24, pre-registered; reading failed).} Over 24 cells (six datasets $\times$ four bases; all arms finished with the projection, $a{=}0.4$, base head kept), medians of $c$: equal weights $+0.001$, median $-0.003$, backtest-weighted $-0.009$, disagreement fallback FB $-0.008$ (mean $-0.051$), best member chosen with history $-0.008$ (mean $-0.052$), COMB $-0.008$, per-window hindsight oracle $-0.047$. No runtime rule beat the best fixed member by 0.02, although the oracle shows headroom of about 0.04 (an optimistic bound: it minimises four noisy per-window errors). FB matches the history-fitted best member with no history, a useful runtime default (medium confidence: its threshold came from ETT and weather, and it fires on 23--65\% of windows depending on the dataset); the equal average is non-inferior at the median but costs $+4.2\%$ on seasonal-base cells.

\textbf{Why only the Panda base gains.} The accuracy arms use all four forecasters for steps 385--768 whichever base the cell carries, so the per-base differences in $c$ are differences in the \emph{reference}: Panda is weaker than the seasonal mean, ridge and net on these datasets, so replacing it lowers MAE (median $-13\%$); where the base is already the best member there is nothing to replace. Table~\ref{tab:ref} therefore reports every arm against one fixed reference, the seasonal mean (which is given the period). Against it, no arm is more accurate in median ($+1.6\%$ COMB, $+2.0\%$ FB, $+2.4\%$ best member, $+4.2\%$ equal weights; projection alone on the same base $+0.2$ to $+5.9\%$), and all of them have $Q$ near 0.6 against 1. The accuracy stages shrink the cost of the projection on electricity, traffic and solar; they do not make the forecast better than the seasonal mean. Alternative explanations for Panda's weakness here (not separated): no seasonal training data; compounding error when chained; the baseline is told the period.

\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Against a fixed reference, the seasonal mean (no projection): $c$/$Q$ after the projection, $a{=}0.4$. Proj.: projection of the seasonal mean alone. FB, BEST1, COMB as in the text; oracle is a hindsight bound. LS24 windows (fit seed 1); ETT and weather are development windows.}\label{tab:ref}
\begin{tabular}{@{}l ccccc@{}}
\toprule
Dataset & Proj. & FB & BEST1 & COMB & Oracle\\
\midrule
ETTh1 & +.002/.56 & .000/.59 & $-$.003/.61 & +.008/.58 & $-$.021/.58\\
ETTh2 & $-$.001/.56 & +.005/.59 & $-$.001/.56 & +.005/.60 & $-$.034/.55\\
weather & +.006/.71 & +.014/.73 & +.024/.74 & +.015/.74 & $-$.036/.69\\
electricity & +.059/.57 & +.068/.63 & +.059/.57 & +.046/.60 & +.042/.56\\
traffic & +.049/.55 & +.041/.60 & +.049/.55 & +.020/.57 & +.018/.56\\
solar & +.024/.85 & +.025/.92 & +.024/.85 & +.017/.85 & +.007/.84\\
\bottomrule
\end{tabular}
\end{table}

\textbf{Reading.} The defensible statement is \emph{complementary}: published correctors fix accuracy, the projection is the only stage that restores distribution realism, and the two compose. Not supported: superiority over UEC-STD on MAE or on every metric.

\section{Does realism help decisions?}\label{sec:dec}
\textbf{Why this section.} The realism score $Q$ improves, but a score is not a decision. We tested the corrected forecast (the deployed projection, V0, and a \emph{level-preserving} variant, V1, below) on six decisions fixed in advance, against the unmodified forecast (A), a variance-matched rescale (D) and a max-matched rescale (M, which scales the forecast so its maximum equals the projection's; a harsh control because it uses the projection's own peak). Forecasts: the runtime fallback (FB) tail, steps 385--768, in context-sd units; datasets electricity, traffic, solar (primary) and ETTh1, ETTh2, weather (consistency check); windows reused from development, so this is \emph{not} confirmatory. Each task has an asymmetric cost (under-forecast five times over-forecast), pre-registered before the runs (LS25--LS28).

\textbf{Level-preserving form.} The deployed projection remaps the tail onto the context's quantiles, which also resets its level toward the context mean. Tail level explains 84--99.5\% of the variation of the storage-range statistic, and the projection understated the true level drift more than the base did (electricity: mean $|$level$|$ 0.40 truth, 0.23 base, 0.14 projected). V1 keeps the forecast's own level (the projected tail minus its mean plus the forecast's mean); it costs nothing in $Q$ (0.64 vs 0.63). V1 was not the variant chosen by the pre-registered dev rule (that picked a low-band variant, which failed on the primary datasets); it is a post-hoc candidate promoted only through the battery's no-harm rule, so treat it as unconfirmed.

\begin{table}[htbp]
\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Relative cost reduction of V1 (positive = V1 better), mean over the three primary datasets, 95\% cluster-bootstrap interval over series. Last column: deployed V0 against A.}\label{tab:dec}
\begin{tabular}{@{}l cccc c@{}}
\toprule
Task & V1 vs A & V1 vs D & V1 vs M & & V0 vs A\\
\midrule
T1 peak capacity & +.358 & +.298 & +.006 [$-$.006,.020] & & +.359\\
T2 reserve & $-$.015 & $-$.060 & +.011 [$-$.037,.052] & & $-$.017\\
T3 storage range & +.094 & +.068 & $-$.008 [$-$.023,.002] & & $-$.059\\
T4 overload duration & +.365 & +.344 & $-$.015 [$-$.085,.053] & & +.357\\
T5 ramp reserve & +.361 & +.334 & \textbf{+.230} [.215,.246] & & +.361\\
T6 level-free fluctuation & +.368 & +.280 & $-$.338 [$-$.402,$-$.281] & & +.368\\
\bottomrule
\end{tabular}
\end{table}
\textbf{Results.}
\begin{itemize}
\item \textbf{No-harm (met).} V1 is within $-2\%$ of the unmodified forecast on every task on the primary datasets (worst: reserve $-1.5\%$) and within $-5\%$ on the dev datasets (worst $-3.2\%$). The deployed projection hurt storage sizing ($-5.9\%$, and a worse distribution of storage needs than the base); V1 removes that.
\item \textbf{Value beyond rescaling (not met by the pre-registered rule).} The rule required $\ge2$ of 6 tasks beating both D and M by $\ge5\%$, one of them a shape task. Only the ramp-reserve task (T5) does so (+23.0\% vs M, +33.4\% vs D, same sign on all dev datasets). Peak, duration and fluctuation tasks are matched or beaten by the max-matched rescale; the per-step reserve task is a loss against the variance-matched rescale ($-6\%$; true Fourier phases remove the loss against the base but still do not beat rescaling).
\item \textbf{The one shape win.} Ramp size is a difference over 24 steps, so it depends on how amplitude is spread across frequencies, which a scale factor cannot change. One possible explanation (not isolated): spectral matching, not scale, drives it. Alternatives: the base's high-frequency content is simply too small and any high-pass boost would do; the cost function rewards over-forecasting ramps. Medium-low confidence.
\item \textbf{The $Q$ gain is not scaling.} A variance-matched forecast recovers a median 17\% of the projection's $Q$ gain, a max-matched one 25\%, $-$17\% and 28\%.
\item \textbf{What timing does.} With true phases, the projection beats the unmodified forecast on reserve (+7.0\%) but not the variance-matched one; per-step timing is part, not all, of the loss.
\end{itemize}
\textbf{Reading.} Distribution realism is not shown to improve decisions in general: on one of six tasks it adds value beyond rescaling (ramp sizing), on three it is matched by a rescale, and on one (time-resolved reserve) it hurts. What is supported: the level-preserving projection keeps the peak and ramp gains, does not harm the storage, and does not change the distributional gain. What would settle it: clean data, a calibrated-margin baseline for peak and duration (not run), and tasks that depend on ramps or run lengths with the level controlled.

\section{What did not work}\label{sec:neg}
All were pre-registered; thresholds were not changed afterwards.
\begin{itemize}
\item \textbf{Spread-based gate} (dose from how collapsed the forecast is): cost cap met in 14/25 cells; it gives the biggest dose to the bases that pay MAE and the smallest to the seasonal-mean cells (cost down, realism lost). No setting of a 3$\times$3 grid beat a plain fixed dose at matched cost.
\item \textbf{Backtest-weighted selection} over four forecasters: better than equal weights ($-6.2\%$ vs $-4.6\%$ mean $c$) but the in-context backtest rank agrees weakly with long-horizon rank (mean Spearman 0.23); the seasonal-base cost remained (solar $+6.6\%$ after projection).
\item \textbf{Two base-quality routers} for the projection dose: the first feature turned out not to vary by base and saturated the dose; the second (base backtest error over the best member's) correlates with the projection's cost ($\rho=-0.55$ on test windows, $-0.08$ on development windows) but at equal cost a plain smaller dose gave lower $Q$ in 11/12 cells.
\item \textbf{Learning the MAE corrector after the projection:} worse than projecting after UEC (mean $c$ $-0.017$ vs $-0.042$).
\item \textbf{Parallel surrogate bridges}, ramped weights, and the proximal projection (which only moves along the same accuracy--realism frontier) gave no free gain.
\end{itemize}
The failure region -- accurate but flat bases on strongly periodic series -- is reduced, not removed, by an MAE-fitted stack with the base in its library (three cells, one dataset family each); it is reported as a limitation with its measured cost frontier. The gates and routers above all addressed the projection dose; the stack's loss turned out to matter more.

\section{Claim, limits and Part II}\label{sec:claim}
\textbf{Claim (scoped).} A projection of a long-horizon forecast onto the recent past's value distribution and cycle strengths, mixed in at a fixed strength, is a base-agnostic realism corrector: it halves the distribution error on five different bases at near-zero MAE cost on most real-data bases, composes with a published learned corrector and with forecaster selection, and beats variance rescaling and noise injection; its price is a frontier of MAE cost ($3$--$9\%$ on chaotic series, $2$--$7\%$ on already-accurate flat bases when used alone). On decisions, the evidence is limited: the level-preserving form keeps peak and ramp gains without the storage-sizing loss, the ramp-reserve decision is the one task where it beats rescaling, and time-resolved reserve is a loss (Section~\ref{sec:dec}). The accuracy side is not a contribution of its own on these data: stacking over forecasters is largely selection (the single best member does about as well), Panda adds nothing in the library, and no pipeline here is more accurate than the seasonal mean. The v1 procedure we carry forward is: run the four forecasters, choose with the disagreement fallback (history-free) or the best member (with history), then apply the projection. It reaches $Q\approx0.6$ at a median cost of $+2\%$ MAE against the seasonal mean, and about $-13\%$ against Panda (median).

\textbf{Limits.} The accuracy stages are fitted or tuned on windows of the same datasets (FB's threshold on ETT and weather); the stack was never run on the chaotic systems; there is no end-to-end decision test showing that better $Q$ improves a decision; one Panda checkpoint and one seed for most arms; evaluation windows reused from development (a clean test only for the chaotic systems and the three newer datasets, where nothing was tuned); ETT and weather lack an untouched segment; Chronos only on 8 series per dataset; one UEC-STD adaptation with a self-chosen coefficient grid; ECHO, ELF, $\delta$-Adapter not compared; no end-to-end decision task; spectral and marginal realism are necessary but not sufficient for realistic forecasts (peaks and ramps improve, timing does not).

\textbf{Part II (open).} (1) Clean confirmation of the level-preserving variant and of the decision battery on data never used in development (ETTm and fresh datasets), with a calibrated-margin baseline for peak and duration. (2) Ramp-sensitive decisions (ramping reserves) with level controlled: is the ramp-sizing win real and spectral? (3) The stack or fallback on chaotic systems, and Chronos in the library. (4) A learned residual corrector on the selected forecast. (5) Independent net seeds and a second Panda checkpoint. (6) Why Panda trained only on chaotic systems transfers so little to seasonal data, and whether it can in principle -- the original question.

\newpage
\small
\bibliographystyle{plainnat}
\bibliography{refs}
\end{document}
