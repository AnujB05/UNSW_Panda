import numpy as np, pandas as pd, glob, os, json
UP="/mnt/user-data/uploads/ts_data/"; OUT="/home/claude/ls29/"
VARS=["PM2.5","PM10","SO2","NO2","CO","O3","TEMP","PRES","DEWP","RAIN","WSPM"]
def fill(v):   # linear interp across gaps<=3, longer gaps stay NaN
    s=pd.Series(v); isn=s.isna().values; out=s.interpolate(limit_area="inside",limit=3).values.copy()
    # pandas limit fills first 3 of longer gaps; undo: restore NaN for any gap >3
    i=0; n=len(isn)
    while i<n:
        if isn[i]:
            j=i
            while j<n and isn[j]: j+=1
            if j-i>3: out[i:j]=np.nan
            i=j
        else: i+=1
    return out,int(isn.sum()-np.isnan(out).sum())
def beijing():
    S=[]
    for f in sorted(glob.glob(UP+"beijing_raw/stations/*/PRSA_Data_*.csv")):
        d=pd.read_csv(f); st=d.station.iloc[0]
        for c in VARS: S.append((f"bj:{st}:{c}",d[c].astype(float).values,st))
    return S
def melbourne():
    d=pd.read_csv(UP+"melbourne_raw/ped.csv",usecols=["location_id","sensing_date","hourday","pedestriancount"])
    d["t"]=pd.to_datetime(d.sensing_date)+pd.to_timedelta(d.hourday,unit="h"); grid=pd.date_range(d.t.min(),d.t.max(),freq="h"); S=[]
    for lid,g in d.groupby("location_id"): S.append((f"mel:{lid}",g.set_index("t").pedestriancount.reindex(grid).astype(float).values,str(lid)))
    return S
def build(name,S):
    elig=[]; man=[]
    for nm,v,cl in S:
        n=len(v); a=int(np.floor(.8*n)); seg0=v[a:]; seg,ni=fill(seg0)   # interpolation applied only inside the evaluation region
        ok=~np.isnan(seg); cs=np.concatenate([[0],np.cumsum(~ok)]); starts=np.where((cs[1280:]-cs[:-1280][:len(cs)-1280])==0)[0]
        z0=float(np.mean(seg[ok]==0)) if ok.any() else 1.0; sd=float(np.nanstd(seg)) if ok.any() else 0.0; fi=ni/max(len(seg),1)
        why=[]
        if len(starts)<8: why.append("<8 valid starts")
        if not sd>1e-6: why.append("constant")
        if z0>0.5: why.append("zero-fraction>0.5")
        if fi>0.05: why.append("interp>5%")
        man.append(dict(ds=name,series=nm,cluster=cl,n=n,seg_len=len(seg),valid_starts=len(starts),std=sd,zero_frac=z0,interp_frac=fi,eligible=not why,why=";".join(why)))
        if not why: elig.append((nm,cl,seg,starts))
    k=len(elig); idx=np.unique(np.linspace(0,k-1,20).astype(int)) if k>20 else np.arange(k); sel=[elig[i] for i in idx]; chosen={e[0] for e in sel}
    for m in man: m["selected"]=m["series"] in chosen
    X=[];grp=[];clu=[]
    for nm,cl,seg,starts in sel:
        for s in starts[np.round(np.linspace(0,len(starts)-1,8)).astype(int)]: X.append(seg[s:s+1280]); grp.append(nm); clu.append(cl)
    return np.stack(X).astype(np.float32),np.array(grp),np.array(clu),pd.DataFrame(man)
if __name__=="__main__":
    for name,fn in (("beijing",beijing),("melbourne",melbourne)):
        W,grp,clu,man=build(name,fn()); np.savez(OUT+f"raw_{name}.npz",W=W,grp=grp,clu=clu); man.to_csv(OUT+f"manifest_{name}.csv",index=False)
        print(name,"series",len(man),"eligible",int(man.eligible.sum()),"selected",int(man.selected.sum()),"windows",len(W)); print(man[~man.eligible].why.value_counts().to_string()); print("clusters selected:",pd.Series(clu).nunique(),"| interp frac selected mean",round(man[man.selected].interp_frac.mean(),4))
