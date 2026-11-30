# CELL 10 -- consolidated read-out: every arm of this notebook against the pre-stated bar.  Prints a summary that is also saved to results_confirm11/c11_summary.txt (paste it back).
new_load()
BAR = "h4_iaaft"; DM4 = ["D_stsp", "D_H", "kl_rg", "cd_err"]
arms_new = sorted({a for (a, n) in NEW if n in names and not a.startswith("nvardiag")})
rows = []
for a in arms_new:
    nn_ = [n for n in names if np.isfinite(val(n, a, "D_stsp"))]
    if len(nn_) < min(3, len(names)): continue
    row = dict(arm=a, n=len(nn_)); row.update({k: float(np.nanmedian([val(n, a, k) for n in nn_])) for k in DM4 + ["MASE10", "nrmse128", "nrmse512", "vpt", "stdr", "copy"]})
    wins = {k: sum(val(n, a, k) < val(n, BAR, k) for n in nn_ if np.isfinite(val(n, BAR, k))) for k in DM4}; nb = sum(np.isfinite(val(n, BAR, "D_stsp")) for n in nn_)
    row.update({f"wins_{k}": f"{wins[k]}/{nb}" for k in DM4}); row["clears_bar"] = bool(nb >= min(3, len(names)) and all(wins[k] >= 0.7 * nb for k in DM4) and row["copy"] >= 0.5)
    rows.append(row)
SUMM = pd.DataFrame(rows).set_index("arm") if rows else pd.DataFrame(columns=["n"] + DM4 + ["copy", "clears_bar"])
ref_rows = []
for a in ("panda", "iaaft", "h4_iaaft", "acal_ref", "v2_ref", "parrot", "dynamix"):
    nn_ = [n for n in names if np.isfinite(val(n, a, "D_stsp"))]
    if nn_: ref_rows.append(dict(arm=a + " (ref)", n=len(nn_), **{k: float(np.nanmedian([val(n, a, k) for n in nn_])) for k in DM4 + ["MASE10", "nrmse128", "nrmse512", "vpt", "stdr", "copy"]}))
REF = pd.DataFrame(ref_rows).set_index("arm") if ref_rows else pd.DataFrame()
txt = []
txt.append("===== c11 SUMMARY: medians over the dev systems where the arm exists (lower is better except vpt, copy; stdr ~ 1) =====")
txt.append(pd.concat([REF, SUMM.drop(columns=[c for c in SUMM.columns if c.startswith("wins_") or c == "clears_bar"])]).round(3).to_string())
txt.append(f"\nBAR (pre-stated): an arm clears the bar if it is lower than {BAR} on D_stsp, D_H, kl_rg AND cd_err on >= 70% of the systems and copy >= 0.5.")
txt.append(SUMM[[c for c in SUMM.columns if c.startswith("wins_")] + ["clears_bar"]].to_string())
clr = list(SUMM.index[SUMM["clears_bar"]]) if len(SUMM) else []
txt.append(f"\nARMS THAT CLEAR THE BAR: {clr if clr else 'none'}")
txt.append("Reminder: n = 12 dev systems, one run per deterministic arm, test split untouched; the bar is a free hybrid (Panda prefix + IAAFT tail), so clearing it is the minimum for a method claim, not a result.  Any positive arm must still be repeated with a second training seed and then run once on the test split.")
out = "\n".join(txt); print(out); open(os.path.join(OUT, "c11_summary.txt"), "w").write(out)
