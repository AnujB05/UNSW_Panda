s=open('main.tex').read()
def rep(start,end,new,incl_end=False):
    global s
    a=s.index(start); b=s.index(end,a)
    s=s[:a]+new+s[b:]

# Intro + background
rep(r"\section{Introduction}", r"\section{The gap",
r"""\section{Introduction}
Pretrained forecasting models such as Chronos \cite{ansari2024chronos}, TimesFM \cite{das2024timesfm} and \emph{Panda} \cite{lai2026panda} can forecast new series without retraining, but only a fixed number of steps ahead. For longer forecasts, the model's own predictions are fed back in as input (\emph{chaining}), and small errors build up. Long forecasts matter, for example in weather \cite{bauer2015nwp,lam2023graphcast} and power planning \cite{hong2016load}.

\textbf{Question.} Can long forecasts from a pretrained model be made reliable on real data, and if not, why? \textbf{Approach.} Train a small corrector network on the model's own long forecasts, one per type of series, and then fix the forecast's overall shape.

\textbf{What we found so far.}
\begin{enumerate}
\item On real data (ETT, weather), chained Panda is beaten by a simple seasonal average at long horizons.
\item A small network trained on its own long forecasts closes this gap (about 13\% lower error than Panda).
\item Its forecasts are too smooth: they vary much less than the real series. A learned denoiser did not fix this. A simple fixed step that reshapes the forecast to match the recent past does, at some cost in accuracy.
\item This works well on chaotic series and only partly on ETT and weather.
\end{enumerate}
\textbf{Still open:} reducing the accuracy cost; predicting the future's average level; comparison with published methods; tests on untouched data and on a second pretrained model (Section~\ref{sec:road}).

\section{Background}
\begin{itemize}
\item \textbf{Pretrained forecasters.} Chronos and TimesFM are trained on many real-world series. Panda \cite{lai2026panda} is trained only on simulated chaotic systems, yet forecasts unseen chaotic systems well \cite{zhang2025zeroshot,gilpin2021chaos}.
\item \textbf{Simple baselines are strong.} Simple linear models often match deep models on long-horizon benchmarks such as ETT and weather \cite{zeng2023dlinear}.
\item \textbf{Compounding error.} Models trained on clean inputs drift when fed their own outputs. Known remedies include scheduled sampling \cite{bengio2015scheduled} and DAgger \cite{ross2011dagger}; iterative refinement helps long physics-model rollouts \cite{lippe2023pderefiner}.
\item \textbf{Accuracy vs.\ realism.} Averaging forecasts gives low error but over-smooth curves. Surrogate-data methods such as IAAFT \cite{schreiber1996iaaft} keep the value distribution and cycle strengths of a series but are poor point forecasts. The two goals trade off \cite{blau2018perception}.
\end{itemize}

""")

# Section 3
rep(r"\textbf{Why Panda on non-chaotic series?}", r"\begin{figure}[htbp]"+"\n"+r"\centering\includegraphics",
r"""\textbf{Why test Panda on non-chaotic series?} Panda is trained on chaotic systems, and the question is whether what it learns transfers to everyday series. ETT and weather are standard long-horizon benchmarks \cite{zhou2021informer,wu2021autoformer}. We do not claim Panda should win; we ask how much a small correction recovers.

\textbf{Setup.} ETT (four datasets, 28 series) and weather (21 series). The model sees 512 steps and forecasts 768 steps ahead, in 6 chained chunks of 128. Error is MAE, scaled by each series' variation; 95\% confidence intervals come from resampling series. The \emph{seasonal mean} baseline averages the last three cycles (the cycle length is given to it) \cite{hyndman2021fpp3}.

""")
rep(r"\textbf{Finding 0.}", r"\section{Method}",
r"""\textbf{Finding.} The seasonal mean has lower error than Panda: ETT $0.92$ [0.88, 0.96] at 336 steps and $0.91$ [0.87, 0.95] at 720; weather $0.90$ and $0.86$ (ratios, below 1 = better). Panda wins only at short weather horizons. \textbf{Possible causes} (not yet separated): Panda never saw seasonal data in training; errors compound when chained; the baseline is told the cycle length.

""")

