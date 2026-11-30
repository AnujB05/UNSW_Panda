import numpy as np, pandas as pd
D=pd.read_csv("/home/claude/ls22/out/ls25_rows.csv"); P=D.pivot_table(index=["ds","base","task","cu","r","series"],columns="arm",values="cost").reset_index()
DSP=["electricity","traffic","solar"]; rng=np.random.default_rng(0)
def stat(sub,comp,B=2000):
    ds=[d for d in DSP if d in sub.ds.unique()]; g={d:sub[sub.ds==d] for d in ds}
    def one(idx=None):
        v=[]
        for d in ds:
            t=g[d] if idx is None else g[d].iloc[idx[d]]; v.append(1-t["C"].mean()/max(t[comp].mean(),1e-9))
        return np.mean(v)
    pt=one(); bs=[one({d:rng.integers(0,len(g[d]),len(g[d])) for d in ds}) for _ in range(B)]; lo,hi=np.percentile(bs,[2.5,97.5])
    fav=np.mean(np.concatenate([(g[d]["C"]<g[d][comp]).values for d in ds])); worst=max(g[d]["C"].mean()/max(g[d][comp].mean(),1e-9)-1 for d in ds)
    return pt,lo,hi,fav,worst
def ok(pt,lo,hi,fav,worst): return pt>=.05 and lo>0 and fav>=.6 and worst<=.05
out=[]
def rep(base,task,cu,r,comp):
    sub=P[(P.base==base)&(P.task==task)&(P.cu==cu)&(P.r==r)&P.ds.isin(DSP)]; pt,lo,hi,fav,w=stat(sub,comp); return f"{task:4s} base {base:5s} cu {cu:2d} r {r:.1f} C vs {comp}: reduction {pt:+.3f} [{lo:+.3f},{hi:+.3f}] series favour {fav:.2f} worst-ds {w:+.3f} PASS {ok(pt,lo,hi,fav,w)}"
print("== PRIMARY (peak, FB, cu=5)"); 
for c in ("D","M","A","N"): print(rep("FB","peak",5,0.0,c))
print("\n== Task B reserve (FB, cu=5, r=0.5)")
for c in ("D","M","A","N"): print(rep("FB","res",5,0.5,c))
print("\n== sensitivity: ratios / r (FB), C vs D and C vs A")
for task,rs in (("peak",[0.0]),("res",[0.0,0.5,1.0])):
    for cu in (2,5,10):
        for r in rs:
            for c in ("D","A"): print(rep("FB",task,cu,r,c))
print("\n== other bases (cu=5) C vs D, C vs A")
for base in ("panda","seas"):
    for task,r in (("peak",0.0),("res",0.5)):
        for c in ("D","A"): print(rep(base,task,5,r,c))
print("\n== mean cost by arm, FB, peak cu=5 / res r=.5 cu=5 (primary datasets, series mean) and oracle gap")
for task,r in (("peak",0.0),("res",0.5)):
    s=P[(P.base=="FB")&(P.task==task)&(P.cu==5)&(P.r==r)&P.ds.isin(DSP)]; print(task,s.groupby("ds")[["A","C","D","M","N","O"]].mean().round(3).to_string())
print("\n== dev datasets (not in pass/fail), FB cu=5, C vs A / C vs D mean-cost reduction")
for d in ("ETTh1","ETTh2","weather"):
    for task,r in (("peak",0.0),("res",0.5)):
        s=P[(P.ds==d)&(P.base=="FB")&(P.task==task)&(P.cu==5)&(P.r==r)]; print(d,task,"C vs A %+.3f  C vs D %+.3f"%(1-s.C.mean()/s.A.mean(),1-s.C.mean()/s.D.mean()))
