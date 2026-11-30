import os, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls10/out"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls10_run as R
CD="/home/claude/ls10/out/ck/chronos/"; rows=[]
for g in ("weather","electricity","traffic","solar","ETT"):
    f=CD+f"chronos_{g}.npy"
    if not os.path.exists(f): print("missing",g); continue
    x,y,grp,Pc,ex=R.load_group(g); sel=np.load(CD+f"sel_{g}.npy"); P=np.load(f)
    # also Panda on the same subset for context
    R.run_base(rows,g,"B5_chronos",P,x[sel],y[sel],grp[sel])
pd.DataFrame(rows).to_csv("/home/claude/ls10/out/ls10_rows_b5.csv",index=False); print("rows",len(rows))
