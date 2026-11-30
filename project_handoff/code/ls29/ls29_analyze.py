import numpy as np, pandas as pd
rng=np.random.default_rng(0); O="/home/claude/ls29/"; DS=["beijing","melbourne"]; TASKS=["T1","T2","T3","T4","T5","T6"]
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
Qd=pd.read_csv(O+"ls29_q.csv"); Cd=pd.read_csv(O+"ls29_cost.csv")
clu={}
for d in DS: z=np.load(O+f"raw_{d}.npz"); clu.update(dict(zip(z["grp"],z["clu"])))
Qd["cluster"]=Qd.series.map(clu); Cd["cluster"]=Cd.series.map(clu)
def qstat(g,op,ref,ix=None,col="cluster"):
    x=Qd[(Qd.group==g)&(Qd.op==op)].set_index("series"); y=Qd[(Qd.group==g)&(Qd.op==ref)].set_index("series").loc[x.index]
    if ix is not None: x=x.loc[ix]; y=y.loc[ix]
    r=lambda m: GM(x[m].values/(y[m].values+1e-12)); return np.sqrt(r("psd")*r("marg")),r("mae720")-1
def cboot(g,fn,col="cluster",B=2000):
    s=Qd[(Qd.group==g)&(Qd.op=="A")]; cl=s[col].unique(); bys={c:list(s[s[col]==c].series) for c in cl}; out=[]
    for _ in range(B):
        pk=rng.choice(cl,len(cl)); ix=[i for c in pk for i in bys[c]]; out.append(fn(ix))
    return np.percentile(out,2.5,axis=0),np.percentile(out,97.5,axis=0)
print("== dataset sizes:",{d:int((Qd[(Qd.group==d)&(Qd.op=='A')]).shape[0]) for d in DS},"series; clusters",{d:Qd[(Qd.group==d)&(Qd.op=='A')].cluster.nunique() for d in DS})
print("\n== C1 REALISM: Q(V1 vs A) and c; [95% CI by series | by station(Beijing)]")
q1={}
for d in DS:
    q,c=qstat(d,"V1","A"); lo,hi=cboot(d,lambda ix: qstat(d,"V1","A",ix),col="series"); lo2,hi2=cboot(d,lambda ix: qstat(d,"V1","A",ix),col="cluster"); q1[d]=q
    q0,c0=qstat(d,"V0","A"); print(f"{d:10s} V1: Q {q:.3f} [{lo[0]:.3f},{hi[0]:.3f}] (cluster [{lo2[0]:.3f},{hi2[0]:.3f}]) c {c:+.3f} | V0: Q {q0:.3f} c {c0:+.3f} | M: Q {qstat(d,'M','A')[0]:.3f} D: Q {qstat(d,'D','A')[0]:.3f}")
C1=all(v<=.80 for v in q1.values()) and np.median(list(q1.values()))<=.70; print("median Q",np.median(list(q1.values())).round(3),"=> C1",C1)
P=Cd[((Cd.task=="T2")&(Cd.cu==5)&(Cd.r==0.5))|((Cd.task!="T2")&(Cd.cu==5))].pivot_table(index=["ds","task","series","cluster"],columns="arm",values="cost").reset_index()
def red(sub,a,b,ix=None):
    v=[]
    for d in DS:
        s=sub[sub.ds==d]; s=s if ix is None else s[s.series.isin(ix[d])] if False else s
        v.append(1-s[a].mean()/max(s[b].mean(),1e-9))
    return np.mean(v)
def redb(sub,a,b,col="series",B=2000,per=None):
    ds=[per] if per else DS
    def one(pick):
        v=[]
        for d in ds:
            s=sub[sub.ds==d]; cl=s[col].unique(); bys={c:s[s[col]==c] for c in cl}; t=pd.concat([bys[c] for c in pick[d]]); v.append(1-t[a].mean()/max(t[b].mean(),1e-9))
        return np.mean(v)
    base={d:sub[sub.ds==d][col].unique() for d in ds}; pt=one(base); bs=[one({d:rng.choice(base[d],len(base[d])) for d in ds}) for _ in range(B)]; return pt,np.percentile(bs,2.5),np.percentile(bs,97.5)
