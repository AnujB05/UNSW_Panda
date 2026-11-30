import numpy as np, pandas as pd, itertools
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
A=pd.read_csv("/home/claude/ls14/out/ls14_rows.csv"); S=pd.read_csv("/home/claude/ls11/out/ls11_rows.csv").query("op=='SEQ' and a==0.4")
idx={k:d.set_index("series") for k,d in A.groupby(["group","base","op"])}; sidx={k:d.set_index("series") for k,d in S.groupby(["group","base"])}
def ratio(x,y,m): u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op): x=idx[(g,b,op)]; y=idx[(g,b,"BASE")]; return ratio(x,y,"mae720")-1, float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
cells=sorted({(g,b) for g,b,_ in idx}); dev=[c for c in cells if c[0] in("ETT","weather")]; test=[c for c in cells if c not in dev]
grid=[(p,w,a) for p in("ridge","seasonal","mix2") for w in (0.2,0.4,0.6,0.8) for a in (0.2,0.3,0.4,0.5)]
stat={}
for p,w,a in grid:
    v=[cq(g,b,f"COMBO_{p}_{w}_{a}") for g,b in dev]; stat[(p,w,a)]=(np.mean([x[0] for x in v]),max(x[0] for x in v),np.mean([x[1] for x in v]))
ok=[k for k,v in stat.items() if v[0]<=0 and v[1]<=0.03]
sel=min(ok,key=lambda k:stat[k][2]) if ok else min(stat,key=lambda k:stat[k][0])
print("dev qualifying:",len(ok),"selected",sel,"dev mean c %.4f max c %.3f meanQ %.3f"%stat[sel])
p,w,a=sel; op=f"COMBO_{p}_{w}_{a}"; pt=f"PART_{p}_{w}"
c=np.array([cq(g,b,op)[0] for g,b in test]); q=np.array([cq(g,b,op)[1] for g,b in test])
def _so(g,b):
    x=sidx[(g,b)]; y=idx[(g,b,"BASE")]; return ratio(x,y,"mae720")-1, float(np.sqrt(ratio(x,y,"psd")*ratio(x,y,"marg")))
so=[_so(g,b) for g,b in test]; co=np.array([x[0] for x in so]); qo=np.array([x[1] for x in so])
cp=np.array([cq(g,b,pt)[0] for g,b in test]); qp=np.array([cq(g,b,pt)[1] for g,b in test])
E1=(c<=0.02).sum()>=13 and c.mean()<=-0.01; E2=(q<=0.8).mean()>=0.85 and q.mean()<=0.60
E3=(co.mean()-c.mean())>=0.01 and q.mean()-qo.mean()<=0.05 and (qp.mean()-q.mean())>=0.2 and (c.mean()-cp.mean())<=0.01; E4=c.max()<=0.05
print(f"TEST (15 cells) COMBO: c<=.02 {(c<=.02).sum()}/15 mean c {c.mean():+.4f} max c {c.max():+.3f} | meanQ {q.mean():.3f} Q<=.8 {(q<=.8).mean():.2f}")
print(f"  OURS alone SEQ.4: mean c {co.mean():+.4f} meanQ {qo.mean():.3f} | PARTNER alone: mean c {cp.mean():+.4f} meanQ {qp.mean():.3f}")
print(f"E1 {E1}  E2 {E2}  E3 {E3}  E4 {E4}")
for i,(g,b) in enumerate(test): print(f"  {g:11s}{b:11s} COMBO c {c[i]:+.3f} Q {q[i]:.2f} | OURS c {co[i]:+.3f} Q {qo[i]:.2f} | PART c {cp[i]:+.3f} Q {qp[i]:.2f}")
print("E5 downstream COMBO/base (median over test cells):","  ".join(f"{m}: {np.median([ratio(idx[(g,b,op)],idx[(g,b,'BASE')],m) for g,b in test]):.2f}" for m in("ds_peak","ds_exc","ds_ramp","ds_f1")))
print("\nDEV top5 by Q among qualifying:"); 
for k in sorted(ok,key=lambda k:stat[k][2])[:5]: print(" ",k,"c %.4f maxc %.3f Q %.3f"%stat[k])
print("\nSENSITIVITY on test (not for selection): chosen partner, other (w,a)")
for w2,a2 in ((0.4,0.4),(0.6,0.4),(0.4,0.3)):
    o=f"COMBO_{p}_{w2}_{a2}"; v=[cq(g,b,o) for g,b in test]; print(f"  w {w2} a {a2}: mean c {np.mean([x[0] for x in v]):+.4f} max c {max(x[0] for x in v):+.3f} meanQ {np.mean([x[1] for x in v]):.3f}")
