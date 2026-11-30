import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
R=pd.read_csv("/home/claude/ls9b/out/ls9b_rows.csv")
A=[0.05,0.1,0.15,0.2,0.25,0.3,0.35,0.4,0.45,0.5,0.6,0.7,0.8,0.9,1.0]
def rat(ds,arm,base="BASE",idx=None):
    d=R[R.dataset.isin(ds)]; g=d[d.arm==arm].set_index(["dataset","series"]); b=d[d.arm==base].set_index(["dataset","series"]); u=g.index.intersection(b.index) if idx is None else idx; g,b=g.loc[u],b.loc[u]
    r={m:GM(g[m].values/(b[m].values+1e-9)) for m in ("mae720","psd","marg","p_inc","p_ac","spread")}; r["Q"]=float(np.sqrt(r["psd"]*r["marg"])); r["c"]=r["mae720"]-1; return r
EVS={"E":["ETTh1","ETTh2","ETTm1","ETTm2"],"W":["weather"]}; CAP=0.01; ref={"E":(-0.010,0.621),"W":(-0.003,0.810)}; sel={}
for t in "EW":
    st=["stop_"+t]; print(f"\n=== {t}: stop frontier ===")
    ok=[]
    for a in A:
        r=rat(st,f"BLEND_{a}"); print(f"a={a}: c {r['c']:+.3f} Q {r['Q']:.3f} Pinc {r['p_inc']:.2f} Pac {r['p_ac']:.2f}")
        if r["c"]<=CAP and r["p_inc"]<=1.10 and r["p_ac"]<=1.10: ok.append((a,r["Q"]))
    if not ok: print("no feasible a"); continue
    qm=min(q for _,q in ok); a=min(a for a,q in ok if q<=qm+0.005); sel[t]=a; print("selected a",a)
for t in "EW":
    if t not in sel: continue
    a=sel[t]; ev=EVS[t]; r=rat(ev,f"BLEND_{a}"); print(f"\n=== {t} TEST a={a} vs BASE: c {r['c']:+.3f} Q {r['Q']:.3f} psd {r['psd']:.2f} marg {r['marg']:.2f} Pinc {r['p_inc']:.2f} Pac {r['p_ac']:.2f}")
    print(f" V1 c<=0.02 & temporal<=1.10: {r['c']<=0.02 and r['p_inc']<=1.10 and r['p_ac']<=1.10}")
    print(f" V2 Q<= {0.65 if t=='E' else 0.80}: {r['Q']<=(0.65 if t=='E' else 0.80)}; LS7a RP_S pipeline ref c {ref[t][0]:+.3f} Q {ref[t][1]:.3f}; |dQ|={abs(r['Q']-ref[t][1]):.3f} (V4 <=0.05: {abs(r['Q']-ref[t][1])<=0.05})")
    pa=rat(ev,f"BLEND_{a}","PANDA"); print(f" MAE ratio pipeline/Panda {pa['mae720']:.3f}; BASE/Panda {rat(ev,'BASE','PANDA')['mae720']:.3f}; pipeline/SEAS {rat(ev,f'BLEND_{a}','SEAS')['mae720']:.3f}; Panda/SEAS {rat(ev,'PANDA','SEAS')['mae720']:.3f}")
    d=R[R.dataset.isin(ev)]; g=d[d.arm==f"BLEND_{a}"].set_index(["dataset","series"]); b=d[d.arm=="PANDA"].set_index(["dataset","series"]); u=g.index.intersection(b.index); lr=np.log(g.loc[u].mae720.values/b.loc[u].mae720.values)
    rng=np.random.default_rng(0); bs=[np.exp(lr[rng.integers(0,len(lr),len(lr))].mean()) for _ in range(2000)]; print(f" V3 vs Panda 95% CI [{np.percentile(bs,2.5):.3f},{np.percentile(bs,97.5):.3f}] (n={len(lr)} series)")
    for ds in ev:
        if len(ev)>1: rr=rat([ds],f"BLEND_{a}"); print(f"   {ds}: c {rr['c']:+.3f} Q {rr['Q']:.3f} vsPanda {rat([ds],f'BLEND_{a}','PANDA')['mae720']:.3f}")
