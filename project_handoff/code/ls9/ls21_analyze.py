import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
A18=pd.read_csv("/home/claude/ls18/out/ls18_rows.csv"); B=A18[(A18.op=="BASE")&A18.group.isin(["electricity","traffic","solar"])].assign(a=0.0)
A19=pd.read_csv("/home/claude/ls19/out/ls19_rows.csv"); A21=pd.read_csv("/home/claude/ls21/out/ls21_rows.csv"); A21=A21[A21.op=="JOINT"]
A=pd.concat([A19[A19.op.isin(["STACK","STACK_OURS"])],A21]).assign(a=0.0); idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op"])}; bidx={k:d.set_index("series") for k,d in B.groupby(["group","base"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op): x=idx[(g,b,op)]; y=bidx[(g,b)]; return ratio(x,y,"mae720")-1, float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
cells=sorted({(g,b) for g,b,_ in idx}); v={op:np.array([cq(g,b,op) for g,b in cells]) for op in ("STACK","STACK_OURS","JOINT")}
for op in v: print(f"{op:11s} mean c {v[op][:,0].mean():+.4f} mean Q {v[op][:,1].mean():.3f} Q<=.8 {np.mean(v[op][:,1]<=.8):.2f}")
J1=(v["STACK_OURS"][:,0].mean()-v["JOINT"][:,0].mean())>=0.01 and v["JOINT"][:,1].mean()<=v["STACK_OURS"][:,1].mean()+0.05
J2=np.mean(v["JOINT"][:,1]<=.8)>=.85; J3=np.mean(v["JOINT"][:,0]<=v["STACK"][:,0]+0.02)>=.75
sea=[i for i,(g,b) in enumerate(cells) if b=="B2_seasonal"]; J4=all(v["JOINT"][i,0]<=0.05 for i in sea)
print(f"J1 {J1} (c diff {v['STACK_OURS'][:,0].mean()-v['JOINT'][:,0].mean():+.4f}, Q diff {v['JOINT'][:,1].mean()-v['STACK_OURS'][:,1].mean():+.3f})  J2 {J2}  J3 {J3} ({np.mean(v['JOINT'][:,0]<=v['STACK'][:,0]+0.02):.2f})  J4 {J4} seasonal c {[round(v['JOINT'][i,0],3) for i in sea]}")
print("\ncell: JOINT c,Q | STACK+OURS c,Q | STACK c,Q")
for i,(g,b) in enumerate(cells): print(f"  {g:11s}{b:11s} {v['JOINT'][i,0]:+.3f},{v['JOINT'][i,1]:.2f} | {v['STACK_OURS'][i,0]:+.3f},{v['STACK_OURS'][i,1]:.2f} | {v['STACK'][i,0]:+.3f},{v['STACK'][i,1]:.2f}")
print(pd.concat([pd.read_csv(f"/home/claude/ls21/out/ck/info_{d}.csv") for d in ("solar",)]).round(3).to_string())
C=pd.read_csv("/home/claude/ls21/out/ls21_control_rows.csv").assign(a=0.0)
idx2={k:d.set_index("series") for k,d in C.groupby(["group","base","op"])}; idx.update(idx2)
for op in ("L1STACK","L1STACK_OURS"):
    v[op]=np.array([cq(g,b,op) for g,b in cells]); print(f"CONTROL {op:13s} mean c {v[op][:,0].mean():+.4f} mean Q {v[op][:,1].mean():.3f} Q<=.8 {np.mean(v[op][:,1]<=.8):.2f}")
print("JOINT vs L1STACK_OURS: c diff %+.4f  Q diff %+.3f  | seasonal c L1STACK_OURS:"%(v['L1STACK_OURS'][:,0].mean()-v['JOINT'][:,0].mean(), v['JOINT'][:,1].mean()-v['L1STACK_OURS'][:,1].mean()),[round(v['L1STACK_OURS'][i,0],3) for i in sea])
for i,(g,b) in enumerate(cells): print(f"  {g:11s}{b:11s} L1STACK_OURS {v['L1STACK_OURS'][i,0]:+.3f},{v['L1STACK_OURS'][i,1]:.2f} | L1STACK {v['L1STACK'][i,0]:+.3f},{v['L1STACK'][i,1]:.2f}")
