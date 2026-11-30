import numpy as np, sys; sys.path.insert(0, "/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap")
import ls6_ops as O, dn_l1_common as KK
rng = np.random.default_rng(0); n = 6; X = np.cumsum(rng.normal(size=(n, 512)), 1) * .1 + rng.normal(size=(n, 512)); B = rng.normal(size=(n, 384)) * .5 + 0.2
PR = np.stack([KK.project2(B[i], X[i], None, 40) for i in range(n)])
assert np.allclose(O.band_op(B, PR, (1, 1, 1)), PR, atol=1e-4); assert np.allclose(O.band_op(B, PR, (0, 0, 0)), B, atol=1e-5)
# bands partition: sum of single-band additions equals full
s = O.band_op(B, PR, (1, 0, 0)) + O.band_op(B, PR, (0, 1, 0)) + O.band_op(B, PR, (0, 0, 1)) - 2 * B; assert np.allclose(s, PR, atol=1e-4)
assert np.allclose(O.hramp_op(B, PR, 1.0)[:, 0], B[:, 0]) and np.allclose(O.hramp_op(B, PR, 1.0)[:, -1], PR[:, -1]) and np.allclose(O.hramp_op(B, PR, 0), B)
assert np.allclose(O.qm_op(B, X, 0), B, atol=1e-5)
q1 = O.qm_op(B, X, 1.0); tq = np.stack([np.interp(np.linspace(0, 511, 384), np.arange(512), np.sort(X[i])) for i in range(n)])
assert np.allclose(np.sort(q1, 1), tq, atol=1e-4); assert all((np.argsort(q1[i]) == np.argsort(B[i])).all() for i in range(n))
assert np.allclose(O.ma_trend(np.ones(384) * 3), 3)
R = O.resid_proj(B, X, KK.project2); assert R.shape == B.shape and np.isfinite(R).all()
print("ls6_ops tests ok")
