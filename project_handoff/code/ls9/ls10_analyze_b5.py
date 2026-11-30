import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
R=pd.concat([pd.read_csv("/home/claude/ls10/out/ls10_rows.csv"),pd.read_csv("/home/claude/ls10/out/ls10_rows_b5.csv")]); REAL=["ETT","weather","electricity","traffic","solar"]; BASES=["B1_panda","B2_seasonal","B3_ridge","B4_s0","B5_chronos"]; OPS=["OURS","C1","C2","C3","C4"]
idx={k:d.set_index("series") for k,d in R.groupby(["group","base","op","a"])}
def ratio(g,b,op,a,m):
    x=idx[(g,b,op,a)]; y=idx[(g,b,"BASE",0.0)]; u=x.index.intersection(y.index); return GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12))
def cq(g,b,op,a): return ratio(g,b,op,a,"mae720")-1, float(np.sqrt(ratio(g,b,op,a,"psd")*ratio(g,b,op,a,"marg")))
AG=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def q_at(g,b,op,c0=0.02):
    pts=sorted([(0.0,1.0)]+[cq(g,b,op,a) for a in AG])
    if pts[-1][0]<c0: return cq(g,b,op,1.0)[1]
    cs=[p[0] for p in pts]; qs=[p[1] for p in pts]
    # first crossing of c0 along sorted-by-c frontier
    return float(np.interp(c0,cs,qs))
print("=== cell table (OURS a=0.4: c / Q / spread ratio / DS peak, exc, ramp, F1 ratios) ===")
cells=[(g,b) for g in REAL for b in BASES]+[("chaotic","B1_panda"),("chaotic","B4_s0")]
K1=K2=0; worst=-9; n=0; cell_res={}
for g,b in cells:
    c,q=cq(g,b,"OURS",0.4); sp=ratio(g,b,"OURS",0.4,"spread"); ds=[ratio(g,b,"OURS",0.4,m) for m in ("ds_peak","ds_exc","ds_ramp","ds_f1")]; cell_res[(g,b)]=(c,q,ds)
    print(f"{g:11s} {b:11s} c {c:+.3f} Q {q:.3f} spr {sp:.2f} | peak {ds[0]:.2f} exc {ds[1]:.2f} ramp {ds[2]:.2f} F1 {ds[3]:.2f}")
real=[(g,b) for g,b in cells if g!="chaotic"]
k1=sum(cell_res[x][1]<=0.80 for x in real); k2=sum(cell_res[x][0]<=0.02 for x in real); mx=max(cell_res[x][0] for x in real); ch=[cell_res[("chaotic",b)][0] for b in ("B1_panda","B4_s0")]
print(f"\nK1 REALISM: {k1}/{len(real)} cells Q<=0.80 -> {k1/len(real)>=0.9}")
print(f"K2 COST: {k2}/{len(real)} cells c<=0.02, max c {mx:+.3f} -> {k2/len(real)>=0.9 and mx<=0.05}; chaotic c {ch[0]:+.3f}/{ch[1]:+.3f} <=0.05: {all(c<=0.05 for c in ch)}")
print("\nK3 BEATS CHEAP FIXES (Q at matched c=+0.02; OURS lower by >=0.03):")
for comp in OPS[1:]:
    wins=[]; 
    for g,b in real: wins.append(q_at(g,b,"OURS")<=q_at(g,b,comp)-0.03)
    print(f"  vs {comp}: {sum(wins)}/{len(wins)} cells -> {np.mean(wins)>=0.6}   (mean Q ours {np.mean([q_at(g,b,'OURS') for g,b in real]):.3f}, {comp} {np.mean([q_at(g,b,comp) for g,b in real]):.3f})")
print("\nK4 DOWNSTREAM (median over bases per group, OURS/base GM ratio at a=0.4):")
names=["ds_peak","ds_exc","ds_ramp","ds_f1"]; ok=[]
for i,m in enumerate(names):
    per=[np.median([cell_res[(g,b)][2][i] for b in BASES]) for g in REAL]; print(f"  {m}: "+" ".join(f"{g}:{v:.2f}" for g,v in zip(REAL,per)))
    if i<3: ok.append(sum(v<=0.90 for v in per)>=4)
f1=np.median([cell_res[x][2][3] for x in real]); print(f"  K4 per-metric (>=4/5 groups <=0.90): {dict(zip(names[:3],ok))}; F1 median ratio {f1:.2f} (>=0.95: {f1>=0.95}) -> {all(ok) and f1>=0.95}")
print("\nK5 SEEDS (B4 seeds 0,1,2; Q<=0.80 and c<=0.02):")
for g in REAL:
    rr=[cq(g,f"B4_s{s}","OURS",0.4) for s in (0,1,2)]; print(f"  {g}: "+" ".join(f"s{s}: c {c:+.3f} Q {q:.2f}" for s,(c,q) in enumerate(rr)), "->", all(q<=0.8 and c<=0.02 for c,q in rr))
print("\n=== exchange (descriptive) ==="); 
for b in ["B1_panda","B2_seasonal","B3_ridge","B4_s0"]: c,q=cq("exchange",b,"OURS",0.4); print(f"  {b}: c {c:+.3f} Q {q:.3f}")
print("\n=== frontier summary (mean over real cells) c / Q by a ===")
for op in OPS: print(op,"  ".join(f"a={a}: {np.mean([cq(g,b,op,a)[0] for g,b in real]):+.3f}/{np.mean([cq(g,b,op,a)[1] for g,b in real]):.2f}" for a in (0.2,0.4,0.6,1.0)))
