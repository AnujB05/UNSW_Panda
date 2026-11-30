import os, numpy as np, pandas as pd, time
import ls28_run as Q8
from ls28_run import *
O30="/home/claude/ls30/"; os.makedirs(O30,exist_ok=True); DS6=("ETTh1","ETTh2","weather","electricity","traffic","solar"); K_=50; AGRID=(0.2,0.4,0.6)
def stat_b(task,Z,x): return stat(task,Z,x)
def ensq(F,V1,x64,cus,rng,B=100):
    N=len(F); out={}   # out[(task,cu)] -> array N  (decision value) ; for T2 -> (N,384)
    D=V1-F; nf=D.shape[1]//2+1
    for b0 in range(0,N,B):
        sl=slice(b0,min(N,b0+B)); Fb=F[sl]; Db=D[sl]; xb=x64[sl]; nb=len(Fb); Dh=np.abs(np.fft.rfft(Db,axis=1))
        ph=rng.uniform(0,2*np.pi,(K_,nb,nf)); ph[...,0]=0; ph[...,-1]=0
        sc=Fb[None]+np.fft.irfft(Dh[None]*np.exp(1j*ph),n=D.shape[1],axis=2)   # (K,nb,384)
        for cu in cus:
            q=cu/(1+cu)
            for tk in ("T1","T3","T4","T5","T6"):
                s=stat_b(tk,sc.reshape(-1,sc.shape[2]),np.tile(xb,(K_,1))).reshape(K_,nb); out.setdefault((tk,cu),[]).append(np.quantile(s,q,axis=0))
            out.setdefault(("T2",cu),[]).append(np.quantile(sc,q,axis=0))
    return {k:np.concatenate(v,0) for k,v in out.items()}
def cm_arms(F,x64):
    mu=F.mean(1,keepdims=True); xm=x64.mean(1,keepdims=True); sdF=np.maximum(F.std(1,keepdims=True),1e-6)
    dF=F.max(1,keepdims=True)-mu; dF=np.where(np.abs(dF)<1e-6,1e-6,dF); s1=np.clip((x64.max(1,keepdims=True)-xm)/dF,0.25,8); sv=np.clip(x64.std(1,keepdims=True)/sdF,0.25,8)
    return {"CM1":mu+s1*(F-mu),"CMV":mu+sv*(F-mu)}
def cost_e(task,val,y,x,cu,r=0.5):
    if task=="T2": return (cu*np.maximum(y-(val+r),0)+np.maximum((val+r)-y,0)).mean(1)
    t=stat(task,y,x); return cu*np.maximum(t-val,0)+np.maximum(val-t,0)
if __name__=="__main__":
    C=[];Q=[]; rng=np.random.default_rng(0)
    for dn in DS6:
        t0=time.time(); x,y,grp,me,bt=Q4.load(dn); x64=x.astype(np.float64); y64=y.astype(np.float64); yt=y64[:,384:]; F=Q5.fbtail(x64,me,bt); head=me["seas"][:,:384].astype(np.float64)
        Fa=arms(F,x64); Va=variants(F,x64); Fa["F"]=F; Fa["V1"]=Va["V1"]; Fa.update(cm_arms(F,x64)); log(f"[{dn}] N={len(x)} series={len(set(grp))} arms ready")
        pt=("F","V1","M","D","N","CM1","CMV")
        for a in pt:
            for tk in TASKS:
                for cu in ((2,5,10)):
                    if tk=="T2" and cu!=5: continue
                    v=cost(tk,Fa[a],yt,x64,cu,0.5); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                    for s,val in dd.items(): C.append(dict(ds=dn,task=tk,cu=cu,arm=a,series=s,cost=val))
        E=ensq(F,Fa["V1"],x64,(2,5,10),rng)
        for (tk,cu),val in E.items():
            v=cost_e(tk,val,yt,x64,cu,0.5); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
            for s,vv in dd.items(): C.append(dict(ds=dn,task=tk,cu=cu,arm="ENSQ",series=s,cost=vv))
        R.add(Q,dn,"FB","SEAS",0,me["seas"].astype(np.float64),y64,x64,grp); R.add(Q,dn,"FB","F",0,np.concatenate([head,F],1),y64,x64,grp)
        for a in AGRID:
            P=L.arm_projection(F,L.comps_from_ctx(x64),L.comps_from_ctx(x64),"000a").astype(np.float64); P1=P-P.mean(1,keepdims=True)+F.mean(1,keepdims=True); R.add(Q,dn,"FB",f"V1_a{a}",a,np.concatenate([head,(1-a)*F+a*P1],1),y64,x64,grp)
        log(f"  done {time.time()-t0:.0f}s")
    pd.DataFrame(C).to_csv(O30+"ls30_cost.csv",index=False); pd.DataFrame(Q).to_csv(O30+"ls30_q.csv",index=False); log("DONE30")
