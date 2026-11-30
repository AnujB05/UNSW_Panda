import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
A=pd.concat([pd.read_csv("/home/claude/ls13/out/ls13_rows.csv"),pd.read_csv("/home/claude/ls11/out/ls11_rows.csv").query("op=='SEQ'")])
A=A[A.group.isin(["ETT","weather","electricity","traffic","solar"])]
idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op","a"])}
# BASE rows from ls13 (same as ls11)
def ratio(g,b,op,a,m):
    x=idx[(g,b,op,a)]; y=idx[(g,b,"BASE",0.0)]; u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op,a): return ratio(g,b,op,a,"mae720")-1, float(np.sqrt(ratio(g,b,op,a,"psd")*ratio(g,b,op,a,"marg")))
AG=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def front(g,b,op): return sorted([(0.0,1.0)]+[cq(g,b,op,a) for a in AG])
def qat(g,b,op,c0=0.02):
    p=front(g,b,op)
    if p[-1][0]<c0: return p[-1][1]
    return float(np.interp(c0,[q[0] for q in p],[q[1] for q in p]))
def minc(g,b,op): return min(c for c,_ in front(g,b,op))
cells=sorted({(g,b) for g,b in zip(A.group,A.base)})
for op,skip in (("ELF","B3_ridge"),("ANA","B2_seasonal")):
    cs=[(g,b) for g,b in cells if b!=skip]; qo=np.array([qat(g,b,"SEQ") for g,b in cs]); qc=np.array([qat(g,b,op) for g,b in cs])
    mo=np.array([minc(g,b,"SEQ") for g,b in cs]); mc=np.array([minc(g,b,op) for g,b in cs])
    d1=np.mean(qo<=qc-0.05); d2=np.mean(mc<=mo-0.01)
    print(f"== {op} ({len(cs)} cells)\n D1 ours lower Q by>=0.05 at c=+0.02: {d1:.2f} (mean Q ours {qo.mean():.3f} vs {qc.mean():.3f}) -> {d1>=0.8}; competitor lower Q by>=0.05: {np.mean(qc<=qo-0.05):.2f}")
    print(f" D2 best-MAE: stand-in better by>=0.01 in {d2:.2f} of cells -> {d2>=0.5}; mean best c ours {mo.mean():+.4f} vs {mc.mean():+.4f}")
    ok=[];qs=[];ca=[]
    for g,b in cs:
        c0,q0=cq(g,b,op,0.4); k=op+"+OURS"; c1,q1=cq(g,b,k,0.4); ok.append(q1<=0.8 and c1<=c0+0.02); qs.append((q0,q1)); ca.append((c0,c1))
    print(f" D3 composition: Q<=0.8 & c within +0.02 of stand-in alone in {np.mean(ok):.2f} of cells; mean Q {np.mean([q[0] for q in qs]):.3f}->{np.mean([q[1] for q in qs]):.3f}; mean c {np.mean([c[0] for c in ca]):+.4f}->{np.mean([c[1] for c in ca]):+.4f}")
    print(" D4 ds ratios at w=0.4 stand-in/ours (median):", "  ".join(f"{m}: {np.median([ratio(g,b,op,0.4,m)/ratio(g,b,'SEQ',0.4,m) for g,b in cs]):.2f}" for m in ("ds_peak","ds_exc","ds_ramp","ds_f1")))
    print(" cells (Q ours/stand-in at c=.02 ; minc ours/stand-in):")
    for i,(g,b) in enumerate(cs): print(f"   {g:11s}{b:11s} {qo[i]:.2f}/{qc[i]:.2f} ; {mo[i]:+.3f}/{mc[i]:+.3f}")
