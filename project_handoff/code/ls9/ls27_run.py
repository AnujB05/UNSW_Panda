import os, numpy as np, pandas as pd
import ls26_run as Q6
from ls26_run import *
def variants(F,x64):
    Cc=L.comps_from_ctx(x64); P=L.arm_projection(F,Cc,Cc,"000a").astype(np.float64)
    P1=P-P.mean(1,keepdims=True)+F.mean(1,keepdims=True)
    Pf=np.fft.rfft(P,axis=1); Ff=np.fft.rfft(F,axis=1); G=Pf.copy(); G[:,:4]=Ff[:,:4]; P2=np.fft.irfft(G,n=F.shape[1],axis=1)
    return {"V0":0.6*F+0.4*P,"V1":0.6*F+0.4*P1,"V2":0.6*F+0.4*P2}
if __name__=="__main__":
    qr=[];dr=[];sr=[];dg=[]
    for dn in DS:
        x,y,grp,me,bt=load(dn); x64=x.astype(np.float64); y64=y.astype(np.float64); yt=y64[:,384:]; F=fbtail(x64,me,bt); head=me["seas"][:,:384].astype(np.float64)
        Fa=arms(F,x64); Va=variants(F,x64); Fa.update({k:v for k,v in Va.items() if k!="V0"}); Fa["V0"]=Va["V0"]; Fa["O"]=yt
        r=[]
        for a in ("A","D","V0","V1","V2"): R.add(r,dn,"FB",a,0,np.concatenate([head,Fa[a]],1),y64,x64,grp)
        qr+=r
        for (task,a,c,rr),v in costs(Fa,yt,5).items():
            d=pd.DataFrame(dict(grp=grp,v=v)).groupby("grp").v.mean()
            for s,val in d.items(): dr.append(dict(ds=dn,task=task,arm=a,r=rr,series=s,cost=val))
        for a in ("A","D","V0","V1","V2"):
            Z=Fa[a]; S=Sstat(Z); St=Sstat(yt)
            for i in range(len(S)): sr.append(dict(ds=dn,arm=a,series=grp[i],S=S[i],St=St[i]))
        # Part A diagnostics
        m=lambda Z: Z.mean(1); mt=np.abs(m(yt)); Sf=Sstat(F); Sc=Sstat(Va["V0"]); St=Sstat(yt)
        from scipy.stats import spearmanr
        dg.append(dict(ds=dn,abs_m_truth=mt.mean(),abs_m_F=np.abs(m(F)).mean(),abs_m_C=np.abs(m(Va["V0"])).mean(),rho_F=spearmanr(mt,np.abs(Sf-St))[0],rho_C=spearmanr(mt,np.abs(Sc-St))[0],R2_S_on_m=np.corrcoef(mt,St)[0,1]**2))
    pd.DataFrame(qr).to_csv("/home/claude/ls22/out/ls27_q.csv",index=False); pd.DataFrame(dr).to_csv("/home/claude/ls22/out/ls27_dec.csv",index=False); pd.DataFrame(sr).to_csv("/home/claude/ls22/out/ls27_scen.csv",index=False); pd.DataFrame(dg).to_csv("/home/claude/ls22/out/ls27_diag.csv",index=False); print("ok")
