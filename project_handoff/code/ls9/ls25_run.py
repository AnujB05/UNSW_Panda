import os, numpy as np, pandas as pd
import ls24_run as Q4
from ls24_run import *
TAU=0.2644; RATIOS=(2,5,10); RS=(0.0,0.5,1.0); DSP=("electricity","traffic","solar"); DSD=("ETTh1","ETTh2","weather")
def fbtail(x64,me,bt):
    F={k:me[k][:,384:768].astype(np.float64) for k in K}; truth=x64[:,384:512]; eps=1e-6*np.maximum(x64.std(1),1e-3)+1e-12
    m=np.nan_to_num(np.stack([np.abs(bt[k]-truth).mean(1) for k in K]),nan=1e6); w=(1/(m+eps))**2; w=w/w.sum(0); BT=sum(w[i][:,None]*F[k] for i,k in enumerate(K))
    return np.where((dis(x64,me)>TAU)[:,None],F["seas"],BT)
def arms(F,x64):
    Cc=L.comps_from_ctx(x64); P=L.arm_projection(F,Cc,Cc,"000a").astype(np.float64); C=0.6*F+0.4*P; mu=F.mean(1,keepdims=True); sF=np.maximum(F.std(1,keepdims=True),1e-6); sC=C.std(1,keepdims=True)
    D=mu+(sC/sF)*(F-mu); den=np.where(np.abs(F.max(1,keepdims=True)-mu)<1e-6,1e-6,F.max(1,keepdims=True)-mu); s=np.clip((C.max(1,keepdims=True)-mu)/den,0.25,8); M=mu+s*(F-mu)
    rng=np.random.default_rng(0); N=F+rng.standard_normal(F.shape)*np.sqrt(np.maximum(sC**2-F.std(1,keepdims=True)**2,0)); return {"A":F,"C":C,"D":D,"M":M,"N":N}
def costs(Fa,y,cu):
    out={}; P=y.max(1)
    for a,F in Fa.items(): K_=F.max(1); out[("peak",a,cu,0)]=cu*np.maximum(P-K_,0)+np.maximum(K_-P,0)
    for a,F in Fa.items():
        for r in RS: Kt=F+r; out[("res",a,cu,r)]=(cu*np.maximum(y-Kt,0)+np.maximum(Kt-y,0)).mean(1)
    return out
if __name__=="__main__":
    rows=[]
    for dn in DSP+DSD:
        x,y,grp,me,bt=load(dn); x64=x.astype(np.float64); yt=y[:,384:].astype(np.float64)
        bases={"FB":fbtail(x64,me,bt),"panda":me["panda"][:,384:768].astype(np.float64),"seas":me["seas"][:,384:768].astype(np.float64)}
        for bn,F in bases.items():
            Fa=arms(F,x64); Fa["O"]=yt
            for cu in RATIOS:
                for (task,a,c,r),v in costs(Fa,yt,cu).items():
                    d=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                    for s,val in d.items(): rows.append(dict(ds=dn,base=bn,task=task,arm=a,cu=c,r=r,series=s,cost=val))
    D=pd.DataFrame(rows); D.to_csv("/home/claude/ls22/out/ls25_rows.csv",index=False); print(len(D))
