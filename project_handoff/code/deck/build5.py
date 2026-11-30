import re
s=open('flora_deck_v4.tex').read()
pre=s[:s.index('\\begin{document}')+len('\\begin{document}')]
pre=re.sub(r"Supervisors: Prof\.\\ Flora Salim, Dr\.\\ Toan Nguyen","Supervisor: Prof.\\\\ Flora Salim",pre)
assert "Toan" not in pre, pre
body=open('body5.tex').read()
open('flora_deck_v5.tex','w').write(pre+body)
