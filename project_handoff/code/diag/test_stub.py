import sys; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, diag_nonchaos as d
suite=d.make_suite(n_series=4,seed=1)
print({k:v.shape for k,v in suite.items()})
# stub 1: shrinks toward the mean (should flag a collapse); stub 2: repeats last chunk (periodic-copy)
def shrink(ctx): 
    last=ctx[:,-d.L:,:]; m=ctx.mean(1,keepdims=True); return (0.6*(last-m)+m).astype(np.float32)
def copy(ctx): return ctx[:,-d.L:,:].copy()
rows,ex=d.run_suite({k:suite[k] for k in ['sine_noisy','ar2_stochastic_cycle','lorenz_obs_noise']},{'shrink':shrink,'copy':copy},log=lambda *a:None)
for r in rows: print(r['system'],r['arm'],{k:round(v,3) for k,v in r.items() if k not in('system','arm')})
print([v for v in d.verdict(rows) if v[1]=='shrink'])
print(ex['sine_noisy']['shrink']['band_ratio'].round(2), ex['sine_noisy']['shrink']['chunk_std_ratio'][[0,4,27]].round(2))
