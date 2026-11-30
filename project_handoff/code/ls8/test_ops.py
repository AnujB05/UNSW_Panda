import numpy as np, ls8_ops as O, dn_l1_common as KK
rng = np.random.default_rng(0); N = 6
t = np.arange(512 + 384); Xf = np.stack([np.sin(2 * np.pi * t / p) + 0.5 * rng.normal(size=len(t)) for p in (24, 40, 64, 96, 128, 200)])
X, Y = Xf[:, :512], Xf[:, 512:]
R = np.stack([np.convolve(y, np.ones(24) / 24, mode="same") * 0.8 for y in Y])  # smooth, under-dispersed "regression" tail
tq, ls = O.targets_ctx(X)
Z0 = O.dpopt(R, X, tq, ls, 0.0); print("l=0 identity:", np.abs(Z0 - R).max())
for l in (0.3, 1, 3):
    Z, d = O.dpopt(R, X, tq, ls, l, return_diag=True); print(l, {k: round(v, 3) for k, v in d.items()}, "mae to R", np.abs(Z - R).mean().round(3), "std ratio Z/Y", (Z.std(1) / Y.std(1)).mean().round(2))
P = np.stack([KK.project2(R[i], X[i], None, 40) for i in range(N)]); print("PROJ std ratio", (P.std(1) / Y.std(1)).mean().round(2))
Zs = O.dpopt(R, X, tq, ls, 1, steps=1000); Z3 = O.dpopt(R, X, tq, ls, 1, steps=300); print("300 vs 1000 diff", np.abs(Zs - Z3).mean().round(4))
to, lo = O.targets_oracle(Y); print("oracle ok", O.dpopt(R, X, to, lo, 1).shape)
