import numpy as np, pandas as pd
from scipy.stats import wasserstein_distance as W1
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean())); rng=np.random.default_rng(0); DSP=["electricity","traffic","solar"]; DSD=["ETTh1","ETTh2","weather"]
Qd=pd.read_csv("/home/claude/ls22/out/ls26_q.csv"); idx={k:d.set_index("series") for k,d in Qd.groupby(["group","op"])}
def Q(g,op): x=idx[(g,op)]; y=idx[(g,"A")]; u=x.index.intersection(y.index); r=lambda m: GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12)); return np.sqrt(r("psd")*r("marg")),r("mae720")-1
print("== Check 1: Q (vs A) and c by arm"); tab={}
for g in DSP+DSD: tab[g]={a:Q(g,a) for a in ("C","D","M","N")}; print(f"{g:11s}"," ".join(f"{a}: Q {tab[g][a][0]:.2f} c {tab[g][a][1]:+.3f}" for a in ("C","D","M","N")))
sh=[(1-tab[g]["D"][0])/(1-tab[g]["C"][0]) for g in DSP]; print("share of C's Q gain reached by D (primary):",np.round(sh,2),"median %.2f -> SCALE-EXPLAINS %s"%(np.median(sh),np.median(sh)>=.5)); shm=[(1-tab[g]["M"][0])/(1-tab[g]["C"][0]) for g in DSP]; print("same for M:",np.round(shm,2))
# check 2
D=pd.read_csv("/home/claude/ls22/out/ls26_dec.csv"); P=D.pivot_table(index=["ds","task","cu","r","series"],columns="arm",values="cost").reset_index()
def stat(sub,c,comp,B=2000):
    g={d:sub[sub.ds==d] for d in DSP}
    def one(ix=None): return np.mean([1-(g[d] if ix is None else g[d].iloc[ix[d]])[c].mean()/max((g[d] if ix is None else g[d].iloc[ix[d]])[comp].mean(),1e-9) for d in DSP])
    pt=one(); bs=[one({d:rng.integers(0,len(g[d]),len(g[d])) for d in DSP}) for _ in range(B)]; fav=np.mean(np.concatenate([(g[d][c]<g[d][comp]).values for d in DSP])); return pt,np.percentile(bs,2.5),np.percentile(bs,97.5),fav
print("\n== Check 2: phase swap (reserve r=.5, cu=5) and peak"); 
for task,r in (("res",0.5),("peak",0.0)):
    sub=P[(P.task==task)&(P.r==r)&P.ds.isin(DSP)]
    for c,comp in (("C","A"),("C","D"),("C_op","A_op"),("C_op","D_op")):
        pt,lo,hi,fav=stat(sub,c,comp); print(f"{task:4s} {c:5s} vs {comp:5s}: reduction {pt:+.3f} [{lo:+.3f},{hi:+.3f}] series favour {fav:.2f}")
sub=P[(P.task=="res")&(P.r==0.5)&P.ds.isin(DSP)]; pt,lo,hi,fav=stat(sub,"C_op","A_op"); pt2,lo2,hi2,fav2=stat(sub,"C_op","D_op"); print("TIMING-BOTTLENECK:",(pt>=.05 and lo>0 and fav>=.6 and pt2>=.05 and lo2>0 and fav2>=.6))
print("mean cost reserve by arm (primary):"); print(sub.groupby("ds")[["A","C","D","A_op","C_op","D_op","O"]].mean().round(3).to_string())
# check 3
S=pd.read_csv("/home/claude/ls22/out/ls26_scen.csv"); print("\n== Check 3: scenario use, storage-range S distribution vs truth (W1, lower better) and rel err of mean/p90")
res={}
for d in DSP+DSD:
    s=S[(S.ds==d)]; t=s[s.arm=="A"]; row={}
    for a in ("A","C","D","M","N"):
        z=s[s.arm==a]; w=W1(z.S.values,t.St.values); row[a]=(w,z.S.mean()/t.St.mean()-1,np.percentile(z.S,90)/np.percentile(t.St,90)-1)
    res[d]=row; print(f"{d:11s}"," ".join(f"{a}: W {row[a][0]:.2f} mean {row[a][1]:+.2f} p90 {row[a][2]:+.2f}" for a in row))
def boot(d,a,b,B=1000):
    s=S[S.ds==d]; ser=s.series.unique(); out=[]
    for _ in range(B):
        pick=rng.choice(ser,len(ser)); sa=pd.concat([s[(s.arm==a)&(s.series==p)] for p in pick]); sb=pd.concat([s[(s.arm==b)&(s.series==p)] for p in pick]); st=sa.St.values
        out.append(1-W1(sa.S.values,st)/max(W1(sb.S.values,st),1e-9))
    return np.mean(out),np.percentile(out,2.5),np.percentile(out,97.5)
wins=0; red=[]
for d in DSP:
    r_d=boot(d,"C","D"); r_m=boot(d,"C","M"); print(f"{d:11s} W reduction C vs D {r_d[0]:+.2f} [{r_d[1]:+.2f},{r_d[2]:+.2f}] ; C vs M {r_m[0]:+.2f} [{r_m[1]:+.2f},{r_m[2]:+.2f}]"); red.append(r_d); wins+= (res[d]["C"][0]<res[d]["D"][0]) and (res[d]["C"][0]<res[d]["M"][0])
print("SCENARIO-USE benefit:",wins>=2 and np.mean([r[0] for r in red])>=.10 and all(r[1]>0 for r in red if r[0]>0))
