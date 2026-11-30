import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
A18=pd.read_csv("/home/claude/ls18/out/ls18_rows.csv"); A18=A18[A18.group.isin(["electricity","traffic","solar"])]
A19=pd.read_csv("/home/claude/ls19/out/ls19_rows.csv"); A=pd.concat([A18[(A18.op!="OURS")|(A18.a==0.4)].assign(a=lambda d:0.0),A19.assign(a=0.0)])
A=A[A.op!="BASE"].copy(); B=A18[A18.op=="BASE"]; B=B.assign(a=0.0)
idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op"])}; bidx={k:d.set_index("series") for k,d in B.groupby(["group","base"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op): x=idx[(g,b,op)]; y=bidx[(g,b)]; return ratio(x,y,"mae720")-1, float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
cells=sorted({(g,b) for g,b,_ in idx}); n=len(cells); ops=["UEC","OURS","UEC_OURS","STACK","STACK_OURS","PROJ_UEC"]
v={op:np.array([cq(g,b,op) for g,b in cells]) for op in ops}
print("mean c / mean Q over",n,"cells:"); [print(f"  {op:11s} c {v[op][:,0].mean():+.4f}  Q {v[op][:,1].mean():.3f}  Q<=.8 {np.mean(v[op][:,1]<=.8):.2f}") for op in ops]
V1=v["STACK"][:,0].mean()<=v["UEC"][:,0].mean()+0.01
V2=np.mean(v["STACK_OURS"][:,1]<=.8)>=.85 and np.mean(v["STACK_OURS"][:,0]<=v["STACK"][:,0]+0.02)>=.75
V3=(v["UEC_OURS"][:,0].mean()-v["STACK_OURS"][:,0].mean())>=0.01 and v["STACK_OURS"][:,1].mean()<=v["UEC_OURS"][:,1].mean()+0.05
sea=[i for i,(g,b) in enumerate(cells) if b=="B2_seasonal"]
W1=(v["UEC_OURS"][:,0].mean()-v["PROJ_UEC"][:,0].mean())>=0.01 and np.mean(v["PROJ_UEC"][:,1]<=.8)>=.8; W2=all(v["PROJ_UEC"][i,0]<=0.02 for i in sea); W3=(v["PROJ_UEC"][:,1].mean()-v["OURS"][:,1].mean())>=0.10
print(f"V1 {V1} (STACK-UEC mean c {v['STACK'][:,0].mean()-v['UEC'][:,0].mean():+.4f})  V2 {V2} (Q<=.8 {np.mean(v['STACK_OURS'][:,1]<=.8):.2f}, c within +.02 of STACK {np.mean(v['STACK_OURS'][:,0]<=v['STACK'][:,0]+.02):.2f})  V3 {V3} (c diff {v['UEC_OURS'][:,0].mean()-v['STACK_OURS'][:,0].mean():+.4f}, Q diff {v['STACK_OURS'][:,1].mean()-v['UEC_OURS'][:,1].mean():+.3f})")
print(f"W1 {W1} (c diff vs UEC_OURS {v['UEC_OURS'][:,0].mean()-v['PROJ_UEC'][:,0].mean():+.4f}, Q<=.8 {np.mean(v['PROJ_UEC'][:,1]<=.8):.2f})  W2 {W2} (seasonal c: {[round(v['PROJ_UEC'][i,0],3) for i in sea]})  W3 {W3} (Q diff vs OURS {v['PROJ_UEC'][:,1].mean()-v['OURS'][:,1].mean():+.3f})")
print("\ncell: STACK c,Q | STACK+OURS c,Q | UEC+OURS c,Q | PROJ->UEC c,Q")
for i,(g,b) in enumerate(cells): print(f"  {g:11s}{b:11s} {v['STACK'][i,0]:+.3f},{v['STACK'][i,1]:.2f} | {v['STACK_OURS'][i,0]:+.3f},{v['STACK_OURS'][i,1]:.2f} | {v['UEC_OURS'][i,0]:+.3f},{v['UEC_OURS'][i,1]:.2f} | {v['PROJ_UEC'][i,0]:+.3f},{v['PROJ_UEC'][i,1]:.2f}")
