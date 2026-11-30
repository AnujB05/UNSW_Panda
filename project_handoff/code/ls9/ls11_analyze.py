import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
R=pd.read_csv("/home/claude/ls11/out/ls11_rows.csv"); REAL=["ETT","weather","electricity","traffic","solar"]
idx={k:d.set_index("series") for k,d in R[R.op!="ENS_set"].groupby(["group","base","op","a"])}
def ratio(g,b,op,a,m):
    x=idx[(g,b,op,a)]; y=idx[(g,b,"BASE",0.0)]; u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op,a): return ratio(g,b,op,a,"mae720")-1, float(np.sqrt(ratio(g,b,op,a,"psd")*ratio(g,b,op,a,"marg")))
AG=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def q_at(g,b,op,c0=0.02):
    pts=sorted([(0.0,1.0)]+[cq(g,b,op,a) for a in AG])
    if pts[-1][0]<c0: return cq(g,b,op,1.0)[1]
    return float(np.interp(c0,[p[0] for p in pts],[p[1] for p in pts]))
cells=sorted({(g,b) for g,b in zip(R.group,R.base) if g in REAL})
print("cells",len(cells))
print("=== matched-cost Q (c=+0.02) per op, mean over cells ===")
OPS=["SEQ","PAR1","PAR2","SEQR"]; qs={op:np.array([q_at(g,b,op) for g,b in cells]) for op in OPS}
for op in OPS: print(f"  {op}: mean Q {qs[op].mean():.3f}; frontier c/Q at a=0.4: {np.mean([cq(g,b,op,0.4)[0] for g,b in cells]):+.3f}/{np.mean([cq(g,b,op,0.4)[1] for g,b in cells]):.3f}")
def frac(op,ref="SEQ"): return float(np.mean(qs[op]<=qs[ref]-0.03))
print(f"\nP1 PARALLEL BEATS SEQ (>=0.03 lower Q at matched cost in >=60% cells): PAR1 {frac('PAR1'):.2f}, PAR2 {frac('PAR2'):.2f} -> {max(frac('PAR1'),frac('PAR2'))>=0.6}")
print(f"   (reverse, SEQ beats PAR1 by >=0.03: {float(np.mean(qs['SEQ']<=qs['PAR1']-0.03)):.2f}; SEQ beats PAR2: {float(np.mean(qs['SEQ']<=qs['PAR2']-0.03)):.2f})")
print(f"P2 RAMP HELPS (SEQR vs SEQ): {frac('SEQR'):.2f} -> {frac('SEQR')>=0.6}   (reverse {float(np.mean(qs['SEQ']<=qs['SEQR']-0.03)):.2f})")
E=R[R.op=="ENS_set"]; c1=[];c2=[]
print("\nP3 ENSEMBLE (a=0.4, K=8):")
for g,b in cells:
    d=E[(E.group==g)&(E.base==b)]; r1=GM(d.crps/d.base_tail_mae); r2=GM(d.med_tail_mae/d.base_tail_mae); c1.append(r1<=0.97); c2.append(r2<=1.02); print(f"  {g:11s}{b:11s} CRPS/baseMAE {r1:.3f}  median-member MAE/base {r2:.3f}")
print(f"  CRPS <=0.97 in {np.mean(c1):.2f} of cells; median MAE <=1.02 in {np.mean(c2):.2f} of cells -> P3 {np.mean(c1)>=0.6 and np.mean(c2)>=0.6}")
print("\nP4 DOWNSTREAM at a=0.4 (median over cells of OURS/base GM ratio):")
for op in ("SEQ","PAR1","PAR2"): print("  "+op,"  ".join(f"{m}: {np.median([ratio(g,b,op,0.4,m) for g,b in cells]):.2f}" for m in ("ds_peak","ds_exc","ds_ramp","ds_f1")))
print("\ncell detail (matched-cost Q: SEQ / PAR1 / PAR2 / SEQR):")
for i,(g,b) in enumerate(cells): print(f"  {g:11s}{b:11s}"+" / ".join(f"{qs[op][i]:.2f}" for op in OPS))
