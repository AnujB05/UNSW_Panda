# CELL 2 -- Panda predictor (frozen), as in confirm9
device = "cuda" if torch.cuda.is_available() else "cpu"
torch.set_num_threads(max(1, os.cpu_count() or 1))
predictors = {}
if USE_STUB:
    predictors["panda"] = lambda ctx: (0.6 * (ctx[:, -dg.L:, :] - ctx.mean(1, keepdims=True)) + ctx.mean(1, keepdims=True)).astype(np.float32)
else:
    import corrpanda as cp
    sys.path.insert(0, "./panda")
    from panda.patchtst.pipeline import PatchTSTPipeline
    pl = PatchTSTPipeline.from_pretrained(mode="predict", pretrain_path="GilpinLab/panda", device_map=device)
    conv, ok, det, sec = cp.probe_panda(pl, dg.L, 512)
    assert ok, "Panda probe failed: do not trust downstream numbers"
    predictors["panda"] = cp.PandaPredictor(pl, dg.L, 512, convention=conv).predict_batch
print("device:", device, "| predictors:", list(predictors), "| USE_STUB:", USE_STUB)
