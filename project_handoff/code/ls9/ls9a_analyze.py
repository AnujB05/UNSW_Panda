import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
R=pd.read_csv("out/ls9a_rows.csv"); I={a:d.set_index("series") for a,d in R.groupby("arm")}
def rat(arm,base="BASE",idx=None):
    g,b=I[arm],I[base]; u=g.index.intersection(b.index) if idx is None else idx; g,b=g.loc[u],b.loc[u]
    r={m:GM(g[m].values/(b[m].values+1e-9)) for m in ("mae720","psd","marg","p_inc","p_ac","spread")}; r["Q"]=float(np.sqrt(r["psd"]*r["marg"])); r["c"]=r["mae720"]-1; return r
print("n systems:",len(I["BASE"]))
print("=== frontier (test, ratios to BASE) ===")
A=[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]; F={}
for a in A:
    r=rat(f"BLEND_{a}"); F[a]=r; print(f"a={a}: c {r['c']:+.3f} Q {r['Q']:.3f} psd {r['psd']:.2f} marg {r['marg']:.2f} P-INC {r['p_inc']:.2f} P-AC {r['p_ac']:.2f} spread {r['spread']:.2f}")
print("\n=== frozen points ===")
for a,cap in ((0.5,0.05),(0.7,0.10),(0.9,0.15)):
    r=F[a]; print(f"a={a} cap {cap}: c {r['c']:+.3f} (<= {cap+0.01}: {r['c']<=cap+0.01}) Q {r['Q']:.3f} P-INC {r['p_inc']:.2f} P-AC {r['p_ac']:.2f} temporal<=1.10: {r['p_inc']<=1.10 and r['p_ac']<=1.10}")
print("U1 TRANSFER (all three):",all(F[a]["c"]<=cap+0.01 and F[a]["p_inc"]<=1.10 and F[a]["p_ac"]<=1.10 for a,cap in ((0.5,0.05),(0.7,0.10),(0.9,0.15))))
q=F[0.7]["Q"]; print(f"U2 GAIN: Q {q:.3f} <= 0.60: {q<=0.60}; |Q-0.502| = {abs(q-0.502):.3f} <= 0.05: {abs(q-0.502)<=0.05}")
# U3: series-level gm of R/Panda MAE at 336/720 from rows? rows only hold mae720-region aggregate; recompute from chains
y=np.load("out/ls9a_windows.npz",allow_pickle=True); Y,G=y["y"],y["grp"]; Pb=np.load("out/ls9a_R_chain.npy"); Pc=np.load("out/ls9a_panda_chain.npy")
for h,ref in ((336,1.0145),(720,1.0020)):
    er=np.abs(Pb[:,:h]-Y[:,:h]).mean(1); ep=np.abs(Pc[:,:h]-Y[:,:h]).mean(1)
    sysr=[GM(er[G==g]/ep[G==g]) for g in sorted(set(G))]; print(f"U3 h{h}: R/Panda series-level gm (window gm per system then gm) {GM(sysr):.4f} (dev {ref}) within 0.03: {abs(GM(sysr)-ref)<=0.03}; mean-of-means {er.mean()/ep.mean():.4f}")
print("U4 monotone: Q decreasing",all(F[A[i]]["Q"]>=F[A[i+1]]["Q"]-1e-9 for i in range(9)),"| c increasing",all(F[A[i]]["c"]<=F[A[i+1]]["c"]+1e-9 for i in range(9)))
print("\n=== bootstrap over systems (a=0.7) ===")
rng=np.random.default_rng(0); sy=sorted(set(R.series)); qs=[];cs=[]
for _ in range(2000):
    s=list(rng.choice(sy,len(sy))); g=pd.concat([I["BLEND_0.7"].loc[[t]] for t in s]); b=pd.concat([I["BASE"].loc[[t]] for t in s])
    qs.append(np.sqrt(GM(g.psd.values/(b.psd.values+1e-9))*GM(g.marg.values/(b.marg.values+1e-9)))); cs.append(GM(g.mae720.values/(b.mae720.values+1e-9))-1)
print(f"Q 95% CI [{np.percentile(qs,2.5):.3f},{np.percentile(qs,97.5):.3f}]  c 95% CI [{np.percentile(cs,2.5):+.3f},{np.percentile(cs,97.5):+.3f}]")
d=np.log((I['BLEND_0.7'].marg+1e-9)/(I['BASE'].marg+1e-9)).values/2+np.log((I['BLEND_0.7'].psd+1e-9)/(I['BASE'].psd+1e-9)).values/2
print("fraction of systems with Q improved (a=0.7):",round(float(np.mean(d<0)),2))
print("PANDA vs BASE mae720 ratio:",round(rat("PANDA")["mae720"],3),"| BLEND_0.7 vs PANDA mae720:",round(GM(I['BLEND_0.7'].mae720.values/I['PANDA'].mae720.values),3),"| PROJ_1.0 c/Q:",round(rat("PROJ_1.0")["c"],3),round(rat("PROJ_1.0")["Q"],3))
