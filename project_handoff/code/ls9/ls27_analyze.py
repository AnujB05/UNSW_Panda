import numpy as np, pandas as pd
from scipy.stats import wasserstein_distance as W1
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean())); rng=np.random.default_rng(0); DSP=["electricity","traffic","solar"]; DSD=["ETTh1","ETTh2","weather"]
print("== Part A diagnostics"); print(pd.read_csv("/home/claude/ls22/out/ls27_diag.csv").round(3).to_string(index=False))
Qd=pd.read_csv("/home/claude/ls22/out/ls27_q.csv"); idx={k:d.set_index("series") for k,d in Qd.groupby(["group","op"])}
def Q(g,op): x=idx[(g,op)]; y=idx[(g,"A")]; u=x.index.intersection(y.index); r=lambda m: GM(x.loc[u][m].values/(y.loc[u][m].values+1e-12)); return float(np.sqrt(r("psd")*r("marg")))
D=pd.read_csv("/home/claude/ls22/out/ls27_dec.csv"); S=pd.read_csv("/home/claude/ls22/out/ls27_scen.csv")
def cost(ds,task,r,arm): s=D[(D.ds==ds)&(D.task==task)&(D.r==r)&(D.arm==arm)]; return s.cost.mean()
def w1(ds,arm): s=S[S.ds==ds]; return W1(s[s.arm==arm].S.values,s[s.arm=="A"].St.values)
def table(dss,label):
    print(f"\n== {label}")
    out={}
    for v in ("V0","V1","V2"):
        q=np.mean([Q(d,v) for d in dss]); red_peak=np.mean([1-cost(d,"peak",0.0,v)/cost(d,"peak",0.0,"A") for d in dss]); red_peak_D=np.mean([1-cost(d,"peak",0.0,v)/cost(d,"peak",0.0,"D") for d in dss])
        res_vsA=np.mean([1-cost(d,"res",0.5,v)/cost(d,"res",0.5,"A") for d in dss]); res_vsD=np.mean([1-cost(d,"res",0.5,v)/cost(d,"res",0.5,"D") for d in dss]); wv=np.mean([w1(d,v) for d in dss]); wa=np.mean([w1(d,"A") for d in dss]); wd=np.mean([w1(d,"D") for d in dss])
        out[v]=dict(Q=q,peakA=red_peak,peakD=red_peak_D,resA=res_vsA,resD=res_vsD,W=wv,WA=wa)
        print(f"{v}: Q {q:.2f} | peak cost red vs A {red_peak:+.3f} vs D {red_peak_D:+.3f} | reserve red vs A {res_vsA:+.3f} vs D {res_vsD:+.3f} | storage W1 {wv:.1f} (A {wa:.1f}, D {wd:.1f})")
    return out
dev=table(DSD,"DEV (selection)")
def req(o,ref):
    return dict(R1=o["Q"]<=ref["Q"]+.05,R2=o["peakA"]>=ref["peakA"]-.05,R3=(o["W"]<=o["WA"]) and o["W"]<ref["W"],R4=o["resA"]>=-.02)
sel=[v for v in ("V1","V2") if all(req(dev[v],dev["V0"]).values())]
for v in ("V1","V2"): print("dev requirements",v,req(dev[v],dev["V0"]))
print("SELECTED on dev:",sel)
prim=table(DSP,"PRIMARY (electricity, traffic, solar)")
for v in ("V1","V2"): print("primary requirements",v,req(prim[v],prim["V0"]))
print("\nper primary dataset: storage W1 by arm and reserve cost"); 
for d in DSP+DSD: print(d,{a:round(w1(d,a),1) for a in ("A","D","V0","V1","V2")}, "peak-cost",{a:round(cost(d,"peak",0.0,a),2) for a in ("A","V0","V1","V2")},"res-cost",{a:round(cost(d,"res",0.5,a),3) for a in ("A","V0","V1","V2")})