# Method
rep(r"\section{Method}", r"\begin{figure}[htbp]"+"\n"+r"\centering"+"\n"+r"\begin{tikzpicture}",
r"""\section{Method}
\textbf{Idea.} Keep Panda, add a small network trained to stay accurate \emph{when chained}, pick the right network for each type of series (the router), and finally adjust the forecast so it varies like a real series (Figure~\ref{fig:pipe}).

""")
rep(r"\textbf{Chaining and rollout loss.}", r"\section{Experiments}",
r"""\textbf{Training on its own long forecasts.} A normal forecaster is trained on clean inputs but at test time receives its own predictions. Instead, we train the small network by chaining it for $K{=}3$ chunks during training, so it learns from the inputs it will actually see at test time (Eq.~\ref{eq:ro}; $\hat c_k$ is the input after $k{-}1$ chained chunks).
\begin{equation}\label{eq:ro}
\mathcal{L}_{\mathrm{roll}}(\theta)=\tfrac1K\textstyle\sum_{k=1}^{K}\E\big\|f_\theta(\hat c_k)-y_k\big\|_1 .
\end{equation}
\begin{itemize}
\item \textbf{Panda.} Used chunk by chunk, chained. Repeated runs differ by about 0.6\%, so differences below about 3\% are not interpreted.
\item \textbf{Rollout net.} A small transformer (248k parameters) trained as above. Variants differ in whether Panda's forecast is given to it as input.
\item \textbf{Router.} One net per series type (ETT, weather) versus one shared net. Types are first given as labels; later a classifier decides from the recent past only (cycle strength, smoothness, etc.), so no future information leaks in.
\item \textbf{Fixing the forecast's shape.} Averaging-type forecasts are smoother than reality: the better the point forecast, the flatter it tends to be, and an uncorrelated random draw would double the squared error \cite{blau2018perception}. We first tried a learned denoiser \cite{lippe2023pderefiner,karras2022edm}; it was beaten by a fixed \emph{reshaping} step (E5). For steps 385--768, the forecast $R$ is adjusted so that its value distribution and the strength of each cycle match the recent past \cite{schreiber1996iaaft}, keeping $R$'s timing of ups and downs. Call the result $P$. The output is the mix $(1-\alpha)R+\alpha P$, with $\alpha$ chosen per series type.
\item \textbf{Measures.} MAE ratios with confidence intervals at 336 and 720 steps; $\rho$, how much the forecast varies compared with the truth ($1$ = same); and psd, the distance between forecast and true cycle strengths (lower is better).
\end{itemize}

""")
s=s.replace(r"\caption{Pipeline. The router picks a type-specific net; the net (optionally given Panda's forecast) is rolled out chunk by chunk, each chunk is refined, and the refined chunk is fed back as context. In the tested design a reshaping step, mixed with the net's forecast, replaces the learned refiner on the long rollout (M4).}",
r"\caption{Pipeline. The router picks a net for the series type; the net forecasts chunk by chunk, feeding its own output back. Finally the forecast is reshaped to match the recent past (learned refiners did not help).}")
s=s.replace("distribution stage\\\\(refiner / projection)","reshaping\\\\step")
s=s.replace("type specialist\\\\corrector $r_\\tau$\\\\(0.25M params)","small net\\\\for this type")
s=s.replace("base forecaster $F$\\\\(Panda)","Panda")
s=s.replace("router\\\\(oracle $\\to$\\\\runtime classifier)","router")
s=s.replace("chain $K$ chunks\\\\of $H{=}128$\\\\own preds fed back","chain chunks\\\\of 128 steps")
s=s.replace("context $c$\\\\(512 steps)","context\\\\(512 steps)")
s=s.replace("contexts $\\hat c_k$","own outputs fed back")

# Experiments baselines
rep(r"\textbf{Baselines and why they matter.}", r"Each step below builds",
r"""\textbf{Comparisons.}
\begin{itemize}
\item \textbf{Hold-last-value}: repeat the last value. A forecaster that loses to it adds nothing.
\item \textbf{Seasonal mean}: the standard benchmark for seasonal data \cite{hyndman2021fpp3}; hard to beat at long horizons (Table~\ref{tab:main}).
\item \textbf{Linear model (AR(16) ridge)} \cite{zeng2023dlinear}: a deep correction should beat a linear one.
\item \textbf{Panda} \cite{lai2026panda}, the model being improved, and \textbf{IAAFT hand-off} \cite{schreiber1996iaaft}: Panda for 384 steps, then a surrogate series, as a reference for the cycle strength a reshaping method can reach.
\end{itemize}
""")
s=s.replace(r"Each step below builds on the previous one. Results are series-level MAE ratios (below 1 is better; CIs by bootstrap over series; rollout nets: mean of 2 seeds, others 1 seed).",r"Results are MAE ratios (below 1 is better). Rollout nets: mean of 2 training runs; others 1.")
s=s.replace(r"$\rho$: spread ratio at steps 336--768 (truth $=1$)",r"$\rho$: how much the forecast varies compared with the truth (1 = same)")

# E1-E4
rep(r"\textbf{E1. Training on rollouts", r"\textbf{E5.",
r"""\textbf{E1. Training on its own forecasts closes the gap.} The rollout net beats Panda on both types (ETT $0.88/0.87$, weather $0.86/0.87$ at 336/720 steps; confidence intervals below 1; most series improve) and beats the seasonal mean on ETT. On weather it only matches the seasonal mean, which is almost exact on 3 near-periodic series. \emph{Next:} see whether a seasonal input removes this.\\
\textbf{E2. Panda's forecast is not needed for this gain.} Giving the net Panda's forecast does not help: the Panda-anchored net is only as good as Panda on ETT ($1.00/0.99$), and the ridge-anchored net is within 2\% of the plain rollout net. Using the same amount of data changes results by only 2\%. So the gain comes from the training method. On chaotic data the picture reverses (E5).\\
\textbf{E3. One net per type helps a little.} A shared net is about 2.6\% worse than per-type nets; a net trained on the wrong type is no better than Panda (up to 12\% worse). A router is therefore worth having.\\
\textbf{E4. Forecasts are still too smooth.} All forecasts vary less than the truth ($\rho$ 0.4--0.8; Panda 0.18 on ETT), and their cycle strengths are off (psd: ETT Panda 3.2, rollout net 2.1, seasonal mean 1.1). The net that matches the cycles best has the worst error, so accuracy and realism trade off. E5 tests fixes.\\
""")

# E5 lead
s=s.replace(r"\textbf{E5. Chaotic series, denoising and reshaping} (development data, one seed). ``Realism error'' is how far a forecast's value distribution and cycle strengths are from the truth, relative to the net's own forecast ($=1$; lower is better). ``Accuracy cost'' is the extra MAE at horizon 720.",
r"\textbf{E5. Chaotic series, denoising and reshaping} (development data, one run). ``Realism error'' is how far a forecast's value distribution and cycle strengths are from the truth, relative to the net's own forecast ($=1$; lower is better). ``Accuracy cost'' is the extra error at 720 steps.")
open('main.tex','w').write(s)
