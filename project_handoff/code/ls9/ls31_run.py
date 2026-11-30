import os, numpy as np, pandas as pd, time
import ls28_run as Q8
from ls28_run import *
import ls29_run as Q9
from ls29_run import load29
from ls30_run import cm_arms
O31="/home/claude/ls31/"; os.makedirs(O31,exist_ok=True); K_=50; CUS=(1,2,5,10,20); T8S=["T1","T3","T4","T5","T6","T7","T8"]; LAGS=(1,2,4,8,16,24,48,96)
def stat2(task,Z,x):
    if task=="T7": q=np.percentile(x,10,axis=1,keepdims=True); return lrun(Z<q).astype(float)
    if task=="T8":
        q=np.percentile(x,25,axis=1,keepdims=True); cur=np.zeros(len(Z)); out=np.zeros(len(Z))
        for t in range(Z.shape[1]): cur=np.where(Z[:,t]<q[:,0],cur+(q[:,0]-Z[:,t]),0.0); out=np.maximum(out,cur)
        return out
    return stat(task,Z,x)
def costv(cu,t,f): return cu*np.maximum(t-f,0)+np.maximum(f-t,0)
def crps_ens(X,y):   # X (K,N,T), y (N,T) -> (N,)
    K=X.shape[0]; Xs=np.sort(X,axis=0); w=(2*np.arange(1,K+1)-K-1)[:,None,None]; return (np.abs(X-y[None]).mean(0)-(w*Xs).sum(0)/K**2).mean(1)
def es_ens(X,y):
    K=X.shape[0]; t1=np.sqrt(((X-y[None])**2).sum(2)).mean(0)
    if K==1: return t1/np.sqrt(X.shape[2])
    t2=np.mean([np.sqrt(((X-X[k][None])**2).sum(2)).mean(0) for k in range(K)],0); return (t1-0.5*t2)/np.sqrt(X.shape[2])
def vs_ens(X,y,p=0.5):
    out=0
    for l in LAGS: out=out+((np.abs(y[:,l:]-y[:,:-l])**p-(np.abs(X[:,:,l:]-X[:,:,:-l])**p).mean(0))**2).mean(1)
    return out/len(LAGS)
def process(dn,x,y,grp,me,bt,rng,C,Sc,Mm):
    x64=x.astype(np.float64); y64=y.astype(np.float64); yt=y64[:,384:]; F=Q5.fbtail(x64,me,bt); V1=variants(F,x64)["V1"]; D=V1-F; N=len(F); nf=D.shape[1]//2+1
    Dh=np.abs(np.fft.rfft(D,axis=1)); ph=rng.uniform(0,2*np.pi,(K_,N,nf)); ph[...,0]=0; ph[...,-1]=0; ER=F[None]+np.fft.irfft(Dh[None]*np.exp(1j*ph),n=D.shape[1],axis=2)
    sdD=D.std(1)[None,:,None]; EN=F[None]+rng.standard_normal((K_,N,F.shape[1]))*sdD; st=np.round(np.linspace(0,128,K_)).astype(int); EB=np.stack([x64[:,s:s+384] for s in st])
    ens={"EF":F[None],"ER":ER,"EN":EN,"EB":EB}
    for a,X in ens.items():
        d=pd.DataFrame(dict(grp=grp,crps=crps_ens(X,yt),es=es_ens(X,yt),vs=vs_ens(X,yt))).groupby("grp").mean()
        for s,r in d.iterrows(): Sc.append(dict(ds=dn,arm=a,series=s,crps=r.crps,es=r.es,vs=r.vs))
    pts={"F":F,"V1":V1,"CM1":None,"CMV":None,"N":None}; cm=cm_arms(F,x64); pts["CM1"]=cm["CM1"]; pts["CMV"]=cm["CMV"]; sdV=np.sqrt(np.maximum(V1.std(1,keepdims=True)**2-F.std(1,keepdims=True)**2,0)); pts["N"]=F+np.random.default_rng(0).standard_normal(F.shape)*sdV
    for tk in T8S:
        t=stat2(tk,yt,x64)
        for a,Z in pts.items():
            f=stat2(tk,Z,x64)
            for cu in CUS:
                dd=pd.DataFrame(dict(grp=grp,v=costv(cu,t,f))).groupby("grp").v.mean()
                for s,val in dd.items(): C.append(dict(ds=dn,task=tk,cu=cu,arm=a,series=s,cost=val))
        for a,key in (("QR",ER),("QN",EN),("QB",EB)):
            sk=stat2(tk,key.reshape(-1,key.shape[2]),np.tile(x64,(K_,1))).reshape(K_,N)
            for cu in CUS:
                f=np.quantile(sk,cu/(1+cu),axis=0); dd=pd.DataFrame(dict(grp=grp,v=costv(cu,t,f))).groupby("grp").v.mean()
                for s,val in dd.items(): C.append(dict(ds=dn,task=tk,cu=cu,arm=a,series=s,cost=val))
    # U0 raw member tails
    for k in ("panda","ridge","net","seas"):
        Z=me[k][:,384:768].astype(np.float64); mae=np.abs(me[k][:,336:768].astype(np.float64)-y64[:,336:768]).mean(1)
        dd=pd.DataFrame(dict(grp=grp,v=mae)).groupby("grp").v.mean()
        for s,val in dd.items(): Mm.append(dict(ds=dn,member=k,task="MAE",series=s,val=val))
        for tk in T8S+["T2"]:
            v=cost(tk,Z,yt,x64,5,0.5) if tk=="T2" else costv(5,stat2(tk,yt,x64),stat2(tk,Z,x64))
            dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
            for s,val in dd.items(): Mm.append(dict(ds=dn,member=k,task=tk,series=s,val=val))
if __name__=="__main__":
    C=[];Sc=[];Mm=[]; rng=np.random.default_rng(0)
    for dn in ("ETTh1","ETTh2","weather","electricity","traffic","solar"):
        t0=time.time(); x,y,grp,me,bt=Q4.load(dn); log(f"[{dn}] N={len(x)}"); process(dn,x,y,grp,me,bt,rng,C,Sc,Mm); log(f"  {time.time()-t0:.0f}s")
    for dn in ("beijing","melbourne"):
        t0=time.time(); x,y,grp,clu,me,bt=load29(dn); log(f"[{dn}] N={len(x)}"); process(dn,x,y,grp,me,bt,rng,C,Sc,Mm); log(f"  {time.time()-t0:.0f}s")
    pd.DataFrame(C).to_csv(O31+"ls31_cost.csv",index=False); pd.DataFrame(Sc).to_csv(O31+"ls31_scores.csv",index=False); pd.DataFrame(Mm).to_csv(O31+"ls31_members.csv",index=False); log("DONE31")
