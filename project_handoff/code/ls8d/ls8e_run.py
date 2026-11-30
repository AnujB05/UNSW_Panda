import os, time, json, numpy as np, pandas as pd
import ls8b_lib as L, ls8d_ops as O2, ls8c_run as C8
OUT="/home/claude/ls8e/out/"; CK=OUT+"ck/"; full=C8.full
S=C8.sets_for("C"); k=200; Xk,Pk,Yk=S[0]["x"][:k],S[0]["Pb"][:k],S[0]["y"][:k]
Rk=Pk[:,384:]
def base_rows():
    r=[]; L.add_rows(r,"conv","C","BASE",full(Pk,Rk),Yk,np.arange(k)); return pd.DataFrame(r).set_index("series")
BASE=base_rows(); GM=lambda v: float(np.exp(np.log(np.clip(np.asarray(v,float),1e-6,1e6)).mean()))
res=[]; t0=time.time()
for l in (1.0,10.0):
    for B in (2000,6000,12000,24000):
        for lr in (0.02,0.05):
            f=CK+f"l{l}_B{B}_lr{lr}.json"
            if os.path.exists(f): d=json.load(open(f))
            else:
                o,dg=O2.prox(Pk,Xk,l,steps=B,lr=lr,diag=True); r=[]; L.add_rows(r,"conv","C","x",full(Pk,o),Yk,np.arange(k)); g=pd.DataFrame(r).set_index("series")
                psd=GM(g.psd.values/(BASE.psd.values+1e-9)); mg=GM(g.marg.values/(BASE.marg.values+1e-9)); c=GM(g.mae720.values/(BASE.mae720.values+1e-9))-1
                d=dict(l=l,B=B,lr=lr,loss=dg["loss"],Q=float(np.sqrt(psd*mg)),psd=psd,marg=mg,c=c); json.dump(d,open(f,"w"),default=float)
            res.append(d); print(d,f"{time.time()-t0:.0f}s",flush=True)
pd.DataFrame(res).to_csv(OUT+"ls8e_runs.csv",index=False); print("DONE",flush=True)
