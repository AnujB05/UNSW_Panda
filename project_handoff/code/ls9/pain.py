import os, numpy as np, pandas as pd
import ls8b_lib as L
D="/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"; C9="/home/claude/ls9c/out/ck/"; B9="/home/claude/ls9b/out/ck/"
GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
def seas(x):
    import lane_ew as LE
    P=LE.pick_period(x); out=np.zeros((len(x),768),np.float32)
    for p in set(P.tolist()):
        m=P==p; K=max(1,min(3,512//p)); tile=np.mean([x[m][:,512-(j+1)*p:512-j*p] for j in range(K)],0); out[m]=np.stack([tile[:,i%p] for i in range(768)],1)
    return out
sets={}
z=np.load("/home/claude/ls9/out/ls9a_windows.npz",allow_pickle=True); sets["chaotic(test)"]=(z["x"],z["y"],z["grp"],np.load("/home/claude/ls9/out/ls9a_panda_chain.npy"),None)
for dn,k in (("ETTh1","ETT"),("ETTh2","ETT"),("ETTm1","ETT"),("ETTm2","ETT"),("weather","weather")):
    e=np.load(D+f"l1/eval_{dn}.npz",allow_pickle=True); sets[dn]=(e["x"],e["y"],e["grp"],np.load(D+f"lane/panda_chain_{dn}.npy"),np.load(B9+f"ro_chain_{dn}.npy"))
for dn in ("electricity","traffic","solar","exchange"):
    w=np.load(C9+f"win_{dn}.npz",allow_pickle=True); sets[dn]=(w["x"],w["y"],w["grp"],np.load(C9+f"panda_{dn}.npy"),None)
rows=[]
for dn,(x,y,g,P,RO) in sets.items():
    x=x.astype(np.float64); y=y.astype(np.float64); rep=np.concatenate([P[:,:336],x[:,80:]],1)
    for arm,A in (("Panda",P),("Seasonal mean",seas(x)),("Context replay (yardstick)",rep))+((("Rollout net",RO),) if RO is not None else ()):
        M=L.metrics(A,y); rows.append(dict(dataset=dn,arm=arm,spread=GM(np.clip(M["spread"],1e-3,10)),psd=M["psd"].mean(),marg=M["marg"].mean(),mae=M["mae720"].mean()))
R=pd.DataFrame(rows); pd.set_option("display.width",200); print(R.round(3).to_string(index=False)); R.to_csv("/home/claude/ls9c/out/pain_rows.csv",index=False)
