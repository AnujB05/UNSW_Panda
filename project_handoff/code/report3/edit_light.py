s=open('main.tex').read()
a=s.index(r"\textbf{The story so far.}"); b=s.index(r"\section{Background}")
story=r"""\textbf{The story so far.}
\begin{enumerate}
\item Chained Panda is beaten by a simple seasonal average at long horizons on ETT and weather.
\item A small net trained on its own rollouts closes the gap (about 13\% lower error than Panda). On ETT and weather it does not need Panda's forecast; on chaotic series the reverse holds (E5).
\item Net forecasts are too smooth: they vary less than the real series. A learned denoiser did not fix this. A training-free reshaping step, which matches the forecast to the value distribution and cycle strengths of the recent past, does, at some cost in point accuracy.
\item Reshaping works well on chaotic series and only partly on ETT and weather.
\end{enumerate}
\textbf{Still open:} the accuracy cost; the future's average level, which the past does not predict; choosing the method per series type; comparison with published correctors; tests on untouched data and a second forecaster (Section~\ref{sec:road}).

"""
s=s[:a]+story+s[b:]
a=s.index(r"\textbf{E5. Chaotic series"); b=s.index(r"\textbf{Caveats.}")
e5=r"""\textbf{E5. Chaotic series, denoising and reshaping} (development data, one seed). ``Realism error'' is how far a forecast's value distribution and cycle strengths are from the truth, relative to the net's own forecast ($=1$; lower is better). ``Accuracy cost'' is the extra MAE at horizon 720.
\begin{itemize}
\item \emph{Panda is essential on chaotic series} (42 systems): the net adds no accuracy over Panda (ratio $1.00$ at $h{=}336/720$) and a net without Panda is $1.3\times$ worse. Panda's forecast varies only $0.31$ as much as the truth.
\item \emph{Learned denoising did not help.} A light refiner leaves realism unchanged and costs 3--10\% accuracy; samplers cost up to 30\% for little gain; sampling from noise made the value distribution $3.1\times$ worse. This does not show that no learned method could work (small nets, one seed).
\item \emph{Reshaping works on chaotic series.} Keeping Panda's timing but matching the past's distribution and cycles costs 13\% accuracy and cuts realism error to $0.19$ (values) and $0.60$ (cycles); random timing costs 28--29\%.
\item \emph{It helps less elsewhere.} ETT: errors $0.80$ (values) and $0.27$ (cycles) for $+4\%$ accuracy cost. Weather: only values improve ($0.84$), and variation overshoots unless the recent 256 steps are used.
\item \emph{Mixing} the net's and the reshaped forecast with a weight per type gives (accuracy change; realism error): chaotic $+6.0\%$; $0.50$, ETT $-1.0\%$; $0.62$, weather $-0.3\%$; $0.81$. Other ways of combining them did not beat this.
\item \emph{Upper bound.} Reshaping toward the true future's statistics (a leak) would cut realism error to $0.25$, $0.13$, $0.22$, mostly via the future's average level, which the past did not predict better than a constant guess.
\end{itemize}
\emph{Result:} reshaping plus a per-type mix replaces the learned denoiser; whether it beats published correctors (e.g.\ ECHO, ELF) is untested.\\
"""
s=s[:a]+e5+s[b:]
open('main.tex','w').write(s)
