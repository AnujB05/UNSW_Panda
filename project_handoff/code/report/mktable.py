import json
st=json.load(open("stats.json"))
def f(x): return f"{x:.2f}" if x<10 else f"{x:.1f}"
def cell(t,key,kind,h):
    d=st[f"{t}|{key}"]
    if kind=="p": m,lo,hi=d[f"p{h}"]
    else: m,lo,hi=d[f"s{h}"]
    s=f"{m:.2f}"
    return ("\\textbf{"+s+"}" if hi<1 else s)
def inv(t,kind,h):  # panda relative to seasonal mean = 1/(seasonal/panda)
    m,lo,hi=st[f"{t}|seasonal_mean"][f"p{h}"]; return f"{1/m:.2f}"
rows=[("Panda (chained, reference)","panda"),("Seasonal mean (hand-set period)","seasonal_mean"),
 ("RO specialist, own type","RO_S"),("RO pooled (ETT+weather)","RO_P"),("RPG specialist","RPG_S"),("RP specialist (Panda anchor)","RP_S"),("RO specialist, equal windows","RO4_S_E"),("RO specialist of other type","RO_X")]
def key(k,t):
    if k=="RO_S": return "RO_S_E" if t=="E" else "RO_S_W"
    if k=="RPG_S": return "RPG_S_E" if t=="E" else "RPG_S_W"
    if k=="RP_S": return "RP_S_E" if t=="E" else "RP_S_W"
    if k=="RO_X": return "RO_S_W" if t=="E" else "RO_S_E"
    return k
L=[]
for name,k in rows:
    cells=[]
    for t in "EW":
        kk=key(k,t)
        if kk=="RO4_S_E" and t=="W": cells+=["--"]*6; continue
        if k=="panda":
            cells+=["1","1",inv(t,"s",336),inv(t,"s",720)]
        elif k=="seasonal_mean":
            cells+=[f"{st[f'{t}|seasonal_mean']['p336'][0]:.2f}",f"{st[f'{t}|seasonal_mean']['p720'][0]:.2f}","1","1"]
        else:
            cells+=[cell(t,kk,"p",336),cell(t,kk,"p",720),cell(t,kk,"s",336),cell(t,kk,"s",720)]
        sp=st[f"{t}|{kk}"]["spread"]*st[f"{t}|panda"]["spread"] if k!="panda" else None
        cells+=[]
    L.append((name,cells))
# spread (absolute std ratio vs truth) from analyse2 output
spread={"panda":(0.18,0.47),"seasonal_mean":(0.75,0.82),"RO_S":(0.41,0.63),"RO_P":(0.38,0.59),"RPG_S":(0.49,0.67),"RP_S":(0.65,0.79),"RO4_S_E":(None,None),"RO_X":(0.25,0.32)}
out=[]
for (name,cells),(n2,k) in zip(L,rows):
    sE,sW=spread.get(k,(None,None))
    if k=="RO4_S_E": sE,sW=0.42,None
    c=cells[:4]+[f"{sE:.2f}" if sE is not None else "--"]+cells[4:8]+[f"{sW:.2f}" if sW is not None else "--"]
    out.append(name+" & "+" & ".join(c)+" \\\\")
open("tab_main.tex","w").write("\n".join(out)+"\n"); print("\n".join(out))
