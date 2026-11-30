import numpy as np, pandas as pd
from scipy.stats import spearmanr
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
A=pd.read_csv("/home/claude/ls17/out/ls17_rows.csv"); G3=A[A.op=="G3"]; A=A[A.op!="G3"]
idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op","a"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op,a=0.0): x=idx[(g,b,op,a)]; y=idx[(g,b,"BASE",0.0)]; return ratio(x,y,"mae720")-1, float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
cells=sorted({(g,b) for g,b,_,_ in idx}); dev=[c for c in cells if c[0] in("ETT","weather")]; test=[c for c in cells if c not in dev]
AF=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def front(g,b): return sorted([(0.0,cq(g,b,"SEL")[1])]+[cq(g,b,"FIX",a) for a in AF])   # anchor = SEL itself
def qf(g,b,c0):
    # frontier relative to base; anchor at a=0 is SEL (c,Q)
    p=sorted([cq(g,b,"SEL")[::1][:2]]+[cq(g,b,"FIX",a) for a in AF]); xs=[q[0] for q in p]; ys=[q[1] for q in p]
    if c0<=xs[0]: return ys[0]
    if c0>=xs[-1]: return ys[-1]
    return float(np.interp(c0,xs,ys))
grid=[(am,t) for am in (0.4,0.6) for t in (0,1,2)]
st={}
for am,t in grid:
    v=[cq(g,b,f"ROUTE_{am}_{t}") for g,b in dev]; st[(am,t)]=(np.mean([x[0] for x in v]),max(x[0] for x in v),np.mean([x[1] for x in v]))
ok=[k for k,v in st.items() if v[0]<=0 and v[1]<=0.03]; sel=min(ok,key=lambda k:st[k][2]) if ok else min(st,key=lambda k:st[k][0])
print("dev stats:"); 
for k,v in st.items(): print("  ",k,"c %.4f maxc %.3f Q %.3f"%v, "QUAL" if k in ok else "")
print("selected",sel)
op=f"ROUTE_{sel[0]}_{sel[1]}"; c=np.array([cq(g,b,op)[0] for g,b in test]); q=np.array([cq(g,b,op)[1] for g,b in test])
fx=np.array([cq(g,b,"FIX",0.4) for g,b in test]); sl=np.array([cq(g,b,"SEL") for g,b in test])
qfr=np.array([qf(g,b,ci) for (g,b),ci in zip(test,c)])
G1=(c<=0.02).sum()>=11 and c.max()<=0.04; G2=np.mean(q<=0.8)>=0.85 and q.mean()<=fx[:,1].mean()+0.05
t3=G3[G3.group.isin(["electricity","traffic","solar"])]; rho=spearmanr(t3.e,t3.lr).correlation; G3ok=rho<=-0.2
G4=(fx[:,0].mean()-c.mean())>=0.01 and G2; G5=np.mean(q<=qfr-0.02)>=0.6
print(f"TEST ROUTER: c<=.02 {(c<=.02).sum()}/12 max {c.max():+.3f} mean c {c.mean():+.4f} meanQ {q.mean():.3f} Q<=.8 {np.mean(q<=.8):.2f}")
print(f"  FIX a=.4: mean c {fx[:,0].mean():+.4f} meanQ {fx[:,1].mean():.3f} | SEL only: c {sl[:,0].mean():+.4f} Q {sl[:,1].mean():.3f}")
sea=[i for i,(g,b) in enumerate(test) if b=="B2_seasonal"]; G6=all(c[i]<=0.02 for i in sea)
print(f"G6 {G6}  seasonal-base c:",[round(c[i],3) for i in sea]); print(f"G1 {G1}  G2 {G2}  G3 rho {rho:+.3f} -> {G3ok}  G4 {G4}  G5 {G5} ({np.mean(q<=qfr-0.02):.2f})")
for i,(g,b) in enumerate(test): print(f"  {g:11s}{b:11s} ROUTE c {c[i]:+.3f} Q {q[i]:.2f} | FIX.4 c {fx[i,0]:+.3f} Q {fx[i,1]:.2f} | SEL c {sl[i,0]:+.3f} | frontierQ {qfr[i]:.2f}")
print("dev rho (diagnostic):",round(spearmanr(G3[G3.group.isin(['ETT','weather'])].e,G3[G3.group.isin(['ETT','weather'])].lr).correlation,3))
