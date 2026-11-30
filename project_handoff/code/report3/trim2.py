s=open('main.tex').read()
import re
a=s.index(r"\emph{Result:} reshaping"); b=s.index(r"\section{Progress")
s=s[:a]+r"""\textbf{Caveats.} 49 series, 8 overlapping windows each (CIs optimistic); one Panda checkpoint; chaotic and reshaping results are development data, one seed; ETT and weather test windows were reused during development, so they are not a clean held-out set.

"""+s[b:]
for o,n in [("Gap, rollout net, Panda input, per-type vs.\\ pooled & Complete & E0--E3: the gap exists; rollout training closes it; per-type nets add a little.","Gap and rollout net & Complete & E0--E3: rollout training closes the gap."),
("More seeds; first-chunk baseline & In progress & Are margins stable? Is the gain from rollout training or from size?","More seeds & In progress & Are margins stable?"),
("Learned refiner (M4) & Done, did not help &","Learned refiner & Done: no gain &"),
("Chaotic data & Done (development) &","Chaotic data & Done &"),
("Fair comparison and tests & Next &","Fair comparison & Next &"),
("Router (M3) & Next &","Router & Next &")]:
    assert o in s,o; s=s.replace(o,n)
open('main.tex','w').write(s)
