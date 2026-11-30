import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
A=pd.read_csv("/home/claude/ls15/out/ls15_rows.csv"); F5=A[A.op=="F5"]; A=A[A.op!="F5"]
idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op): x=idx[(g,b,op)]; y=idx[(g,b,"BASE")]; return ratio(x,y,"mae720")-1, float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
cells=sorted({(g,b) for g,b,_ in idx}); n=len(cells)
v={op:np.array([cq(g,b,op) for g,b in cells]) for op in ("SEL","SELPROJ","EQ","EQPROJ","MEM_base","MEM_ridge","MEM_seas","MEM_net")}
sp=v["SELPROJ"]; best=np.array([min(v[m][i,0] for m in ("MEM_base","MEM_ridge","MEM_seas","MEM_net")) for i in range(n)])
F1=(sp[:,0]<=0.02).sum()>=16 and sp[:,0].max()<=0.05; F2=np.mean(v["SEL"][:,0]<=best+0.02)>=0.7; F3=np.mean(sp[:,1]<=0.8)>=0.85 and sp[:,1].mean()<=0.6
F4=(v["EQ"][:,0].mean()-v["SEL"][:,0].mean())>=0.01
sc=F5.spearman.mean(); sea=[i for i,(g,b) in enumerate(cells) if b=="B2_seasonal" and g in("electricity","traffic","solar")]; F6=all(sp[i,0]<=0.02 for i in sea)
print(f"SELPROJ c<=.02 {(sp[:,0]<=.02).sum()}/{n} max c {sp[:,0].max():+.3f} mean c {sp[:,0].mean():+.4f} meanQ {sp[:,1].mean():.3f} Q<=.8 {np.mean(sp[:,1]<=.8):.2f}")
print(f"SEL mean c {v['SEL'][:,0].mean():+.4f} Q {v['SEL'][:,1].mean():.3f} | EQ c {v['EQ'][:,0].mean():+.4f} Q {v['EQ'][:,1].mean():.3f} | EQPROJ c {v['EQPROJ'][:,0].mean():+.4f} Q {v['EQPROJ'][:,1].mean():.3f}")
print("members mean c:",{m:round(v[m][:,0].mean(),4) for m in v if m.startswith("MEM")}," best-member oracle mean c %+.4f"%best.mean())
print(f"F1 {F1}  F2 {F2} ({np.mean(v['SEL'][:,0]<=best+0.02):.2f})  F3 {F3}  F4 {F4} (diff {v['EQ'][:,0].mean()-v['SEL'][:,0].mean():+.4f})  F5 mean Spearman {sc:.3f}  F6 {F6}")
print("mean w_base",F5.w_base.mean().round(3))
for i,(g,b) in enumerate(cells): print(f"  {g:11s}{b:11s} SELPROJ c {sp[i,0]:+.3f} Q {sp[i,1]:.2f} | SEL c {v['SEL'][i,0]:+.3f} | EQ c {v['EQ'][i,0]:+.3f} | best member c {best[i]:+.3f}")
