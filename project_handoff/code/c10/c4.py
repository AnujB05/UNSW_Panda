# CELL 4 -- DynaMix: authors' code and metrics, pretrained weights from Hugging Face (needs internet to github.com and huggingface.co)
import importlib.util
DM_DIR = "DynaMix-python"
if not os.path.exists(DM_DIR):
    subprocess.run(["git", "clone", "--depth", "1", "https://github.com/DurstewitzLab/DynaMix-python", DM_DIR], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "safetensors", "huggingface_hub"], check=False)   # --no-deps: do not disturb the Panda environment
sys.path.insert(0, f"{DM_DIR}/src")
# metrics: loaded by file path (needs only torch/numpy/scipy), so they work even if the weights below fail to load
_sp = importlib.util.spec_from_file_location("dm_metrics", f"{DM_DIR}/src/dynamix/metrics/metrics.py"); dmm = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(dmm)
DM = None
try:
    from dynamix.utilities.utilities import load_hf_model
    from dynamix.model.forecaster import DynaMixForecaster
    dm_model = load_hf_model("dynamix-3d-alrnn-v1.0"); dm_model.eval(); DM = DynaMixForecaster(dm_model)
    print("DynaMix weights loaded: N =", dm_model.N, "M =", dm_model.M, "| params", sum(p.numel() for p in dm_model.parameters()))
except Exception as e:
    print("DynaMix weights NOT loaded -> the dynamix arm is skipped, metrics still work. Error:", repr(e)[:300])
def dynamix_forecast(ctx, horizon):
    """ctx [n,T,D] (context-normalised) -> [n,horizon,D].  Defaults of the authors' DSR example: standardize=True; pos_embedding for D=3 and for D=1 / D>3
    (D>3 is split into separate 1-D series by the forecaster itself); zero_embedding for D=2 (their 2-D example).  Untuned: stated, not optimised."""
    n, T, D = ctx.shape; method = "zero_embedding" if D == 2 else "pos_embedding"
    x = torch.tensor(np.ascontiguousarray(ctx.transpose(1, 0, 2)), dtype=torch.float32)          # (T_C, S, N)
    with torch.no_grad(): y = DM.forecast(context=x, horizon=horizon, preprocessing_method=method, standardize=True)
    return y.cpu().numpy().transpose(1, 0, 2).astype(np.float32)
if DM is not None:                                    # smoke test on the first dev system
    r0 = dev[0]; te, _ = c9.load_arrays(r0); c0, f0 = cl.make_test_set(te, c9.K, c9.L); t0 = time.time(); y0 = dynamix_forecast(c0, c9.K * c9.L)
    print(f"smoke: {r0['name']} ctx {c0.shape} -> {y0.shape} in {time.time() - t0:.1f}s | finite {np.isfinite(y0).mean():.3f} | std ratio gen/real {np.nanmean(y0.std(1) / (f0.std(1) + 1e-9)):.2f}")
    print("D_stsp, D_H, MASE10 on series 0:", round(dmm.geometrical_misalignment(torch.tensor(np.nan_to_num(y0[0])), torch.tensor(f0[0]), n_bins=30 if f0.shape[-1] <= 3 else 12), 3),
          round(float(dmm.temporal_misalignment(np.nan_to_num(y0[0]), f0[0], smoothing=20)), 3), round(float(dmm.MASE(torch.tensor(np.nan_to_num(y0[0])), torch.tensor(f0[0]), steps=10)), 3))
