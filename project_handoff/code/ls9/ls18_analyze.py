import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
A=pd.read_csv("/home/claude/ls18/out/ls18_rows.csv"); idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op","a"])}
def get(g,b,op,a=None):
    ks=[k for k in idx if k[:3]==(g,b,op) and (a is None or abs(k[3]-a)<1e-9)]; return idx[ks[0]]
def gmean(x,m): return GM(x[m].values)
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op,a=None):
    x=get(g,b,op,a); y=get(g,b,"BASE"); return ratio(x,y,"mae720")-1, float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
AG=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
cells=sorted({(g,b) for g,b,_,_ in idx}); n=len(cells)
U=np.array([cq(g,b,"UEC") for g,b in cells]); O=np.array([cq(g,b,"OURS",0.4) for g,b in cells]); UO=np.array([cq(g,b,"UEC_OURS") for g,b in cells])
coef=np.array([get(g,b,"UEC")["a"].iloc[0] if "a" in get(g,b,"UEC") else np.nan for g,b in cells])
coef=np.array([[k[3] for k in idx if k[:3]==(g,b,"UEC")][0] for g,b in cells])
U1=np.mean(U[:,0]<=O[:,0]-0.01)>=0.5; U2=np.mean(O[:,1]<=U[:,1]-0.05)>=0.8
U3=np.mean(UO[:,1]<=0.8)>=0.8 and np.mean(UO[:,0]<=U[:,0]+0.02)>=0.75
print(f"cells {n}\nUEC: mean c {U[:,0].mean():+.4f} mean Q {U[:,1].mean():.3f} median Q {np.median(U[:,1]):.3f} Q>=.95 in {np.mean(U[:,1]>=0.95):.2f}; chosen coef median {np.median(coef):.2f}")
print(f"OURS a=.4: mean c {O[:,0].mean():+.4f} mean Q {O[:,1].mean():.3f} | UEC+OURS: mean c {UO[:,0].mean():+.4f} mean Q {UO[:,1].mean():.3f} Q<=.8 {np.mean(UO[:,1]<=.8):.2f}")
print(f"U1 (UEC better MAE by>=.01 in >=50%): {U1} ({np.mean(U[:,0]<=O[:,0]-0.01):.2f})   U2 (ours Q lower by>=.05 in >=80%): {U2} ({np.mean(O[:,1]<=U[:,1]-0.05):.2f})   U3 composition: {U3} (Q<=.8 {np.mean(UO[:,1]<=.8):.2f}, c within +.02 of UEC {np.mean(UO[:,0]<=U[:,0]+0.02):.2f})")
# scoreboard
mets=["mae720","psd","marg","spread","p_inc","p_ac","ds_peak","ds_exc","ds_ramp","ds_f1"]; arms=["BASE","UEC","OURS","UEC_OURS"]; hit=[];tot=0; per={m:[] for m in mets}
def val(g,b,op,m):
    x=get(g,b,op,0.4 if op=="OURS" else None)[m]
    return abs(np.log(np.clip(x,1e-3,1e3))).mean() if m=="spread" else x.mean()
for g,b in cells:
    for m in mets:
        v={op:val(g,b,op,m) for op in arms}; best=(max if m=="ds_f1" else min)(v.values())
        ok={op:(v[op]>=best*0.99 if m=="ds_f1" else v[op]<=best*1.01+1e-9) for op in arms}
        per[m].append(ok["OURS"] or ok["UEC_OURS"]); hit.append(ok["OURS"] or ok["UEC_OURS"]); tot+=1
print(f"U5 scoreboard: OURS or UEC+OURS best/within 1% in {np.mean(hit):.2f} of {tot} (cell,metric) pairs -> {np.mean(hit)>=0.75}")
print("  per metric:",{m:round(float(np.mean(per[m])),2) for m in mets})
print("\ncell: UEC c,Q | OURS.4 c,Q | UEC+OURS c,Q | coef")
for i,(g,b) in enumerate(cells): print(f"  {g:11s}{b:11s} {U[i,0]:+.3f},{U[i,1]:.2f} | {O[i,0]:+.3f},{O[i,1]:.2f} | {UO[i,0]:+.3f},{UO[i,1]:.2f} | {coef[i]}")
