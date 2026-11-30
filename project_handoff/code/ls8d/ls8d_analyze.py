import re, numpy as np, pandas as pd
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean())); GUARD=1.10
CAPS={"C":[0.05,0.10,0.15],"E":[0.01],"W":[0.01]}; MAIN={"C":0.10,"E":0.01,"W":0.01}
R=pd.read_csv("out/ls8d_rows.csv",low_memory=False); R["uid"]=R.dataset.astype(str)+"|"+R.series.astype(str); diag=pd.read_csv("out/ls8d_diag.csv")
IDX={k:d.set_index("uid") for k,d in R.groupby(["type","dataset","arm"])}
def rat(ty,ds,arm,base="BASE"):
    gs,bs=[],[]
    for d in ds:
        g,b=IDX.get((ty,d,arm)),IDX.get((ty,d,base))
        if g is None or b is None: return None
        u=g.index.intersection(b.index); gs.append(g.loc[u]); bs.append(b.loc[u])
    g,b=pd.concat(gs),pd.concat(bs); r={m:GM(g[m].values/(b[m].values+1e-9)) for m in ("mae720","psd","marg","p_inc","p_ac","spread")}
    r["Q"]=float(np.sqrt(r["psd"]*r["marg"])); r["c"]=r["mae720"]-1; r["n"]=len(g); return r
types=list("CEW")
ev={t:sorted(d for d in R[R.type==t].dataset.unique() if not d.startswith("stop_")) for t in types}; st={t:[f"stop_{t}"] for t in types}
print("=== VALIDITY GATES (V-SANITY not logged in diag; V-CONV and V-FEAS) ===")
valid={}
for t in types:
    cr=pd.read_csv(f"out/ls8d_conv_{t}.csv"); ba=IDX[(t,f"stop_{t}","BASE")].copy(); ba.index=ba.index.str.split("|").str[1]
    def Qc(arm):
        g=cr[cr.arm==arm].copy(); g.index=g.series.astype(str); u=g.index.intersection(ba.index)
        return (np.sqrt(GM(g.loc[u,"psd"].values/(ba.loc[u,"psd"].values+1e-9))*GM(g.loc[u,"marg"].values/(ba.loc[u,"marg"].values+1e-9))), GM(g.loc[u,"mae720"].values/(ba.loc[u,"mae720"].values+1e-9))-1, len(u))
    (q1,c1,n),(q3,c3,_),(q2,c2,_)=Qc("sN"),Qc("s3N"),Qc("lr02")
    L={k:diag[(diag.type==t)&(diag.kind==k)].loss.iloc[0] for k in("conv_sN","conv_s3N")}; dl=abs(L["conv_s3N"]-L["conv_sN"])/abs(L["conv_sN"])
    ok_c=dl<=0.02 and abs(q3-q1)<=0.02 and abs(c3-c1)<=0.01 and abs(q2-q1)<=0.02
    f=rat(t,ev[t],"XW_10.0"); p=rat(t,ev[t],"BLEND8_1.0"); ok_f=f["marg"]<=1.3*p["marg"] and f["psd"]<=1.3*p["psd"]
    valid[t]=ok_c and ok_f
    print(f"{t}: CONV loss rel {dl:.3f} dQ(6000) {q3-q1:+.3f} dc {c3-c1:+.3f} dQ(lr.02) {q2-q1:+.3f} n={n} -> {ok_c} | FEAS XW l=10 psd {f['psd']:.2f} marg {f['marg']:.2f} vs BLEND8(1.0) psd {p['psd']:.2f} marg {p['marg']:.2f} -> {ok_f}")
print("valid types:",[t for t in types if valid[t]])
def fam(f): return sorted({a for a in R.arm.unique() if re.match(rf"{f}_[\d.]+$",a)},key=lambda a:float(a.split("_")[1]))
def choose(t,cap,f):
    best=None
    for a in fam(f):
        r=rat(t,st[t],a)
        if r is None or r["c"]>cap or r["p_inc"]>GUARD or r["p_ac"]>GUARD: continue
        s=float(a.split("_")[1])
        if best is None or r["Q"]<best[0]-0.005 or (abs(r["Q"]-best[0])<=0.005 and s<best[2]): best=(r["Q"],a,s)
    return None if best is None else best[1]
FAMS=("BLEND8","XW","XPSD","XMARG","XRAW")
print("\n=== selection on stop (guards on), test on eval ===")
T={}
for t in types:
    for cap in CAPS[t]:
        for f in FAMS:
            a=choose(t,cap,f)
            if a is None: print(f"{t} cap {cap} {f}: no eligible arm"); continue
            rs,rt=rat(t,st[t],a),rat(t,ev[t],a); T[(t,cap,f)]=(a,rs,rt)
            print(f"{t} cap {cap} {f:7s} {a:11s} stop c {rs['c']:+.3f} Q {rs['Q']:.3f} | test c {rt['c']:+.3f} Q {rt['Q']:.3f} psd {rt['psd']:.2f} marg {rt['marg']:.2f} P-INC {rt['p_inc']:.2f} P-AC {rt['p_ac']:.2f}")
