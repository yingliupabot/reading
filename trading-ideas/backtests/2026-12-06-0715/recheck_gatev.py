"""r15-gatev-pairs 复核（2026-12-06 claude）：可选时点 S&P 500 成员股票池（去幸存者偏差）。
与 2026-11-11/backtest_gatev.py 规则完全相同（12 个月形成、20 对最小 SSD、2σ 开仓、
穿零平仓、6 个月交易、6 个重叠 cohort、每次开/平各扣 5bps），股票池两种：current = 原脚本口径；pit =
每个形成月末取当时的 S&P 500 成员、且形成期 252 个交易日价格齐全；交易期内退市的
股票退市后收益按 0、标准化价格前值填充（数据集无退市收益，同前几轮惯例）。
数据：Johnbrick123/sp500-data（prices.parquet、membership_intervals.parquet）。
另外修正原脚本的一处前视：原脚本 sig = s[:n_form].std()，而 s 是交易期价差（约 126 天），
s[:n_form] 实际取的是整个交易期的标准差，用到了未来数据；预注册写的是「形成期价差标准差」。
用法：python3 recheck_gatev.py DATA_DIR [pit|current] [formation|original] [2.0|1.5]
"""
import sys, os, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib1111 import report, sharpe  # = 2026-11-11/lib.py 原样（原脚本用的那版）

D = sys.argv[1] if len(sys.argv) > 1 else "_work/data"
UNIV = sys.argv[2] if len(sys.argv) > 2 else "pit"          # pit | current
SIGMA = sys.argv[3] if len(sys.argv) > 3 else "formation"   # formation | original
K = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0        # 2.0 = r15-gatev-pairs；1.5 = r15-gatev-pairs-15s
TAG = ("r15-gatev-pairs" if K == 2.0 else "r15-gatev-pairs-15s") + f"-{UNIV}-{SIGMA}"
p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "adj_close"])
p = p[p.date >= "2005-06-01"]
W = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
spy_px = W["SPY"].loc["2006-01-03":"2026-10-30"].dropna()
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
P = W.reindex(spy_px.index)
tickers = [t for t in P.columns if t in set(mem.ticker)]
P = P[tickers]
R = P.pct_change(fill_method=None).fillna(0.0).values
logp = np.log(P.ffill().values)
tdays = P.index
n_days = len(tdays)
me = pd.DatetimeIndex([g.iloc[-1] for _, g in pd.Series(tdays).groupby(tdays.to_period("M"))])
forms = [m for m in me if pd.Timestamp("2006-12-31") <= m <= pd.Timestamp("2026-04-30")]
col = {t: i for i, t in enumerate(tickers)}

CUR = sorted(set(mem.loc[mem.end.isna(), "ticker"]) & set(col))
def members_at(d):
    if UNIV == "current":   # 原脚本口径：现任成员，且 2006-03-01 前已上市、2026-10-01 后仍有价
        return [t for t in CUR if P[t].first_valid_index() is not None and P[t].first_valid_index() <= pd.Timestamp("2006-03-01")
                and P[t].last_valid_index() >= pd.Timestamp("2026-10-01")]
    ok = (mem.start <= d) & (mem.end.isna() | (mem.end >= d))
    return sorted(set(mem.loc[ok, "ticker"]) & set(col))

cohort_daily, n_pairs_total, n_roundtrips, usz = {}, 0, 0, []
for m in forms:
    mend = tdays.get_loc(m); mstart = mend - 251
    if mstart < 0:
        continue
    idx = np.array([col[t] for t in members_at(m)])
    raw = P.values[mstart:mend + 1][:, idx]
    idx = idx[~np.isnan(raw).any(axis=0)]  # full formation history
    usz.append(len(idx))
    X = np.exp(logp[mstart:mend + 1][:, idx] - logp[mstart][idx])
    G = X.T @ X; dg = np.diag(G)
    SSD = dg[:, None] + dg[None, :] - 2 * G
    np.fill_diagonal(SSD, np.inf); SSD[np.tril_indices(len(idx))] = np.inf
    flat = np.argpartition(SSD, 20, axis=None)[:20]
    pairs = [np.unravel_index(f, SSD.shape) for f in flat]
    tstart = mend + 1; tend = min(mend + 126, n_days - 1)
    Xn = np.exp(logp[mstart:tend + 1][:, idx] - logp[mstart][idx])
    n_form = mend - mstart + 1
    Xtr = Xn[n_form:]
    Rtr = R[tstart:tend + 1][:, idx]
    pair_ret = np.zeros((len(Xtr), len(pairs)))
    for pi, (i, j) in enumerate(pairs):
        s = Xtr[:, i] - Xtr[:, j]
        if SIGMA == "formation":   # 预注册写法：形成期价差的标准差
            sig = (Xn[:n_form, i] - Xn[:n_form, j]).std(ddof=1)
        else:                      # 原脚本写法：s 是交易期价差，s[:n_form] 实际取了整个交易期（前视）
            sig = s[:n_form].std(ddof=1)
        if sig == 0 or np.isnan(sig):
            continue
        active, pend_open, pend_close = 0, None, False
        for k in range(1, len(Xtr)):
            if active != 0:
                pair_ret[k, pi] += -active * (Rtr[k - 1, i] - Rtr[k - 1, j]) / 2
            if pend_open is not None:
                active = pend_open; pend_open = None
                pair_ret[k, pi] -= 0.0005; n_roundtrips += 1
            if pend_close:
                active = 0; pend_close = False
                pair_ret[k, pi] -= 0.0005
            if active == 0 and pend_open is None:
                if abs(s[k]) > K * sig:
                    pend_open = 1 if s[k] > 0 else -1
            elif active != 0:
                if (active == 1 and s[k] <= 0) or (active == -1 and s[k] >= 0):
                    pend_close = True
        if active != 0:
            pair_ret[-1, pi] -= 0.0005
    n_pairs_total += len(pairs)
    cret = pair_ret.mean(axis=1)
    for k in range(1, len(cret)):
        cohort_daily.setdefault(tdays[tstart + k - 1], []).append(cret[k])

print("universe per formation: min", min(usz), "median", int(np.median(usz)), "max", max(usz))
print("pairs formed:", n_pairs_total, "round trips:", n_roundtrips)
strat = pd.Series({d: float(np.mean(v)) for d, v in sorted(cohort_daily.items())}).loc["2007-01-03":"2026-10-30"].dropna()
spy_d = spy_px.pct_change().loc[strat.index]
out = report(TAG, strat, strat, 252, spy_px, spy_d, n_roundtrips * 2, "2007-01->2026-10")
for seg in ("screen", "holdout"):   # 2026-12-05 起门 = max(0.6, SPY+0.2)
    out[seg]["gate_old_plus05"] = out[seg]["gate"]
    out[seg]["gate"] = max(0.6, out[seg]["spy_sharpe"] + 0.2)
    out[seg]["pass"] = out[seg]["strat_sharpe"] >= out[seg]["gate"]
out["compliant"] = bool(out["screen"]["pass"] and out["holdout"]["pass"] and out["bear"]["pass"] and not out["blocked"])
out["universe_per_formation"] = {"min": int(min(usz)), "median": int(np.median(usz)), "max": int(max(usz))}
print(json.dumps(out, indent=1, ensure_ascii=False))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"results_recheck_{TAG}.json"), "w"), indent=1, ensure_ascii=False)
