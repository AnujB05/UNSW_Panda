# CELL 3 -- dev registry (never the test split) and the kNN analog baseline
reg = c9.build_registry(ROOT)
dev = sorted(c9.build_dev_registry(ROOT), key=lambda r: r["name"])
if DEV_SUBSET:
    _has_ref = [r for r in dev if any(os.path.exists(os.path.join(d, f"roll_acal_{r['name']}.npy")) for d in REF_DIRS)]       # systems with stored corrector rollouts (our own arms)
    _rest = [r for r in dev if r not in _has_ref]; dev = _has_ref + _rest[::max(1, len(_rest) // max(1, DEV_SUBSET - len(_has_ref)))][:max(0, DEV_SUBSET - len(_has_ref))]
    print("systems with stored v2/acal rollouts:", len(_has_ref))
print("dev systems used:", len(dev), "|", [r["name"] for r in dev])
print("dims:", dict(collections.Counter(r["D"] for r in dev)))
knn_cw = None
try:
    key = pickle.load(open(SEL_PKL, "rb"))["key"] if os.path.exists(SEL_PKL) else 24
    bank = c9.pretrain_bank(reg, ROOT, strata=("chaotic",)); knn_cw = c9.fit_knn_cw(bank, key)
    print("kNN analog fitted, key_len", key, "| bank", bank.shape, "| key from", "sel.pkl" if os.path.exists(SEL_PKL) else "default 24 (sel.pkl not found)")
except Exception as e: print("kNN analog SKIPPED:", repr(e)[:200])
