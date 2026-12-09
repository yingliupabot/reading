"""r124：GLD/IEF 12 个月动量同正时持 GLD，否则现金（月频）；r124b：1/3/6/12 月四回看平均版（救援）。
规则见 PRE_REGISTER_r124.md。用法：python3 backtest_r124.py [r124|r124b]"""
import sys
import numpy as np, pandas as pd
import lib

VAR = sys.argv[1] if len(sys.argv) > 1 else "r124"
NAME = {"r124": "r124-gld-ief-momentum-regime", "r124b": "r124b-gld-ief-regime-4-lookbacks"}[VAR]
START, END = "2006-01-01", "2026-11-30"
LB = [252] if VAR == "r124" else [21, 63, 126, 252]

c = lib.load_closes(["SPY", "GLD", "IEF"])
rf_d, _ = lib.rf_daily_series(c.index)
spy_d = c["SPY"].pct_change(fill_method=None).fillna(0.0)
me = lib.month_end_mask(c.index)
rows = {}
for d in c.loc[:END].index[me.loc[:END].values]:
    i = c.index.get_loc(d)
    if i - max(LB) < 0 or pd.isna(c["GLD"].iloc[i - max(LB)]):
        continue
    hits = [(c["GLD"].iloc[i] / c["GLD"].iloc[i - lb] - 1 > 0) and (c["IEF"].iloc[i] / c["IEF"].iloc[i - lb] - 1 > 0)
            for lb in LB]
    rows[d] = {"GLD": float(np.mean(hits))}
tgt = pd.DataFrame.from_dict(rows, orient="index")

def run(bps, cs=None):
    port, to, _ = lib.run_daily(tgt, c[["GLD"]], rf_d, cost=bps / 1e4)
    tr = int((to.loc[START:END] > 1e-9).sum())
    return lib.evaluate(port, spy_d, c, START, END, "M", NAME, turnover=to, n_trades=tr, n_eff=450,
                        cost_bps=bps, cost_sensitivity=cs)

cs = lib.run_cost_stress(lambda b: run(b))
out = run(5, cs)
held = tgt.loc[START:END, "GLD"]
gld_bh = lib.evaluate(c["GLD"].pct_change(fill_method=None).fillna(0.0), spy_d, c, START, END, "M", "gld_bh_ref", n_eff=450)
import os; os.remove(os.path.join(lib.HERE, "returns_gld_bh_ref.csv"))
out.update({"variant": VAR, "lookbacks_days": LB, "months_invested_frac": float((held > 0).mean()),
            "avg_gld_weight": float(held.mean()),
            "gld_buyhold_reference": {"t_gate": gld_bh["full"]["t_gate"], "alpha_annual": gld_bh["full"]["alpha_annual"],
                                      "sharpe": gld_bh["segments"]["full"]["sharpe"],
                                      "holdout_alpha_annual": gld_bh["holdout"]["alpha_annual"],
                                      "holdout_t": gld_bh["holdout"]["t_gate"]}})
n = out["trades"]["rebalances_with_change"]
if n < 100:
    out["tier_gate"] = out["tier"]
    out["tier"] = "blocked"
    out["reason"] = "交易数 %d < 100，按规则判 blocked（探索性数字照报；门本身给出 %s：%s）" % (n, out["tier_gate"], out["reason"])
lib.write(NAME, out)
print("GLD buy-hold ref:", out["gld_buyhold_reference"], "invested frac", out["months_invested_frac"])
