import os, numpy as np, pandas as pd
import ls27_run as Q7
from ls27_run import *
CU=5
def lrun(B):  # longest run of True per row
    out=np.zeros(len(B),int); cur=np.zeros(len(B),int)
    for t in range(B.shape[1]): cur=np.where(B[:,t],cur+1,0); out=np.maximum(out,cur)
    return out
def stat(task,Z,x):
    if task=="T1": return Z.max(1)
    if task=="T3": return Sstat(Z)
    if task=="T4": q=np.percentile(x,90,axis=1,keepdims=True); return lrun(Z>q).astype(float)
    if task=="T5": return np.abs(Z[:,24:]-Z[:,:-24]).max(1)
    if task=="T6": W=Z-Z.mean(1,keepdims=True); return W.max(1)-W.min(1)
def cost(task,Z,y,x,cu=CU,r=0.5):
    if task=="T2": Kt=Z+r; return (cu*np.maximum(y-Kt,0)+np.maximum(Kt-y,0)).mean(1)
    f=stat(task,Z,x); t=stat(task,y,x); return cu*np.maximum(t-f,0)+np.maximum(f-t,0)
TASKS=["T1","T2","T3","T4","T5","T6"]
if __name__=="__main__":
    rows=[]
    for dn in DS:
        x,y,grp,me,bt=load(dn); x64=x.astype(np.float64); yt=y.astype(np.float64)[:,384:]; F=fbtail(x64,me,bt); Fa=arms(F,x64); Va=variants(F,x64); Fa["V0"]=Va["V0"]; Fa["V1"]=Va["V1"]
        for a in ("A","D","M","V0","V1"):
            for tk in TASKS:
                for cu in ((5,) if tk!="T2" else (2,5,10)):
                    for r in ((0.5,) if tk!="T2" else (0.0,0.5,1.0)):
                        if cu!=5 and tk!="T2": continue
                        v=cost(tk,Fa[a],yt,x64,cu,r); d=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                        for s,val in d.items(): rows.append(dict(ds=dn,task=tk,arm=a,cu=cu,r=r,series=s,cost=val))
    pd.DataFrame(rows).to_csv("/home/claude/ls22/out/ls28_rows.csv",index=False); print(len(rows))
