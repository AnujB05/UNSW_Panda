import numpy as np, pandas as pd, glob
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
D=pd.concat([pd.read_csv(f) for f in glob.glob("/home/claude/ls22/out/ck/r23_*.csv")])
idx={k:d.set_index("series") for k,d in D.groupby(["group","base","seed","ns","op"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(k,op): x=idx[k+(op,)]; y=idx[k+("BASE",)]; return ratio(x,y,"mae720")-1,float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
rows=[]
for (g,b,s,n) in sorted({k[:4] for k in idx}):
    for op in ("COMB","BEST1_OURS","NOPANDA_OURS"):
        if (g,b,s,n,op) in idx: c,q=cq((g,b,s,n),op); rows.append(dict(ds=g,base=b,seed=s,ns=n,op=op,c=c,Q=q))
T=pd.DataFrame(rows); T.to_csv("/home/claude/ls22/out/ls23_cells.csv",index=False)
P=T[T.ns==0].pivot_table(index=["ds","base","seed"],columns="op",values=["c","Q"]); print("cells",len(P))
for op in ("COMB","BEST1_OURS","NOPANDA_OURS"): print(f"{op:13s} median c {P['c'][op].median():+.3f} mean c {P['c'][op].mean():+.3f} | median Q {P['Q'][op].median():.2f}")
C1=P['c']['COMB'].median()<=P['c']['BEST1_OURS'].median()-.02 and P['Q']['COMB'].median()<=P['Q']['BEST1_OURS'].median()+.05
print(f"C1 {C1}: COMB-BEST1 median c diff {P['c']['COMB'].median()-P['c']['BEST1_OURS'].median():+.3f}; cells COMB better by >0.01: {np.mean(P['c']['COMB']<P['c']['BEST1_OURS']-.01):.2f}, worse by >0.01: {np.mean(P['c']['COMB']>P['c']['BEST1_OURS']+.01):.2f}")
print(f"C2: NOPANDA-COMB median c diff {P['c']['NOPANDA_OURS'].median()-P['c']['COMB'].median():+.3f} (within .02: {abs(P['c']['NOPANDA_OURS'].median()-P['c']['COMB'].median())<=.02})")
print("\nper base median c (COMB / BEST1 / NOPANDA):"); print(P['c'].groupby("base").median().round(3).to_string()); print("\nper dataset:"); print(P['c'].groupby("ds").median().round(3).to_string()); print("\nper dataset Q:"); print(P['Q'].groupby("ds").median().round(2).to_string())
C=T[T.op=="COMB"].pivot_table(index=["ds","base","seed"],columns="ns",values=["c","Q"]); print("\nC3 net seeds")
for n in (1,2): print(f" net seed {n}: c<0 {np.mean(C['c'][n]<0):.2f} Q<=.8 {np.mean(C['Q'][n]<=.8):.2f} median c {C['c'][n].median():+.3f} (seed0 {C['c'][0].median():+.3f}) median Q {C['Q'][n].median():.2f}  -> pass {np.mean(C['c'][n]<0)>=.75 and np.mean(C['Q'][n]<=.8)>=.75 and abs(C['c'][n].median()-C['c'][0].median())<=.03}")
