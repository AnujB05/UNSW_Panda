import numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
R=pd.read_csv("/home/claude/ls9c/out/ls9c_rows.csv"); ASSIGN={"electricity":"E","traffic":"E","solar":"W","exchange":"E"}
def tab(dn,arm): return R[(R.dataset==dn)&(R.arm==arm)].set_index("series")
def rat(dn,arm,base,m="mae720"):
    g,b=tab(dn,arm),tab(dn,base); u=g.index.intersection(b.index); return GM(g.loc[u][m].values/(b.loc[u][m].values+1e-9))
def full(dn,arm,base):
    r={m:rat(dn,arm,base,m) for m in ("mae720","psd","marg","p_inc","p_ac")}; r["Q"]=np.sqrt(r["psd"]*r["marg"]); r["c"]=r["mae720"]-1; return r
def ci(dn,arm,base):
    g,b=tab(dn,arm),tab(dn,base); u=g.index.intersection(b.index); lr=np.log(g.loc[u].mae720.values/b.loc[u].mae720.values); rng=np.random.default_rng(0)
    bs=[np.exp(lr[rng.integers(0,len(lr),len(lr))].mean()) for _ in range(2000)]; return np.percentile(bs,2.5),np.percentile(bs,97.5)
res={}
for dn,t in ASSIGN.items():
    n=len(tab(dn,"PANDA")); print(f"\n=== {dn} (assigned net {t}, {n} series) ===")
    for net in "EW":
        r=full(dn,f"PIPE_{net}",f"BASE_{net}"); lo,hi=ci(dn,f"PIPE_{net}","PANDA"); mk="*" if net==t else " "
        print(f"{mk}net {net}: BASE/Panda {rat(dn,f'BASE_{net}','PANDA'):.3f} | PIPE/Panda {rat(dn,f'PIPE_{net}','PANDA'):.3f} CI[{lo:.3f},{hi:.3f}] | PIPE/SEAS {rat(dn,f'PIPE_{net}','SEAS'):.3f} | c {r['c']:+.3f} Q {r['Q']:.3f} psd {r['psd']:.2f} marg {r['marg']:.2f} Pinc {r['p_inc']:.2f} Pac {r['p_ac']:.2f}")
    print(f" Panda/SEAS {rat(dn,'PANDA','SEAS'):.3f}")
    r=full(dn,f"PIPE_{t}",f"BASE_{t}"); lo,hi=ci(dn,f"PIPE_{t}","PANDA"); o="W" if t=="E" else "E"
    T1=hi<1; T2=r["c"]<=0.02 and r["p_inc"]<=1.10 and r["p_ac"]<=1.10; T3=r["Q"]<=0.80; T4=None if dn=="exchange" else rat(dn,f"PIPE_{t}","SEAS")<=1.0
    res[dn]=T1 and T2 and T3; print(f" T1 {T1}  T2 {T2}  T3 {T3}  T4 {T4}  => transfers: {res[dn]}; other-net MAE/assigned {rat(dn,f'BASE_{o}',f'BASE_{t}'):.3f} (>1.05 means assigned better by >5%: {rat(dn,f'BASE_{o}',f'BASE_{t}')>1.05})")
    print(" frontier on this data (descriptive, net",t,"):"," ".join(f"b={b}:c{full(dn,f'FR_{t}_{b}',f'BASE_{t}')['c']:+.3f}/Q{full(dn,f'FR_{t}_{b}',f'BASE_{t}')['Q']:.2f}" for b in (0.1,0.2,0.4,0.6,1.0)))
print("\ntransfer count:",sum(res.values()),"of 4",res)
