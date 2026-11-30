import numpy as np, pandas as pd
rng=np.random.default_rng(0); O="/home/claude/ls30/"; DS=["ETTh1","ETTh2","weather","electricity","traffic","solar"]; PRI=["electricity","traffic","solar"]; DEV=["ETTh1","ETTh2","weather"]
TASKS=["T1","T2","T3","T4","T5","T6"]; PATH=["T1","T3","T4","T5","T6"]; B=2000
C=pd.read_csv(O+"ls30_cost.csv"); GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
def mat(tk,cu,arm,ds): s=C[(C.task==tk)&(C.cu==cu)&(C.arm==arm)&(C.ds==ds)].sort_values("series"); return s.cost.values
def red(tk,cu,a,b,dss,boot=False):
    A={d:mat(tk,cu,a,d) for d in dss}; Bm={d:mat(tk,cu,b,d) for d in dss}
    def f(ix): return np.mean([1-A[d][ix[d]].mean()/max(Bm[d][ix[d]].mean(),1e-9) for d in dss])
    base={d:np.arange(len(A[d])) for d in dss}; pt=f(base)
    if not boot: return pt
    bs=[f({d:rng.integers(0,len(A[d]),len(A[d])) for d in dss}) for _ in range(B)]; return pt,np.percentile(bs,2.5),np.percentile(bs,97.5)
fmt=lambda r: f"{r[0]:+.3f} [{r[1]:+.3f},{r[2]:+.3f}]"
print("mean cost by arm (all six datasets equal weight), cu=5:")
tab=pd.DataFrame({tk:{a:np.mean([mat(tk,5,a,d).mean() for d in DS]) for a in ("F","V1","M","D","N","CM1","CMV","ENSQ")} for tk in TASKS}).round(3); print(tab.to_string())
print("\n== S1: V1 vs best deployable calibrated margin (better of CM1, CMV per task, pooled)")
S1={}
for tk in ("T1","T3","T4","T6"):
    cm=min(("CM1","CMV"),key=lambda a: np.mean([mat(tk,5,a,d).mean() for d in DS])); r=red(tk,5,"V1",cm,DS,True); S1[tk]=r; print(f"{tk} V1 vs {cm}: {fmt(r)}   (CM1 {red(tk,5,'V1','CM1',DS):+.3f}, CMV {red(tk,5,'V1','CMV',DS):+.3f}; vs M {red(tk,5,'V1','M',DS):+.3f})")
H1=not any(S1[t][0]>=.05 and S1[t][1]>0 for t in S1); print("S1 => H1 (amplitude-only) supported:",H1)
print("\n== S2: ENSQ vs comparators (reduction, 95% CI by series), cu=5, pooled six datasets")
win=[]
for tk in PATH:
    comp=("F","V1","M","CM1","CMV"); rs={c:red(tk,5,"ENSQ",c,DS,True) for c in comp}; best=min(comp,key=lambda c: np.mean([mat(tk,5,c,d).mean() for d in DS]))
    ok=all(rs[c][0]>=.05 and rs[c][1]>0 for c in comp); nd=sum(all(mat(tk,5,"ENSQ",d).mean()<mat(tk,5,c,d).mean() for c in comp) for d in DS)
    win.append(ok and nd>=4); print(f"{tk}: "+" | ".join(f"vs {c} {fmt(rs[c])}" for c in comp)+f" || best comparator {best}; beats all by>=5%,CI>0: {ok}; datasets where ENSQ < every comparator: {nd}/6")
print("S2 tasks passing:",sum(win),"=> H2 supported (>=3):",sum(win)>=3)
print("\n== S3: ramp: V1 vs N (iid noise), V1 vs D, V1 vs M, ENSQ vs V1 (T5, cu=5)")
for c in ("N","D","M"): print(f"V1 vs {c}: {fmt(red('T5',5,'V1',c,DS,True))}")
print(f"ENSQ vs V1: {fmt(red('T5',5,'ENSQ','V1',DS,True))}"); r3=red('T5',5,'V1','N',DS,True); print("S3 => H3 (spectrum needed):",r3[0]>=.05 and r3[1]>0)
print("\n== S4: per-step reserve T2 (cu5, r.5): F vs V1 vs ENSQ vs CM1/CMV"); 
for a in ("V1","ENSQ","CM1","CMV","M"): print(f"{a} vs F: {fmt(red('T2',5,a,'F',DS,True))}")
print("\n== per dataset reduction vs F (cu=5), arms V1 / CM1 / CMV / ENSQ, path tasks")
for tk in PATH:
    print(tk,{d:[round(red(tk,5,a,'F',[d]),2) for a in ("V1","CM1","CMV","ENSQ")] for d in DS})
print("\n== cu sensitivity (descriptive): ENSQ vs best of F,V1,M,CM1,CMV per task, pooled")
for cu in (2,10):
    print(f"cu {cu}:",{tk: round(red(tk,cu,"ENSQ",min(("F","V1","M","CM1","CMV"),key=lambda c: np.mean([mat(tk,cu,c,d).mean() for d in DS])),DS),3) for tk in PATH})
print("\n== S5 MAE (c = geo-mean mae720 ratio - 1 vs seasonal mean)")
Q=pd.read_csv(O+"ls30_q.csv"); rows=[]
for d in DS:
    s=Q[(Q.group==d)&(Q.op=="SEAS")].set_index("series"); r={"ds":d}
    for op in ("F","V1_a0.2","V1_a0.4","V1_a0.6"):
        x=Q[(Q.group==d)&(Q.op==op)].set_index("series").loc[s.index]; r[op]=GM(x.mae720/s.mae720)-1
    R=pd.read_csv(f"/home/claude/ls22/out/ck/rows_{d}_s1.csv"); rs=R[R.base=="B2_seasonal"]; sb=rs[rs.op=="BASE"].set_index("series")
    for op in ("STACK","L1STACK","UEC"):
        x=rs[rs.op==op].set_index("series").loc[sb.index]; r[op+"_on_seas"]=GM(x.mae720/sb.mae720)-1
    best=[]
    for b in ("B1_panda","B2_seasonal","B3_ridge","B4_s0"):
        rb=R[R.base==b]; u=rb[rb.op=="UEC"].set_index("series"); best.append(GM(u.mae720.values/sb.loc[u.index].mae720.values)-1)
    r["bestUEC_single"]=min(best); rows.append(r)
M=pd.DataFrame(rows).set_index("ds"); print(M.round(3).to_string()); print("median over datasets:"); print(M.median().round(3).to_string())
print("UEC rule: bestUEC beats F by >=2% on >=4/6:",int(((M["F"]-M["bestUEC_single"])>=.02).sum()),"of 6 datasets")
