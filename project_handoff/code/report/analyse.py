import pandas as pd, numpy as np, json
R=pd.read_csv("lane_rows.csv"); R4=pd.read_csv("ro4_rows.csv"); R=pd.concat([R,R4[R4.arm=="RO4_S_E"]])
print(R.groupby(["arm","seed"]).size().unstack().fillna(0).astype(int).to_string())
rng=np.random.default_rng(0)
def boot(l): 
    m=[l[rng.integers(0,len(l),len(l))].mean() for _ in range(2000)]; return np.exp(np.mean(l)),np.exp(np.quantile(m,.025)),np.exp(np.quantile(m,.975))
def S(arm,t,seeds=None):
    T=R[(R.type==t)&(R.arm==arm)]
    if seeds is not None: T=T[T.seed.isin(seeds)]
    return T.groupby("series")[["mae96","mae192","mae336","mae720","spread","psd"]].mean()
out={}
for t in "EW":
    P=S("panda",t); Sm=S("seasonal_mean",t)
    for arm in ["RO_S_E","RO_S_W","RO_P","RPG_S_E","RPG_S_W","RPG_P","RP_S_E","RP_S_W","RP_P","RO4_S_E","seasonal_mean","seasonal_naive","ar16","hold"]:
        X=S(arm,t)
        if len(X)==0: continue
        d={}
        for h in (336,720):
            k=f"mae{h}"
            d[f"p{h}"]=boot(np.log(X[k]/P[k]).values); d[f"s{h}"]=boot(np.log(X[k]/Sm[k]).values)
            d[f"win_p{h}"]=float((X[k]<P[k]).mean())
        d["spread"]=float(X.spread.mean()/P.spread.mean()); d["psd"]=float(X.psd.mean()); d["n"]=len(X)
        out[f"{t}|{arm}"]=d
    out[f"{t}|panda"]={"spread":1.0,"psd":float(P.psd.mean()),"n":len(P)}
json.dump(out,open("stats.json","w"),indent=1)
for k,v in out.items(): print(k,{a:(tuple(round(x,3) for x in b) if isinstance(b,tuple) else (round(b,3) if isinstance(b,float) else b)) for a,b in v.items()})
# per-dataset reference table (mean over series, context-sd MAE)
D=R[R.arm.isin(["panda","seasonal_mean"])].groupby(["dataset","arm"])[["mae96","mae192","mae336","mae720"]].mean().round(3); print(D.to_string())
