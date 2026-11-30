import numpy as np, pandas as pd, glob
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
new=pd.concat([pd.read_csv(f) for f in glob.glob("/home/claude/ls22/out/ck/rows_*_s*.csv")])
A18=pd.read_csv("/home/claude/ls18/out/ls18_rows.csv"); A19=pd.read_csv("/home/claude/ls19/out/ls19_rows.csv"); C21=pd.read_csv("/home/claude/ls21/out/ls21_control_rows.csv")
old=pd.concat([A18[A18.op.isin(["BASE","UEC"])|((A18.op=="OURS")&(A18.a==0.4))],A19[A19.op=="STACK"],C21]); old=old[old.group.isin(["electricity","traffic","solar"])].assign(seed=0)
old=old[~((old.op=="UEC")&False)]
D=pd.concat([new,old]); D=D[(D.op!="OURS")|(D.a==0.4)]
idx={k:d.set_index("series") for k,d in D.groupby(["group","base","seed","op"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(k,op): x=idx[k+(op,)]; y=idx[k+("BASE",)]; return ratio(x,y,"mae720")-1,float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
cells=sorted({k[:3] for k in idx}); OPS=["UEC","STACK","L1STACK","OURS","L1STACK_OURS"]
rows=[]
for k in cells:
    if all(k+(o,) in idx for o in OPS+["BASE"]): rows.append(dict(ds=k[0],base=k[1],seed=k[2],**{f"{o}_{n}":v for o in OPS for n,v in zip("cQ",cq(k,o))}))
T=pd.DataFrame(rows); T.to_csv("/home/claude/ls22/out/ls22_cells.csv",index=False); n=len(T)
print(f"cells {n} (datasets {sorted(T.ds.unique())}, seeds {sorted(T.seed.unique())})")
for o in OPS: print(f"{o:13s} median c {T[o+'_c'].median():+.3f} mean c {T[o+'_c'].mean():+.3f} | median Q {T[o+'_Q'].median():.2f} mean Q {T[o+'_Q'].mean():.2f} | c<0 {np.mean(T[o+'_c']<0):.2f} Q<=.8 {np.mean(T[o+'_Q']<=.8):.2f}")
cm,qm="L1STACK_OURS_c","L1STACK_OURS_Q"
H1=np.mean(T[cm]<0)>=.75 and T[cm].median()<=T.UEC_c.median()-.03; H2=np.mean(T[qm]<=.8)>=.75 and T[qm].median()<=.65; H3=np.mean(T[qm]<T.UEC_Q)>=.75; H4=np.mean(T[cm]<=.02)>=.80
print(f"H1 {H1} (c<0 {np.mean(T[cm]<0):.2f}; med c COMB {T[cm].median():+.3f} vs UEC {T.UEC_c.median():+.3f})\nH2 {H2} (Q<=.8 {np.mean(T[qm]<=.8):.2f}, med Q {T[qm].median():.2f})\nH3 {H3} ({np.mean(T[qm]<T.UEC_Q):.2f})\nH4 {H4} ({np.mean(T[cm]<=.02):.2f})")
print("\nper dataset (median over bases and seeds)"); print(T.groupby("ds")[[o+s for o in ["UEC","STACK","L1STACK_OURS","OURS"] for s in ("_c","_Q")]].median().round(3).to_string())
print("\nper base (median)"); print(T.groupby("base")[[o+s for o in ["UEC","L1STACK_OURS"] for s in ("_c","_Q")]].median().round(3).to_string())
print("\nseed consistency (median COMB c, Q by seed)"); print(T.groupby("seed")[[cm,qm,"UEC_c"]].median().round(3).to_string())
print("\npanda-base cells"); print(T[T.base=="B1_panda"][["ds","seed","UEC_c","UEC_Q","L1STACK_OURS_c","L1STACK_OURS_Q","OURS_c","OURS_Q"]].round(3).to_string(index=False))
print("\nCOMB harm cells (c>0.02):"); print(T[T[cm]>.02][["ds","base","seed",cm,qm]].round(3).to_string(index=False))
