import os, numpy as np, pandas as pd
import ls25_run as Q5
from ls25_run import *
from scipy.stats import wasserstein_distance as W1
DS=DSP+DSD
def Sstat(z): c=np.cumsum(z,1); return c.max(1)-c.min(1)
def oracle_phase(F,y): Ff=np.fft.rfft(F,axis=1); yf=np.fft.rfft(y,axis=1); return np.fft.irfft(np.abs(Ff)*np.exp(1j*np.angle(yf)),n=F.shape[1],axis=1)
if __name__=="__main__":
    qrows=[]; drows=[]; srows=[]
    for dn in DS:
        x,y,grp,me,bt=load(dn); x64=x.astype(np.float64); y64=y.astype(np.float64); yt=y64[:,384:]; F=fbtail(x64,me,bt); head=me["seas"][:,:384].astype(np.float64)
        Fa=arms(F,x64); Fa["O"]=yt
        # check 1: Q for arms (A as BASE)
        r=[]; 
        for a in ("A","C","D","M","N"): R.add(r,dn,"FB",a,0,np.concatenate([head,Fa[a]],1),y64,x64,grp)
        qrows+=r
        # check 2: phase swap
        Fo=oracle_phase(F,yt); Fb=arms(Fo,x64); Fb["O"]=yt
        for cu in (5,):
            for (task,a,c,rr),v in costs(Fb,yt,cu).items():
                d=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                for s,val in d.items(): drows.append(dict(ds=dn,task=task,arm=a+"_op",cu=c,r=rr,series=s,cost=val))
            for (task,a,c,rr),v in costs(Fa,yt,cu).items():
                d=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                for s,val in d.items(): drows.append(dict(ds=dn,task=task,arm=a,cu=c,r=rr,series=s,cost=val))
        # check 3: scenario statistic
        for a,Z in Fa.items():
            S=Sstat(Z); St=Sstat(yt); pk=Z.max(1)
            for i in range(len(S)): srows.append(dict(ds=dn,arm=a,series=grp[i],S=S[i],St=St[i],pk=pk[i],pkt=yt[i].max()))
    pd.concat([pd.DataFrame(qrows)]).to_csv("/home/claude/ls22/out/ls26_q.csv",index=False); pd.DataFrame(drows).to_csv("/home/claude/ls22/out/ls26_dec.csv",index=False); pd.DataFrame(srows).to_csv("/home/claude/ls22/out/ls26_scen.csv",index=False); print("ok")
