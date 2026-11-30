import numpy as np, pandas as pd
from scipy.stats import spearmanr
rng=np.random.default_rng(0); O="/home/claude/ls31/"; B=2000
D6=["ETTh1","ETTh2","weather","electricity","traffic","solar"]; R2=["beijing","melbourne"]; T8S=["T1","T3","T4","T5","T6","T7","T8"]; CUS=(1,2,5,10,20)
C=pd.read_csv(O+"ls31_cost.csv"); S=pd.read_csv(O+"ls31_scores.csv"); M=pd.read_csv(O+"ls31_members.csv")
def vec(df,ds,col,**f):
    s=df[(df.ds==ds)]
    for k,v in f.items(): s=s[s[k]==v]
    return s.sort_values("series")[col].values
def red(get,a,b,dss,boot=False):
    A={d:get(a,d) for d in dss}; Bm={d:get(b,d) for d in dss}
    f=lambda ix: np.mean([1-A[d][ix[d]].mean()/max(Bm[d][ix[d]].mean(),1e-12) for d in dss]); base={d:np.arange(len(A[d])) for d in dss}; pt=f(base)
    if not boot: return pt
    bs=[f({d:rng.integers(0,len(A[d]),len(A[d])) for d in dss}) for _ in range(B)]; return pt,np.percentile(bs,2.5),np.percentile(bs,97.5)
fm=lambda r: f"{r[0]:+.3f} [{r[1]:+.3f},{r[2]:+.3f}]"
sc=lambda m: (lambda a,d: vec(S[S.arm==a],d,m)); cc=lambda tk,cu: (lambda a,d: vec(C[(C.task==tk)&(C.cu==cu)],d,"cost",arm=a))
print("== U0 VALIDITY: does the battery respond to forecast skill? (mean within-dataset Spearman between member MAE and member cost, 4 members)")
for grp,dss in (("dev6",D6),("rep2",R2)):
    rows={}
    for tk in T8S+["T2"]:
        rs=[]
        for d in dss:
            mae=[M[(M.ds==d)&(M.member==k)&(M.task=="MAE")].val.mean() for k in ("panda","ridge","net","seas")]; cs=[M[(M.ds==d)&(M.member==k)&(M.task==tk)].val.mean() for k in ("panda","ridge","net","seas")]; rs.append(spearmanr(mae,cs)[0])
        rows[tk]=np.nanmean(rs)
    print(grp,{k:round(v,2) for k,v in rows.items()},"median over path tasks",round(np.median([rows[t] for t in T8S]),2),"=> responds (>=0.5):",np.median([rows[t] for t in T8S])>=.5)
for grp,dss in (("DEV6 (primary)",D6),("REP2 (replication)",R2)):
    print(f"\n######## {grp}")
    print("== U1 distribution (positive skill = lower score)")
    for m in ("crps","es","vs"):
        print(m,"| ER vs EF",fm(red(sc(m),"ER","EF",dss,True)),"| ER vs EN",fm(red(sc(m),"ER","EN",dss,True)),"| ER vs EB",fm(red(sc(m),"ER","EB",dss,True)),"| EN vs EF",fm(red(sc(m),"EN","EF",dss,True)),"| EB vs EF",fm(red(sc(m),"EB","EF",dss,True)))
    a=red(sc("crps"),"ER","EF",dss,True); b=red(sc("vs"),"ER","EN",dss,True); c=red(sc("crps"),"ER","EB",dss,True)
    print("U1 (a) ER crps vs EF >=2%,CI>0:",a[0]>=.02 and a[1]>0,"| (b) ER variogram vs EN >=5%,CI>0:",b[0]>=.05 and b[1]>0,"| (c) ER crps vs EB >=2%,CI>0:",c[0]>=.02 and c[1]>0)
    print("== U2 persistence decisions, cu=5: QR vs comparators")
    for tk in ("T7","T8"):
        dss0=dss; dss=[d for d in dss0 if d!="solar"]
        comp=("F","V1","CM1","CMV","N","QN","QB"); rs={x:red(cc(tk,5),"QR",x,dss,True) for x in comp}; ok=all(rs[x][0]>=.05 and rs[x][1]>0 for x in comp)
        nd=sum(all(cc(tk,5)("QR",d).mean()<cc(tk,5)(x,d).mean() for x in comp) for d in dss)
        print(tk,"(solar excluded: degenerate)"," | ".join(f"vs {x} {fm(rs[x])}" for x in comp),f"|| beats all>=5%,CI>0: {ok}; datasets beating every comparator: {nd}/{len(dss)}"); dss=dss0
    print("== U3 routed v1 (CM1 for T1,T3,T4,T6,T7,T8; V1 for T5) vs F, and vs forecast-free QB; value = cost reduction")
    route={t:("V1" if t=="T5" else "CM1") for t in T8S}; cnt={cu:0 for cu in CUS}
    for tk in T8S:
        line=[]; dsx=[d for d in dss if not (d=="solar" and tk in ("T7","T8"))]
        for cu in CUS:
            r=red(cc(tk,cu),route[tk],"F",dsx,True); rb=red(cc(tk,cu),route[tk],"QB",dsx); line.append(f"cu{cu}: {fm(r)} (vs QB {rb:+.2f})"); cnt[cu]+= (r[0]>=.10 and r[1]>0)
        print(tk,route[tk]," | ".join(line))
    print("tasks passing (>=10%, CI>0) per cu:",cnt,"=> U3 pass (>=5 of 7 at every cu):",all(v>=5 for v in cnt.values()))
    print("mean costs at cu=5 (equal weight datasets):"); print(pd.DataFrame({tk:{a:np.mean([cc(tk,5)(a,d).mean() for d in dss]) for a in ("F","V1","CM1","CMV","N","QR","QN","QB")} for tk in T8S}).round(3).to_string())
