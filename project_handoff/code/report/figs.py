import pandas as pd, numpy as np, json, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.size":8,"axes.linewidth":.6,"pdf.fonttype":42})
R=pd.read_csv("lane_rows.csv"); R4=pd.read_csv("ro4_rows.csv"); R=pd.concat([R,R4[R4.arm=="RO4_S_E"]])
H=[96,192,336,720]
def S(arm,t): return R[(R.type==t)&(R.arm==arm)].groupby("series")[[f"mae{h}" for h in H]].mean()
C={"panda":"#0072B2","seasonal_mean":"#D55E00","hold":"#7a7a7a"}
fig,ax=plt.subplots(1,2,figsize=(6.9,2.15))
for a,(t,ttl) in zip(ax,[("E","ETT (4 datasets, 28 series)"),("W","Weather (21 series)")]):
    for arm,lab,mk in [("hold","hold last value","s"),("panda","Panda (chained)","o"),("seasonal_mean","seasonal mean","^")]:
        X=S(arm,t); m=[X[f"mae{h}"].mean() for h in H]; se=[X[f"mae{h}"].std()/np.sqrt(len(X)) for h in H]
        a.plot(range(4),m,color=C[arm],marker=mk,ms=3.5,lw=1.4,label=lab)
    a.set_xticks(range(4)); a.set_xticklabels([f"h{h}" for h in H]); a.set_title(ttl,fontsize=8); a.set_ylabel("MAE (context-sd units)"); a.grid(alpha=.25,lw=.4)
    for s in ("top","right"): a.spines[s].set_visible(False)
ax[0].legend(frameon=False,fontsize=7,loc="upper left")
plt.tight_layout(); plt.savefig("fig_gap.pdf"); plt.close()
st=json.load(open("stats.json"))
rows={"E":[("Rollout net, own type","E|RO_S_E","#009E73","o"),("Ridge-anchored net","E|RPG_S_E","#CC79A7","D"),("Rollout net, pooled types","E|RO_P","#009E73","s"),("Panda-anchored net","E|RP_S_E","#E69F00","^"),("Rollout net, 4000 windows","E|RO4_S_E","#009E73","v"),("Rollout net, other type","E|RO_S_W","#7a7a7a","x")],
      "W":[("Rollout net, own type","W|RO_S_W","#009E73","o"),("Ridge-anchored net","W|RPG_S_W","#CC79A7","D"),("Rollout net, pooled types","W|RO_P","#009E73","s"),("Panda-anchored net","W|RP_S_W","#E69F00","^"),("Rollout net, other type","W|RO_S_E","#7a7a7a","x")]}
fig,ax=plt.subplots(1,2,figsize=(6.9,2.2),sharex=True,gridspec_kw={"width_ratios":[1.55,1]})
for a,t,ttl in zip(ax,"EW",["ETT (28 series)","Weather (21 series)"]):
    rs=rows[t]
    for i,(lab,key,col,mk) in enumerate(rs):
        m,lo,hi=st[key]["p720"]; y=len(rs)-1-i
        a.plot([lo,hi],[y,y],color=col,lw=1.3); a.plot([m],[y],marker=mk,color=col,ms=4.5,ls="")
    a.set_yticks(range(len(rs)))
    if t=="E": a.set_yticklabels([r[0] for r in rs][::-1],fontsize=6.8)
    else: a.set_yticklabels([])
    a.axvline(1,color="k",lw=.8); sm=st[f"{t}|seasonal_mean"]["p720"][0]; a.axvline(sm,color="#D55E00",lw=1,ls="--")
    a.text(sm-.004,-0.75,"seasonal mean",color="#D55E00",fontsize=6.3,ha="right",va="center")
    a.set_ylim(-1.1,len(rs)-.5); a.set_title(ttl,fontsize=8)
    a.grid(axis="x",alpha=.25,lw=.4); a.set_xlabel("ratio to Panda, h720 (<1 better)",fontsize=7.5)
    for sp in ("top","right"): a.spines[sp].set_visible(False)
    a.set_xlim(.80,1.28)
plt.tight_layout(); plt.savefig("fig_res.pdf"); plt.close()
print("ok")
