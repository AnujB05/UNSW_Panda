
# ============================ STAGE 2 -- long-horizon rollouts of the Stage-1 checkpoints (inference only) ============================
# Question: does a trained net add anything to long rollouts beyond the cheap spectral wrapper?  Dev (pretraining) systems A1-A3, HELD-OUT series only; test split untouched.
# Pre-stated readings (written before any number): L1 some non-bar arm beats iaaft_ctx on D_stsp AND D_H AND kl_rg (system medians) on >=2 of 3 systems; L2 R's MAE at h128 (EV windows) <= raw Panda on >=2 of 3;
# L3 denoiser arms (W2, W2s, RC) not lower than R_proj by >=0.5 nat D_stsp on >=2 of 3 -> the learned denoiser is not the source of distribution quality.
import pickle, pandas as pd
from scipy.signal import welch
MODE = "PFRES"; ZP = dict(none=0.2, hold=0.1, ar=0.3, corrupt=0.2, shifted=0.2)
