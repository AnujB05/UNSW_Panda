import os, numpy as np, pandas as pd, time
import ls29_run as Q9
from ls29_run import *
import ls30_run as Q30
from ls30_run import ensq, cm_arms, cost_e, K_
O30="/home/claude/ls30/"
if __name__=="__main__":
    C=[]; rng=np.random.default_rng(0)
    for dn in ("beijing","melbourne"):
        x,y,grp,clu,me,bt=load29(dn); x64=x.astype(np.float64); y64=y.astype(np.float64); yt=y64[:,384:]; F=Q5.fbtail(x64,me,bt)
        Fa=arms(F,x64); Va=variants(F,x64); Fa["F"]=F; Fa["V1"]=Va["V1"]; Fa.update(cm_arms(F,x64))
        for a in ("F","V1","M","D","N","CM1","CMV"):
            for tk in TASKS:
                for cu in (2,5,10):
                    if tk=="T2" and cu!=5: continue
                    v=cost(tk,Fa[a],yt,x64,cu,0.5); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                    for s,val in dd.items(): C.append(dict(ds=dn,task=tk,cu=cu,arm=a,series=s,cost=val))
        E=ensq(F,Fa["V1"],x64,(2,5,10),rng)
        for (tk,cu),val in E.items():
            v=cost_e(tk,val,yt,x64,cu,0.5); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
            for s,vv in dd.items(): C.append(dict(ds=dn,task=tk,cu=cu,arm="ENSQ",series=s,cost=vv))
        log(f"[{dn}] done")
    pd.DataFrame(C).to_csv(O30+"ls30b_cost.csv",index=False); log("DONE30b")
