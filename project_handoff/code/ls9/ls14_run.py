import os, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls14/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls8b_lib as L, ls10_run as R, ls11_run as R11
C10="/home/claude/ls10/out/ck/"; OUT="/home/claude/ls14/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True)
WS=[0.2,0.4,0.6,0.8]; AS=[0.2,0.3,0.4,0.5]
def log(*a): print(*a,flush=True)
def one(rows,g,base,Pb,x,y,grp,RID,SEA):
    f=CK+f"rows_{g}_{base}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); return
    t0=time.time(); r=[]; x=x.astype(np.float64); y=y.astype(np.float64); Pb=Pb.astype(np.float64); Rt=Pb[:,384:]; head=Pb[:,:384]; Cc=L.comps_from_ctx(x)
    R.add(r,g,base,"BASE",0,Pb,y,x,grp)
    for pn,Z in (("ridge",RID),("seasonal",SEA),("mix2",0.5*(RID+SEA))):
        Zt=Z[:,384:].astype(np.float64)
        for w in WS:
            T=(1-w)*Rt+w*Zt; P=L.arm_projection(T,Cc,Cc,"000a").astype(np.float64)
            for a in AS: R.add(r,g,base,f"COMBO_{pn}_{w}_{a}",0,np.concatenate([head,(1-a)*T+a*P],1),y,x,grp)
            R.add(r,g,base,f"PART_{pn}_{w}",0,np.concatenate([head,T],1),y,x,grp)
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  {g}/{base} {time.time()-t0:.0f}s")
if __name__=="__main__":
    rows=[]
    for g in ("ETT","weather","electricity","traffic","solar"):
        x,y,grp,Pc,ex=R.load_group(g); ch={"B1_panda":Pc}; ch.update(R11.chains(g,x)); RID=np.load(C10+f"ridge_{g}.npy"); SEA=np.load(C10+f"seas_{g}.npy"); log(f"[{g}]")
        for b,P in ch.items(): one(rows,g,b,P,x,y,grp,RID,SEA)
        f=C10+f"chronos/chronos_{g}.npy"
        if os.path.exists(f): sel=np.load(C10+f"chronos/sel_{g}.npy"); one(rows,g,"B5_chronos",np.load(f),x[sel],y[sel],grp[sel],RID[sel],SEA[sel])
    pd.DataFrame(rows).to_csv(OUT+"ls14_rows.csv",index=False); log("DONE")
