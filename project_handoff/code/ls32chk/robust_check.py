import sys, os; sys.path.insert(0,"/home/claude/ls9")
import numpy as np, pandas as pd, time
import ls29_run as Z29
from ls29_run import *   # brings Q4,Q5,Q7 helpers, S,R,B15,L,cost,TASKS
O="/home/claude/ls29/"; rng=np.random.default_rng(0)
def conv_arrays(W,x,y,Fm,Vm):
    ctx=W[:,:512].astype(np.float64); fut=W[:,512:1280].astype(np.float64)
    mu=ctx.mean(1,keepdims=True); sd=ctx.std(1,keepdims=True)+1e-6
    med=np.median(ctx,1,keepdims=True); mad=np.median(np.abs(ctx-med),1,keepdims=True)*1.4826
    s=np.maximum(mad,0.1*sd); guard=(mad<0.1*sd)[:,0]
    zu=(fut-mu)/sd                                 # z-normalised, UNclipped truth
    clipfrac=(np.abs(zu)>8).mean(1)
    a=(mu-med)/s; b=sd/s                           # robust = a + b * z
    out={}
    out["Z"]=dict(x=x.astype(np.float64),y=y[:,384:].astype(np.float64),F=Fm,V=Vm)
    out["Zu"]=dict(x=x.astype(np.float64),y=zu[:,384:],F=Fm,V=Vm)
    out["R"]=dict(x=a+b*x.astype(np.float64),y=a+b*zu[:,384:],F=a+b*Fm,V=a+b*Vm)
    return out,dict(b=b[:,0],a=a[:,0],guard=guard,clipfrac=clipfrac)
rows=[];info={}
for dn in ("beijing","melbourne"):
    t0=time.time(); z=np.load(O+f"raw_{dn}.npz"); W=z["W"]; x,y=S.norm_windows(W); y=y[:,:768]; grp=z["grp"]
    m=np.load(O+f"ls29_members_{dn}.npz"); me={k:m["m_"+k] for k in ("panda","ridge","net","seas")}
    x64=x.astype(np.float64); xb=B15.padded(x64); _,r0=R.net_step("E",0); st,_=R.net_step("E",0)
    bt={"ridge":(xb[:,-1:]+r0(S.feats(xb.astype(np.float32))).astype(np.float64))[:,:128],"net":np.asarray(st(xb.astype(np.float32)),np.float64)[:,:128],"seas":R.seas768(xb)[:,:128].astype(np.float64),"panda":S.panda_batch(xb.astype(np.float32))[:,:128].astype(np.float64)}
    F=Q5.fbtail(x64,me,bt); V1=Q7.variants(F,x64)["V1"]
    arrs,inf=conv_arrays(W,x,y,F,V1); info[dn]=inf
    print(dn,"bt+F done",round(time.time()-t0),"s; frac windows hitting MAD guard",inf["guard"].mean(),"median b",np.median(inf["b"]),"clip frac (any step) windows",(inf["clipfrac"]>0).mean(),"mean clipfrac",inf["clipfrac"].mean(),flush=True)
    for cv,A in arrs.items():
        for tk in TASKS:
            for arm,Zf in (("F",A["F"]),("V1",A["V"])):
                v=cost(tk,Zf,A["y"],A["x"],5,0.5); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
                for s_,val in dd.items(): rows.append(dict(ds=dn,conv=cv,task=tk,arm=arm,series=s_,cost=val))
        for arm,Zf in (("F",A["F"]),("V1",A["V"]),("SEAS",me["seas"][:,384:768].astype(np.float64) if cv=="Z" else None)):
            if Zf is None: continue
            v=np.abs(Zf-A["y"]).mean(1); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
            for s_,val in dd.items(): rows.append(dict(ds=dn,conv=cv,task="MAE",arm=arm,series=s_,cost=val))
        for arm,Zf in (("F",A["F"]),("V1",A["V"])):
            v=Zf.std(1)/np.maximum(A["y"].std(1),1e-6); dd=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.median()
            for s_,val in dd.items(): rows.append(dict(ds=dn,conv=cv,task="SPREAD",arm=arm,series=s_,cost=val))
D=pd.DataFrame(rows); D.to_csv("/home/claude/ls32chk/robust_rows.csv",index=False)
def boot(df,B=2000):
    # df: series x [F,V1]; reduction = 1 - mean(V1)/mean(F)
    a=df.values; n=len(a); r=np.random.default_rng(1); est=1-a[:,1].mean()/a[:,0].mean()
    bs=[1-a[i,1].mean()/a[i,0].mean() for i in (r.integers(0,n,n) for _ in range(B))]; return est,np.percentile(bs,[2.5,97.5])
print("\nrelative cost reduction of V1 vs F (positive=V1 better) per dataset [95% CI series bootstrap]")
for tk in TASKS+["MAE"]:
    for dn in ("beijing","melbourne"):
        line=f"{tk:4s} {dn:10s}"
        for cv in ("Z","Zu","R"):
            d=D[(D.ds==dn)&(D.conv==cv)&(D.task==tk)].pivot(index="series",columns="arm",values="cost")[["F","V1"]]
            e,ci=boot(d); line+=f" | {cv}: {e:+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}]"
        print(line)
print("\nspread ratio std(.)/std(truth tail), median over series:")
for dn in ("beijing","melbourne"):
    for cv in ("Z","Zu","R"):
        d=D[(D.ds==dn)&(D.conv==cv)&(D.task=="SPREAD")].groupby("arm").cost.median(); print(dn,cv,d.round(3).to_dict())
print("\nMAE tail F vs SEAS (z units): ", D[(D.task=="MAE")&(D.conv=="Z")].groupby(["ds","arm"]).cost.mean().round(3).to_dict())
