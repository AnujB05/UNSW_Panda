# CELL 4 [A] -- audit, no training.  (A1) overlap between the dev systems and the pretraining systems (names; optional listing of Panda's base-system dataset); (A2) the D_stsp sampling FLOOR on our own real tails (what a perfect generator scores).  ~5 min.  Rules in the first cell.
if RUN["A"]:
    def _norm(s): return "".join(ch for ch in s.lower() if ch.isalnum())
    pre_names = sorted(PSYS); dev_names = [r["name"] for r in dev if r["name"] in R1]
    print("===== A1: name overlap between the", len(dev_names), "dev systems and the", len(pre_names), "pretraining systems (a shared stem means a related equation, possibly a different parameter set; it is NOT proof of leakage, it is what to inspect) =====")
    rows = []
    for d_ in dev_names:
        hits = [p for p in pre_names if _norm(p) == _norm(d_) or _norm(p) in _norm(d_) or _norm(d_) in _norm(p)]
        rows.append(dict(dev=d_, D=R1[d_]["D"], exact=d_ in PSYS, related_pretrain_names=", ".join(hits) if hits else "-"))
    print(pd.DataFrame(rows).to_string(index=False))
    # optional: which base systems Panda itself was pretrained on (needs the internet once; skipped silently otherwise)
    PANDA_BASE = None
    try:
        from huggingface_hub import list_repo_files
        fs_ = list_repo_files("GilpinLab/base40", repo_type="dataset"); PANDA_BASE = sorted(set(os.path.basename(f).split(".")[0] for f in fs_))
        print(f"\nGilpinLab/base40 lists {len(fs_)} files; first 25 names: {PANDA_BASE[:25]}")
        hit = {d_: [b for b in PANDA_BASE if _norm(b) == _norm(d_)] for d_ in dev_names + pre_names}; hit = {k: v for k, v in hit.items() if v}
        print("systems whose name matches a file in Panda's base set:", sorted(hit))
    except Exception as e:
        print("\n(Panda base-set listing skipped:", repr(e)[:120], ") -> check Panda's training systems by hand: github.com/abao1999/panda and the GilpinLab/base40 dataset card")
    # ---------------------------------------------------------------- A2: the D_stsp floor on the real tails
    print("\n===== A2: sampling floor of the histogram D_stsp on THESE systems.  floorA/floorB = another REAL trajectory of the same system (a perfect generator); iaaft_real = IAAFT of the true tail (marginal + spectrum exact) =====")
    TEST = {}
    for r in dev:
        if r["name"] not in R1: continue
        S = R1[r["name"]]; test, judge = c9.load_arrays(r); TEST[r["name"]] = test
        ctl = make_controls(test, S["judge"], S["ctx"], S["fut"])
        for a in ("ctl_floorA", "ctl_floorB", "ctl_iaaft_real"): eval_new(r["name"], a, ctl[a])
    tab = tabof(["panda", "iaaft", "h4_iaaft", "ctl_floorA", "ctl_floorB", "ctl_iaaft_real"], "D_stsp"); tab["D"] = [R1[n]["D"] for n in tab.index]
    print(tab.round(2).to_string()); print("\nmedians:", tab.drop(columns="D").median().round(2).to_dict())
    fl = tab["ctl_floorA"]; h4 = tab["h4_iaaft"]
    print(f"\nA2 reading: a PERFECT generator scores a median D_stsp of {fl.median():.2f} nat here (h4_iaaft {h4.median():.2f}, panda {tab['panda'].median():.2f}).  "
          f"The part of h4_iaaft's score that lies above the floor is {np.nanmedian((h4 - fl)):.2f} nat (median over systems); differences between arms smaller than the floor spread ({np.nanstd(fl):.2f}) are not informative.")
    print("D_stsp ceiling check: share of series above 10.5 for panda / h4_iaaft:", {a: round(float(np.nanmean(np.concatenate([per_of(n, a)['D_stsp'] for n in names]) > 10.5)), 3) for a in ('panda', 'h4_iaaft')})
