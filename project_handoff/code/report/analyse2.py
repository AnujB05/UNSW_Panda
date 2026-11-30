import pandas as pd, numpy as np, json
R=pd.read_csv("lane_rows.csv"); R4=pd.read_csv("ro4_rows.csv"); R=pd.concat([R,R4[R4.arm=="RO4_S_E"]])
rng=np.random.default_rng(1)
def S(arm,t): return R[(R.type==t)&(R.arm==arm)].groupby("series")[["mae96","mae192","mae336","mae720","spread","psd"]].mean()
def pair(a,b,t,h):
    k=f"mae{h}"; A,B=S(a,t),S(b,t); l=np.log(A[k]/B[k]).values; m=[l[rng.integers(0,len(l),len(l))].mean() for _ in range(2000)]
    return round(float(np.exp(l.mean())),3),round(float(np.exp(np.quantile(m,.025))),2),round(float(np.exp(np.quantile(m,.975))),2)
for t,a,b in [("E","RP_S_E","RO_S_E"),("E","RO4_S_E","RO_S_E"),("E","RO4_S_E","RP_S_E"),("E","RPG_S_E","RO_S_E"),("E","RO_P","RO_S_E"),("W","RO_P","RO_S_W"),("W","RP_S_W","RO_S_W"),("W","RPG_S_W","RO_S_W")]:
    print(t,a,"/",b,{h:pair(a,b,t,h) for h in (336,720)})
for t in "EW":
    for arm in ["panda","seasonal_mean","seasonal_naive","hold","ar16","RO_S_E","RO_S_W","RO_P","RPG_S_E","RPG_S_W","RP_S_E","RP_S_W"]:
        X=S(arm,t); print(t,arm,"abs spread",round(X.spread.mean(),2),"psd",round(X.psd.mean(),2))
# per horizon mean MAE for figure
for t in "EW":
    for arm in ["panda","seasonal_mean","hold","RO_S_E" if t=="E" else "RO_S_W"]:
        X=S(arm,t); print(t,arm,[round(X[f"mae{h}"].mean(),3) for h in (96,192,336,720)])
