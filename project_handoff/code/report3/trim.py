s=open('main.tex').read()
a=s.index(r"\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}p{2.3cm}")
b=s.index(r"\end{tabularx}")+len(r"\end{tabularx}")
t=r"""\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}p{3.2cm} >{\raggedright\arraybackslash}p{2.2cm} >{\raggedright\arraybackslash}X@{}}
\toprule
Step & Status & Question / result\\
\midrule
Gap, rollout net, Panda input, per-type vs.\ pooled & Complete & E0--E3: the gap exists; rollout training closes it; per-type nets add a little.\\
More seeds; first-chunk baseline & In progress & Are margins stable? Is the gain from rollout training or from size?\\
Learned refiner (M4) & Done, did not help & Replaced by training-free reshaping mixed with the net's forecast (E5).\\
Chaotic data & Done (development) & Panda stays strong; reshaping makes forecasts realistic at about 13\% accuracy cost.\\
Router (M3) & Next & Oracle vs.\ pooled vs.\ runtime classifier; expected gain $\lesssim3\%$ here.\\
Open problems & Next & Reduce the accuracy cost; predict the future's average level on ETT and weather.\\
Fair comparison and tests & Next & Match published correctors (ECHO, ELF) on accuracy and beat them on realism; untouched data; a second forecaster (Chronos).\\
\bottomrule
\end{tabularx}"""
s=s[:a]+t+s[b:]
s=s.replace(r"A light refiner leaves realism unchanged and costs 3--10\% accuracy; samplers cost up to 30\% for little gain; sampling from noise made the value distribution $3.1\times$ worse. This does not show that no learned method could work (small nets, one seed).",r"A light refiner leaves realism unchanged and costs 3--10\% accuracy; samplers cost up to 30\% for little gain. This does not show that no learned method could work (small nets, one seed).")
s=s.replace(r" Other ways of combining them did not beat this.","")
open('main.tex','w').write(s)
