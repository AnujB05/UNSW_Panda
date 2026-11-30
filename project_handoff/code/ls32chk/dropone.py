import sys; sys.path.insert(0,"/home/claude/ls9")
import numpy as np, pandas as pd
import ls29_run as Z29
from ls29_run import *
TAU=0.2644; ALL=["panda","ridge","seas","net"]
def Fsub(x64,me,bt,sub):
    Ft={k:me[k][:,384:768].astype(np.float64) for k in sub}; truth=x64[:,384:512]; eps=1e-6*np.maximum(x64.std(1),1e-3)+1e-12
    m=np.nan_to_num(np.stack([np.abs(bt[k]-truth).mean(1) for k in sub]),nan=1e6); w=(1/(m+eps))**2; w=w/w.sum(0)
    BT=sum(w[i][:,None]*Ft[k] for i,k in enumerate(sub)); Fa=np.stack([Ft[k] for k in sub]); med=np.median(Fa,0)
    d=np.abs(Fa-med[None]).mean((0,2))/np.maximum(x64.std(1),1e-3)
    return np.where((d>TAU)[:,None],Ft["seas"] if "seas" in sub else BT,BT),w,d
sets={"full":ALL,"-net":["panda","ridge","seas"],"-panda":["ridge","seas","net"],"-ridge":["panda","seas","net"],"-seas(blend only)":["panda","ridge","net"],"seas+ridge":["ridge","seas"],"seas+net":["seas","net"],"seas only":["seas"]}
data={}
for dn in ("ETTh1","ETTh2","weather","electricity","traffic","solar"):
    x,y,grp,me,bt=Q4.load(dn); data[dn]=(x.astype(np.float64),y.astype(np.float64),grp,me,bt)
O="/home/claude/ls29/"
for dn in ("beijing","melbourne"):
    z=np.load(O+f"raw_{dn}.npz"); x,y=S.norm_windows(z["W"]); y=y[:,:768]; grp=z["grp"]; m=np.load(O+f"ls29_members_{dn}.npz"); me={k:m["m_"+k] for k in ALL}
    x64=x.astype(np.float64); xb=B15.padded(x64); _,r0=R.net_step("E",0); st,_=R.net_step("E",0)
    bt={"ridge":(xb[:,-1:]+r0(S.feats(xb.astype(np.float32))).astype(np.float64))[:,:128],"net":np.asarray(st(xb.astype(np.float32)),np.float64)[:,:128],"seas":R.seas768(xb)[:,:128].astype(np.float64),"panda":S.panda_batch(xb.astype(np.float32))[:,:128].astype(np.float64)}
    data[dn]=(x64,y.astype(np.float64),grp,me,bt)
rows=[]
for dn,(x64,y,grp,me,bt) in data.items():
    yt=y[:,384:768]
    for nm,sub in sets.items():
        F,w,d=Fsub(x64,me,bt,sub); e=np.abs(F-yt).mean(1); s=pd.Series(e).groupby(grp).mean()
        for g,v in s.items(): rows.append(dict(ds=dn,set=nm,series=g,mae=v))
    F,w,d=Fsub(x64,me,bt,ALL); print(dn,"full: fallback rate",round((d>TAU).mean(),2),"mean weights",{k:round(float(w[i].mean()),2) for i,k in enumerate(ALL)},flush=True)
D=pd.DataFrame(rows); rng=np.random.default_rng(0)
def rel(dn,nm,B=1000):
    a=D[(D.ds==dn)&(D.set==nm)].set_index("series").mae; b=D[(D.ds==dn)&(D.set=="full")].set_index("series").mae; a,b=a.loc[b.index].values,b.values
    est=a.mean()/b.mean()-1; bs=[(a[i].mean()/b[i].mean()-1) for i in (rng.integers(0,len(a),len(a)) for _ in range(B))]; return est,np.percentile(bs,[2.5,97.5])
print("\nMAE (steps 385-768) of subset vs full 4-member FB; + = subset WORSE than full; [95% CI]")
for nm in list(sets)[1:]:
    line=f"{nm:18s}"; ests=[]
    for dn in data:
        e,ci=rel(dn,nm); ests.append(e); line+=f" {dn[:5]} {e:+.3f}"
    print(line,"| mean",round(np.mean(ests),3))
print("\nfull-FB mean tail MAE per dataset:",D[D.set=="full"].groupby("ds").mae.mean().round(3).to_dict())
print("seas-only mean tail MAE:",D[D.set=="seas only"].groupby("ds").mae.mean().round(3).to_dict())
