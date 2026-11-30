import numpy as np, pandas as pd, glob
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
D=pd.concat([pd.read_csv(f) for f in glob.glob("/home/claude/ls22/out/ck/r24_*.csv")]); idx={k:d.set_index("series") for k,d in D.groupby(["group","base","op"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(k,op): x=idx[k+(op,)]; y=idx[k+("BASE",)]; return ratio(x,y,"mae720")-1,float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
OPS=["EQ","MED","BT","FB","BEST1","COMB","ORACLE"]; cells=sorted({k[:2] for k in idx}); T=pd.DataFrame([dict(ds=g,base=b,**{f"{o}_{n}":v for o in OPS for n,v in zip("cQ",cq((g,b),o))}) for g,b in cells]); T.to_csv("/home/claude/ls22/out/ls24_cells.csv",index=False)
print("cells",len(T))
for o in OPS: print(f"{o:7s} median c {T[o+'_c'].median():+.3f} mean c {T[o+'_c'].mean():+.3f} | median Q {T[o+'_Q'].median():.2f}")
b1=T.BEST1_c.median(); orc=T.ORACLE_c.median(); print(f"\nR2 headroom: ORACLE {orc:+.3f} vs BEST1 {b1:+.3f}, diff {orc-b1:+.3f} -> headroom exists (>=0.02): {orc<=b1-.02}")
for o in ("EQ","MED","BT","FB","COMB"):
    R1=T[o+"_c"].median()<=b1-.02 and T[o+"_Q"].median()<=T.BEST1_Q.median()+.05; gap=(T.BEST1_c.mean()-T[o+"_c"].mean())/(T.BEST1_c.mean()-T.ORACLE_c.mean())
    print(f"{o:5s} R1 pass {R1} | c-BEST1 {T[o+'_c'].median()-b1:+.3f} | share of oracle gap closed (means) {gap:.2f}")
print(f"R3 EQ non-inferior: {T.EQ_c.median()<=b1+.01 and T.EQ_Q.median()<=T.BEST1_Q.median()+.05}")
print("\nper dataset median c:"); print(T.groupby("ds")[[o+'_c' for o in OPS]].median().round(3).to_string()); print("\nper base median c:"); print(T.groupby("base")[[o+'_c' for o in OPS]].median().round(3).to_string())
