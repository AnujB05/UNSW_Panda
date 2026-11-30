import numpy as np, pandas as pd
rng=np.random.default_rng(0); DSP=["electricity","traffic","solar"]; DSD=["ETTh1","ETTh2","weather"]; TASKS=["T1","T2","T3","T4","T5","T6"]
D=pd.read_csv("/home/claude/ls22/out/ls28_rows.csv"); P=D[(D.cu==5)&(((D.task=="T2")&(D.r==0.5))|(D.task!="T2"))].pivot_table(index=["ds","task","series"],columns="arm",values="cost").reset_index()
def red(sub,a,b,dss,ix=None):
    v=[]
    for d in dss:
        s=sub[sub.ds==d]; s=s if ix is None else s.iloc[ix[d]]; v.append(1-s[a].mean()/max(s[b].mean(),1e-9))
    return np.mean(v)
def ci(sub,a,b,dss,B=2000):
    pt=red(sub,a,b,dss); bs=[red(sub,a,b,dss,{d:rng.integers(0,(sub.ds==d).sum(),(sub.ds==d).sum()) for d in dss}) for _ in range(B)]; return pt,np.percentile(bs,2.5),np.percentile(bs,97.5)
names={"T1":"peak capacity","T2":"reserve r=.5","T3":"storage range","T4":"overload duration","T5":"ramp reserve","T6":"level-free fluctuation"}
for dss,label in ((DSP,"PRIMARY"),(DSD,"DEV")):
    print(f"\n== {label}: relative cost reduction (positive = better); [95% CI] ; V1 vs A, D, M and V0 vs A")
    for tk in TASKS:
        s=P[P.task==tk]; r=[ci(s,"V1",c,dss) for c in ("A","D","M")]; r0=ci(s,"V0","A",dss)
        print(f"{tk} {names[tk]:22s} V1 vs A {r[0][0]:+.3f} [{r[0][1]:+.3f},{r[0][2]:+.3f}] | vs D {r[1][0]:+.3f} [{r[1][1]:+.3f},{r[1][2]:+.3f}] | vs M {r[2][0]:+.3f} [{r[2][1]:+.3f},{r[2][2]:+.3f}] || V0 vs A {r0[0]:+.3f} [{r0[1]:+.3f},{r0[2]:+.3f}]")
prim={tk:[ci(P[P.task==tk],"V1",c,DSP) for c in ("A","D","M")] for tk in TASKS}; dev={tk:red(P[P.task==tk],"V1","A",DSD) for tk in TASKS}
B1=all(prim[t][0][0]>=-.02 for t in TASKS) and all(dev[t]>=-.05 for t in TASKS)
cnt=[t for t in TASKS if prim[t][1][0]>=.05 and prim[t][1][1]>0 and prim[t][2][0]>=.05 and prim[t][2][1]>0]
shape=[t for t in cnt if t in ("T4","T5","T6")]; devsign=lambda t: np.mean([red(P[(P.task==t)],"V1","D",[d])>0 and red(P[(P.task==t)],"V1","M",[d])>0 for d in DSD])
B3=len(cnt)>=2 and len(shape)>=1 and all(np.sum([red(P[P.task==t],"V1","D",[d])>0 and red(P[P.task==t],"V1","M",[d])>0 for d in DSD])>=2 for t in cnt)
print("\nB1 NO-HARM (V1):",B1,"| primary V1 vs A:",{t:round(prim[t][0][0],3) for t in TASKS},"| dev V1 vs A:",{t:round(dev[t],3) for t in TASKS})
print("B3 tasks where V1 beats D and M by >=5% (CI>0):",cnt,"shape tasks among them:",shape,"=> VALUE BEYOND RESCALING:",B3)
print("\nsensitivity T2 (primary), V1 vs A and vs D"); 
for cu in (2,5,10):
    for r in (0.0,0.5,1.0):
        s=D[(D.task=="T2")&(D.cu==cu)&(D.r==r)].pivot_table(index=["ds","series"],columns="arm",values="cost").reset_index(); print(f"cu {cu:2d} r {r}: V1 vs A {red(s,'V1','A',DSP):+.3f}  vs D {red(s,'V1','D',DSP):+.3f}  V0 vs A {red(s,'V0','A',DSP):+.3f}")
print("\nper-dataset mean cost (primary), tasks T4-T6"); 
for tk in ("T4","T5","T6"): print(tk); print(P[(P.task==tk)&P.ds.isin(DSP)].groupby("ds")[["A","D","M","V0","V1"]].mean().round(3).to_string())
