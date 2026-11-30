import os, numpy as np, pandas as pd, time
import ls23_run as Q3
from ls23_run import *
B15="/home/claude/ls15/out/ck/"; DS=("ETTh1","ETTh2","weather","electricity","traffic","solar"); K=names
def load(dn):
    g,mk,x,y,grp,Pc,ch=Q3.prep(dn,1); z=np.load(B15+f"bt_{g}.npz"); bt={k:(z[k][mk] if mk is not None else z[k]) for k in z.files}
    me={"panda":Pc,"ridge":ch["B3_ridge"],"net":ch["B4_s0"],"seas":ch["B2_seasonal"]}; return x,y,grp,me,bt
def dis(x,F):
    Fa=np.stack([F[k][:,384:768] for k in K]); med=np.median(Fa,0); return np.abs(Fa-med[None]).mean((0,2))/np.maximum(x.std(1),1e-3)
if __name__=="__main__":
    cache={dn:load(dn) for dn in DS}
    tau=float(np.median(np.concatenate([dis(cache[d][0].astype(np.float64),cache[d][3]) for d in ("ETTh1","ETTh2","weather")]))); log(f"tau {tau:.4f}")
    for dn in DS:
        f=CK+f"r24_{dn}.csv"
        if os.path.exists(f): continue
        x,y,grp,me,bt=cache[dn]; x64=x.astype(np.float64); y64=y.astype(np.float64); Cc=L.comps_from_ctx(x64); steps=U.make_steps(dn)
        xt,yt=windows(dn,1,"fit"); xv,yv=windows(dn,1,"sel"); mt=members(dn,1,"fit",xt,steps); mv=members(dn,1,"sel",xv,steps)
        maes={k:float(np.abs(mv[k][:,:768]-yv).mean()) for k in K}; kb=min(maes,key=maes.get); w4=l1fit(mt,yt,K)
        F={k:me[k][:,384:768].astype(np.float64) for k in K}; truth=x64[:,384:512]; eps=1e-6*np.maximum(x64.std(1),1e-3)+1e-12
        m=np.nan_to_num(np.stack([np.abs(bt[k]-truth).mean(1) for k in K]),nan=1e6); w=(1/(m+eps))**2; w=w/w.sum(0); BT=sum(w[i][:,None]*F[k] for i,k in enumerate(K))
        d=dis(x64,me); fb=(d>tau)[:,None]; FBt=np.where(fb,F["seas"],BT)
        Fa=np.stack([F[k] for k in K]); EQ=Fa.mean(0); MED=np.median(Fa,0)
        L1=np.stack([np.abs(F[k]-y64[:,384:]).mean(1) for k in K]); OR=np.take_along_axis(Fa,L1.argmin(0)[None,:,None],0)[0]
        Tc=Q3.comb(me,w4,K,x64)[:,384:]; tails={"EQ":EQ,"MED":MED,"BT":BT,"FB":FBt,"BEST1":F[kb],"COMB":Tc,"ORACLE":OR}
        r=[]; log(f"[{dn}] best1={kb} fb_rate {fb.mean():.2f} oracle share {np.round([np.mean(L1.argmin(0)==i) for i in range(4)],2)}")
        for b,key in BASES:
            Pb=me[key].astype(np.float64); head=Pb[:,:384]; R.add(r,dn,b,"BASE",0,Pb,y64,x64,grp)
            for op,T in tails.items():
                P=L.arm_projection(T,Cc,Cc,"000a").astype(np.float64); R.add(r,dn,b,op,0.4,np.concatenate([head,0.6*T+0.4*P],1),y64,x64,grp)
        pd.DataFrame(r).to_csv(f,index=False)
    log("DONE24")
