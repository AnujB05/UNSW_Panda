import os, numpy as np, pandas as pd, time
import ls28_run as Q8
from ls28_run import *
import ls22_run as Z, ls15_run as B15
R.ASSIGN.update(beijing="E",melbourne="E"); O29="/home/claude/ls29/"
def load29(dn):
    z=np.load(O29+f"raw_{dn}.npz"); x,y=S.norm_windows(z["W"]); y=y[:,:768]; grp=z["grp"]; x64=x.astype(np.float64); steps=U.make_steps(dn)
    me={"panda":U.ar(steps["panda"],x),"ridge":U.ar(steps["ridge"],x),"net":U.ar(steps["net"],x),"seas":R.seas768(x64)}
    xb=B15.padded(x64); _,r0=R.net_step("E",0); st,_=R.net_step("E",0)
    bt={"ridge":(xb[:,-1:]+r0(S.feats(xb.astype(np.float32))).astype(np.float64))[:,:128],"net":np.asarray(st(xb.astype(np.float32)),np.float64)[:,:128],"seas":R.seas768(xb)[:,:128].astype(np.float64),"panda":S.panda_batch(xb.astype(np.float32))[:,:128].astype(np.float64)}
    return x,y,grp,z["clu"],me,bt
if __name__=="__main__":
    Q=[];C=[]
    for dn in ("beijing","melbourne"):
        t0=time.time(); f=O29+f"ls29_members_{dn}.npz"
        x,y,grp,clu,me,bt=load29(dn); log(f"[{dn}] windows {x.shape} members+bt {time.time()-t0:.0f}s nan:{ {k:int(np.isnan(v).sum()) for k,v in me.items()} }")
        x64=x.astype(np.float64); y64=y.astype(np.float64); yt=y64[:,384:]; F=Q5.fbtail(x64,me,bt); head=me["seas"][:,:384].astype(np.float64)
        d=Q4.dis(x64,me); log(f"  FB rate (d>tau): {(d>Q5.TAU).mean():.2f} median d {np.median(d):.3f}")
        Fa=arms(F,x64); Va=variants(F,x64); Fa["V0"]=Va["V0"]; Fa["V1"]=Va["V1"]
        for a in ("A","D","M","V0","V1"): R.add(Q,dn,"FB",a,0,np.concatenate([head,Fa[a]],1),y64,x64,grp)
        R.add(Q,dn,"FB","SEAS",0,me["seas"].astype(np.float64),y64,x64,grp); R.add(Q,dn,"FB","PANDA",0,me["panda"].astype(np.float64),y64,x64,grp)
        FBfull=np.concatenate([head,Fa["V1"]],1)
        for a in ("A","D","M","V0","V1"):
            for tk in TASKS:
                for cu,r in ((5,0.5),) if tk!="T2" else ((2,0.0),(2,0.5),(2,1.0),(5,0.0),(5,0.5),(5,1.0),(10,0.0),(10,0.5),(10,1.0)):
                    v=cost(tk,Fa[a],yt,x64,cu,r); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                    for s,val in dd.items(): C.append(dict(ds=dn,task=tk,arm=a,cu=cu,r=r,series=s,cost=val))
        np.savez(f,x=x,y=y,grp=grp,clu=clu,**{"m_"+k:v for k,v in me.items()})
    pd.DataFrame(Q).to_csv(O29+"ls29_q.csv",index=False); pd.DataFrame(C).to_csv(O29+"ls29_cost.csv",index=False); log("DONE29")