names={"T1":"peak capacity","T2":"reserve r=.5","T3":"storage range","T4":"overload duration","T5":"ramp reserve","T6":"level-free fluct."}
print("\n== C2/C3 decision tasks: relative cost reduction (positive=better), pooled equal weight, 95% CI (series bootstrap)")
res={}
for tk in TASKS:
    s=P[P.task==tk]; res[tk]={c:redb(s,"V1",c) for c in ("A","D","M")}; r0=redb(s,"V0","A")
    print(f"{tk} {names[tk]:18s} V1 vs A {res[tk]['A'][0]:+.3f} [{res[tk]['A'][1]:+.3f},{res[tk]['A'][2]:+.3f}] | vs D {res[tk]['D'][0]:+.3f} [{res[tk]['D'][1]:+.3f},{res[tk]['D'][2]:+.3f}] | vs M {res[tk]['M'][0]:+.3f} [{res[tk]['M'][1]:+.3f},{res[tk]['M'][2]:+.3f}] || V0 vs A {r0[0]:+.3f}")
C2=all(res[t]["A"][0]>=-.02 for t in TASKS); print("C2 NO-HARM (V1 vs A >= -2% on all six tasks, pooled):",C2,{t:round(res[t]["A"][0],3) for t in TASKS})
print("\n== per dataset (V1 vs A / vs D / vs M) [CI series], and Beijing by-station CI")
perd={}
for d in DS:
    for tk in TASKS:
        s=P[(P.task==tk)&(P.ds==d)]; a=redb(s,"V1","A",per=d); dd=redb(s,"V1","D",per=d); m=redb(s,"V1","M",per=d); perd[(d,tk)]=(a,dd,m)
        print(f"{d:10s} {tk} A {a[0]:+.3f} [{a[1]:+.3f},{a[2]:+.3f}]  D {dd[0]:+.3f} [{dd[1]:+.3f},{dd[2]:+.3f}]  M {m[0]:+.3f} [{m[1]:+.3f},{m[2]:+.3f}]")
t5=[d for d in DS if perd[(d,"T5")][1][0]>=.05 and perd[(d,"T5")][1][1]>0 and perd[(d,"T5")][2][0]>=.05 and perd[(d,"T5")][2][1]>0]
C3a=len(t5)>=2; C3b=res["T1"]["A"][0]>=.05
print("\nC3a ramp reserve (T5) V1 beats D and M by >=5% with CI>0 on datasets:",t5," => ",C3a,"| C3b peak (T1) V1 vs A >= 5%:",C3b,round(res["T1"]["A"][0],3))
s=P[(P.task=="T5")&(P.ds=="beijing")]; print("Beijing T5 by-STATION CI: vs D",np.round(redb(s,"V1","D",col="cluster",per="beijing"),3),"vs M",np.round(redb(s,"V1","M",col="cluster",per="beijing"),3))
print("\n== C4 accuracy: c of FB+V1 forecast vs seasonal mean (mae720 ratio -1), and Panda for reference")
cs=[]
for d in DS:
    x=Qd[(Qd.group==d)&(Qd.op=="V1")].set_index("series"); y=Qd[(Qd.group==d)&(Qd.op=="SEAS")].set_index("series").loc[x.index]; p=Qd[(Qd.group==d)&(Qd.op=="PANDA")].set_index("series").loc[x.index]; a=Qd[(Qd.group==d)&(Qd.op=="A")].set_index("series").loc[x.index]
    c=GM(x.mae720/y.mae720)-1; cs.append(c); lo,hi=cboot(d,lambda ix: np.array([GM(x.loc[ix].mae720/y.loc[ix].mae720)-1]),col="series")
    print(f"{d:10s} V1 vs seasonal c {c:+.3f} [{lo[0]:+.3f},{hi[0]:+.3f}] | A(FB, no realism) vs seasonal {GM(a.mae720/y.mae720)-1:+.3f} | Panda vs seasonal {GM(p.mae720/y.mae720)-1:+.3f} | median per-series {np.median(x.mae720/y.mae720)-1:+.3f}")
print("median c across datasets",round(float(np.median(cs)),3),"=> within +/-3%:",abs(np.median(cs))<=.03)
print("\nmean cost T5/T1 by arm per dataset:")
for tk in ("T1","T5"): print(tk); print(P[P.task==tk].groupby("ds")[["A","D","M","V0","V1"]].mean().round(3).to_string())
