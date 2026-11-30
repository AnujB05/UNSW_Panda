import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
R12=pd.read_csv("/home/claude/ls12/out/ls12_rows.csv"); R11=pd.read_csv("/home/claude/ls11/out/ls11_rows.csv"); R11=R11[R11.op.isin(["BASE","SEQ"])]
A=pd.concat([R11,R12[~R12.op.str.startswith("GDOSE")]]); REAL=["ETT","weather","electricity","traffic","solar"]
idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op","a"])}
def get(g,b,op):
    for k in idx:
        if k[:3]==(g,b,op): return idx[k]
def ratio(g,b,op,a,m):
    x=idx[(g,b,op,a)]; y=idx[(g,b,"BASE",0.0)]; u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op,a): return ratio(g,b,op,a,"mae720")-1, float(np.sqrt(ratio(g,b,op,a,"psd")*ratio(g,b,op,a,"marg")))
AG=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def qfront(g,b,c0):
    pts=sorted([(0.0,1.0)]+[cq(g,b,"SEQ",a) for a in AG])
    if c0>=pts[-1][0]: return pts[-1][1]
    return float(np.interp(c0,[p[0] for p in pts],[p[1] for p in pts]))
def gcq(g,b,am,d0):
    op=f"G_{am}_{d0}"; k=[k for k in idx if k[:3]==(g,b,op)][0]; return cq(g,b,op,k[3])
cells=sorted({(g,b) for g,b in zip(A.group,A.base) if g in REAL})
def report(am,d0,full=False):
    c=np.array([gcq(g,b,am,d0)[0] for g,b in cells]); q=np.array([gcq(g,b,am,d0)[1] for g,b in cells])
    cs=np.array([cq(g,b,"SEQ",0.4)[0] for g,b in cells]); qs=np.array([cq(g,b,"SEQ",0.4)[1] for g,b in cells])
    qf=np.array([qfront(g,b,ci) for (g,b),ci in zip(cells,c)])
    a1=(c<=0.02).sum()>=23 and c.max()<=0.05; a2=q.mean()<=qs.mean()+0.04 and (q<=0.8).mean()>=0.9
    a3=(cs.mean()-c.mean())>=0.005 and a2; a4=np.mean(q<=qf-0.02)>=0.6
    s=f"G a_max={am} d0={d0}: c<=.02 {int((c<=.02).sum())}/25 maxc {c.max():+.3f} meanc {c.mean():+.4f} | meanQ {q.mean():.3f} (SEQ.4 {qs.mean():.3f}, c {cs.mean():+.4f}) Q<=.8 {(q<=.8).mean():.2f} | beats-frontier(>=.02) {np.mean(q<=qf-0.02):.2f} | A1 {a1} A2 {a2} A3 {a3} A4 {a4}"
    print(s)
    if full:
        print("\ncell detail: cell | G1 c,Q | SEQ.4 c,Q | frontier Q at G1 c")
        for i,(g,b) in enumerate(cells): print(f"  {g:11s}{b:11s} {c[i]:+.3f},{q[i]:.2f} | {cs[i]:+.3f},{qs[i]:.2f} | {qf[i]:.2f}")
        print("\nA5 downstream, median over cells G1/SEQ.4 ratio-of-ratios:")
        for m in ("ds_peak","ds_exc","ds_ramp","ds_f1"):
            k=[k for k in idx if k[:3]==(cells[0][0],cells[0][1],f"G_{am}_{d0}")][0][3]
            print("  ",m,f"{np.median([ratio(g,b,f'G_{am}_{d0}',[kk for kk in idx if kk[:3]==(g,b,f'G_{am}_{d0}')][0][3],m)/ratio(g,b,'SEQ',0.4,m) for g,b in cells]):.3f}")
report(0.6,0.5,True)
print("\nSENSITIVITY GRID")
for am in (0.4,0.6,0.8):
    for d0 in (0.3,0.5,0.7): report(am,d0)
print("\nCHAOTIC (descriptive; LS9a frontier SEQ a=0.5 c+.047, a=.7 +.088) and EXCHANGE holdout")
for g in ("chaotic","exchange"):
    for b in sorted({b for gg,b in zip(A.group,A.base) if gg==g}):
        try: c,q=gcq(g,b,0.6,0.5); c4,q4=cq(g,b,"SEQ",0.4); print(f"  {g:9s}{b:11s} G1 c {c:+.3f} Q {q:.2f} | SEQ.4 c {c4:+.3f} Q {q4:.2f}")
        except Exception as e: print(g,b,"err",e)
