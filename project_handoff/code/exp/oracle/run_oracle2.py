import sys, json, numpy as np
sys.path.insert(0, '/home/claude/exp')
import corrlib as cl, lhlib as lh
name = sys.argv[1]
lam = {"lorenz63": 0.9052572350002916, "halvorsen14": 0.6778502449636408, "chen": 2.0146850984724107,
       "rossler": 0.0705, "lorenz_r40": 1.1312, "sprott_b": 0.2028}[name]
lh.register_extra_systems(); sys.path.insert(0,"/home/claude/exp/oracle"); import reg_extra; reg_extra.register()
base, dt = cl.parse_system(name); cl.SYSTEMS[base]["lam"] = lam
L, K, H = 128, 28, 32
cfg = dict(L=L, H=H, K_LONG=K, N_TRAIN=150, N_VAL=8, N_TEST=32, N_REF=12, N_CAL=8)
d = lh.build_data(name, cfg)
D = cl.SYSTEMS[base]["D"]
ref = lh.LongRef(d["rt"], d["rc"], D, L, K, 2048, 0.3, dt, lam)
ctx, fut = cl.make_test_set(d["te"], K, L)
out = {"dynabase": {}, "parrot": {}}
def rec(m): return dict(kl_mean=float(m["kl_tail"].mean()), kl_median=float(np.median(m["kl_tail"])), hel=float(m["hel_tail"].mean()), nnd=float(m["nnd_tail"].mean()), copy=float(m["copy"].mean()))
for a in (0.98, 0.99, 0.995, 1.0, 1.003, 1.006, 1.012, 1.02):
    out["dynabase"][a] = rec(ref.metrics(lh.dynabase_batch(ctx, K * L, a), fut, ctx)); print(name, "dynabase", a, out["dynabase"][a], flush=True)
for E in (3, 5, 8, 12, 16, 24, 32, 48):
    out["parrot"][E] = rec(ref.metrics(lh.parrot_batch(ctx, K * L, E), fut, ctx)); print(name, "parrot", E, out["parrot"][E], flush=True)
json.dump(out, open(f"/home/claude/exp/oracle/{name}.json", "w"), indent=1)
print("DONE", name, flush=True)