print("\n=== test frontier (c/Q vs BASE; guards NOT applied) ===")
for t in types:
    for f in FAMS: print(t,f," ".join(f"{a.split('_')[1]}:c{rat(t,ev[t],a)['c']:+.3f}/Q{rat(t,ev[t],a)['Q']:.2f}/ac{rat(t,ev[t],a)['p_ac']:.2f}" for a in fam(f)))
def frontier(t,f): return [(rat(t,ev[t],a)["c"],rat(t,ev[t],a)["Q"]) for a in fam(f)]
print("\n=== pre-registered readings (valid types only) ===")
vt=[t for t in types if valid[t]]
F1={};F2={}
for t in vt:
    k=(t,MAIN[t],"XW")
    if k not in T: continue
    rx=T[k][2]; bl=frontier(t,"BLEND8"); F1[t]=all(q>=rx["Q"]+0.03 for c,q in bl if c<=rx["c"]) if any(c<=rx["c"] for c,q in bl) else None
    raw=[q for c,q in frontier(t,"XRAW") if c<=rx["c"]]; F2[t]=round(rx["Q"]-min(raw),3) if raw else None
print("F1 XW below blend frontier >=0.03 Q (test):",F1,"->",sum(1 for v in F1.values() if v)>=2)
print("F2 Q_XW - Q_XRAW at matched c (>=0.03 => alignment matters):",F2)
print("F3 decomposition at c<=c_XW (best test Q ratio among arms with c<=c_XW; psd and marg ratios vs BASE):")
for t in vt:
    k=(t,MAIN[t],"XW")
    if k not in T: continue
    rx=T[k][2]; out={}
    for f in("XPSD","XMARG"):
        el=[rat(t,ev[t],a) for a in fam(f) if rat(t,ev[t],a)["c"]<=rx["c"]]
        out[f]=(min(e["psd"] for e in el),min(e["marg"] for e in el)) if el else None
    sp=(1-out["XPSD"][0])/(1-rx["psd"]) if out["XPSD"] and rx["psd"]<1 else None; sm=(1-out["XMARG"][1])/(1-rx["marg"]) if out["XMARG"] and rx["marg"]<1 else None
    print(f"  {t}: XW psd {rx['psd']:.2f} marg {rx['marg']:.2f} c {rx['c']:+.3f} | XPSD best psd {out['XPSD'][0] if out['XPSD'] else None} share {sp if sp is None else round(sp,2)} | XMARG best marg {out['XMARG'][1] if out['XMARG'] else None} share {sm if sm is None else round(sm,2)}")
print("F4 temporal guards (XW selected / BLEND8 selected, test, <=1.10 ok):")
for t in vt:
    a,b=T.get((t,MAIN[t],"XW")),T.get((t,MAIN[t],"BLEND8"))
    if a and b: print(f"  {t}: P-AC {a[2]['p_ac']/b[2]['p_ac']:.2f} P-INC {a[2]['p_inc']/b[2]['p_inc']:.2f}  (XW abs P-AC {a[2]['p_ac']:.2f} P-INC {a[2]['p_inc']:.2f}; blend {b[2]['p_ac']:.2f}, {b[2]['p_inc']:.2f})")
print("\n=== bootstrap: log-Q difference XW - BLEND8 at selected points (eval, main cap) ===")
rng=np.random.default_rng(0)
for t in vt:
    a,b=T.get((t,MAIN[t],"XW")),T.get((t,MAIN[t],"BLEND8"))
    if not(a and b): continue
    ga=pd.concat([IDX[(t,d,a[0])] for d in ev[t]]); gb=pd.concat([IDX[(t,d,b[0])] for d in ev[t]]); u=ga.index.intersection(gb.index)
    d=np.log((ga.loc[u,"marg"]+1e-9)/(gb.loc[u,"marg"]+1e-9)).values/2+np.log((ga.loc[u,"psd"]+1e-9)/(gb.loc[u,"psd"]+1e-9)).values/2
    bs=[d[rng.integers(0,len(d),len(d))].mean() for _ in range(2000)]
    print(f"{t}: mean {d.mean():+.3f} CI [{np.percentile(bs,2.5):+.3f},{np.percentile(bs,97.5):+.3f}] frac XW better {np.mean(d<0):.2f} n={len(d)}")
