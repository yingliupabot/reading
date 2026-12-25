"""r943 诊断，只报告，不影响档：成本敏感度、集中度、分段；同一规则放到美债期货上（1983 到 2005，ETF 之前；2006 到 2024-03）；和 r924 的相关。"""
import json, os
import numpy as np, pandas as pd
import lib, gate
from backtest_batch1 import month_end_weights
D = os.environ.get("PST", "_work/pysystemtrade") + "/data/futures"
c, o, raw = lib.etf(["IEF"]); idx = c.loc["2006":].index; f, _ = lib.rf(idx); q, s = lib.bench(idx); w, _ = month_end_weights("IEF"); w = w.reindex(idx).values
own = c["IEF"].pct_change(fill_method=None).reindex(idx).values
run = lambda b, op=True: gate.next_day_returns(c.loc[idx, ["IEF"]].values, w, f, o.loc[idx, ["IEF"]].values if op else None, b)
T = lambda x, m=slice(20, None), B=(q, s, own): round(min(gate.alpha_test(x[m], b[m], f[m], 252)["t_gate"] for b in B), 2)
out = {"cost_bps_t_full_openfill": {str(b): T(run(b)) for b in (0.5, 1.607, 2, 3, 4, 5)}, "cost_bps_t_full_closefill": {str(b): T(run(b, False)) for b in (0.5, 1.607, 2, 3, 4, 5)}}
x = run(1.607); xc = run(1.607, False); y = idx.year
out["seg_t_openfill_vs_QQQ_SPY"] = {k: T(x, np.asarray(m), (q, s)) for k, m in {"2006-2012": y <= 2012, "2013-2019": (y > 2012) & (y <= 2019), "2020-2026": y >= 2020, "2022-2026": y >= 2022}.items()}
out["seg_t_closefill_vs_QQQ_SPY"] = {k: T(xc, np.asarray(m), (q, s)) for k, m in {"2006-2012": y <= 2012, "2013-2019": (y > 2012) & (y <= 2019), "2020-2026": y >= 2020, "2022-2026": y >= 2022}.items()}
m = pd.Series((x - f), idx).groupby(idx.to_period("M")).sum(); out["monthly_win_rate"] = round(float((m > 0).mean()), 3); out["avg_net_per_month_bps"] = round(float(m.mean() * 1e4), 1)
out["best_10_months_share"] = round(float(m.nlargest(10).sum() / m.sum()), 3)
for n in ("US5", "US10", "US20"):
    g = lambda k, col: (lambda z: z.groupby(z.index.normalize()).last())(pd.read_csv(f"{D}/{k}/{n}.csv", index_col=0, parse_dates=True).iloc[:, col].dropna())
    a = g("adjusted_prices_csv", 0); m_ = pd.read_csv(f"{D}/multiple_prices_csv/{n}.csv", index_col=0, parse_dates=True).PRICE.dropna(); P = m_.groupby(m_.index.normalize()).last()
    a = a[a.index.weekday < 5]; r = (a.diff() / P.reindex(a.index).ffill().shift(1)).dropna(); per = r.index.to_period("M"); rk = pd.Series(1, r.index).groupby(per).cumcount(ascending=False)
    for lab, u, v in (("before_2006", "1983", "2005-12"), ("2006_2024", "2006", "2024-02")):
        e = r.where(rk < 3).loc[u:v].dropna(); z = r.where(rk >= 3).loc[u:v].dropna()
        out[f"{n}_futures_{lab}"] = {"start": str(e.index[0].date()), "last3_mean_bps_per_day": round(float(e.mean() * 1e4), 2), "t_mean": round(float(e.mean() / e.std() * len(e) ** .5), 2), "other_days_mean_bps": round(float(z.mean() * 1e4), 2)}
json.dump(out, open("diag_r943.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False, indent=0))
