"""独立复核：r38-congress-cluster-buys 与 r34-quantconnect-senate-buys。

只按 trading-ideas/backtests/2026-11-30-1247/PRE_REGISTER_congress.md 重写，
不 import 被复核方的 lib.py / backtest_congress.py。
对照：同目录 results_r38.json / results_r34.json（Claude 2026-11-30 跑的结果）。

口径（PRE_REGISTER）：
- 披露：rxj0102/congressional-trading-alpha 两院电子 PTR；只用 P/S、非期权、
  资产 ST/CS 或空；0 <= 申报日-交易日 <= 365 天。
- 价格：Johnbrick123/sp500-data prices.parquet（adj_close）；股票池 = 进场日当天
  S&P 500 成员（membership_intervals.parquet，renames.csv 映射）。
- 进场：申报日之后第一个交易日收盘进场，从下一个交易日起计收益，持有 21 个交易日；
  每日等权；无持仓日收益 0；成本单边 5bps 按每日权重变化绝对值之和。
- Sharpe 日收益均值/标准差(ddof=1) x sqrt(252)，rf=0；基准同期 SPY buy-and-hold。
- 窗口 2015-01-02 -> 2026-11-25；筛选段前 80% 交易日、留出段后 20%（按交易日数事先切分）。
- 熊市段：SPY 收盘低于前高 -20% 的交易日（前高从 2006-01-03 起算），合并计算，熊市段 Sharpe 按日收益 x sqrt(252)。
- 交易数 = 开仓次数（股票 x 进场日去重）。
- r34：参议员买入做多。r38：某只股票在申报日往前 30 个自然日内（含当日）有 >=3 位
  不同议员申报买入时，于该申报日触发进场。

实现上的独立写法：不用权重矩阵 cnt>0 的向量化路径，改用“持仓区间”显式构造：
每笔开仓产生 [entry+1, entry+21] 的持有区间；某日某只股票只要被任一区间覆盖即持有
（重叠开仓不加倍，与“每日等权、同一股票一份仓位”一致）；当日权重 = 1/当日持有只数。
"""
import json, os, re, sys
import numpy as np
import pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work", "data")
START, END = pd.Timestamp("2015-01-02"), pd.Timestamp("2026-11-25")
H = 21
COST = 0.0005

# ---------- 价格面板 ----------
px = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"),
                     columns=["date", "ticker", "adj_close"])
panel = px.pivot(index="date", columns="ticker", values="adj_close").sort_index()
spy_close_long = panel["SPY"].loc["2006-01-03":END].dropna()
# 收益矩阵：从 2014-06-01 起（窗口前 40 天的开仓会延续进窗口，需覆盖）
rets = panel.loc["2014-06-01":].pct_change(fill_method=None)
dates = rets.index
R = rets.fillna(0.0)
spy_ret = rets["SPY"]
win_idx = R.loc[START:END].index
print("window trading days:", len(win_idx), win_idx[0].date(), win_idx[-1].date())

# ---------- 成员映射 ----------
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["base"] = mem.ticker.str.replace(r"-\d{6}$", "", regex=True)
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
ren = dict(zip(*[pd.read_csv(os.path.join(D, "sp", "renames.csv"))[c]
                 for c in ("old", "new")]))
by_base = {}
for base, g in mem.groupby("base"):
    by_base[base] = [(t, s, e) for t, s, e in
                     zip(g.ticker, g.start, g.end)]

def label_of(ticker, day):
    t = str(ticker).strip().upper().replace(".", "-").replace("/", "-")
    for cand in (t, ren.get(t)):
        if cand is None or cand not in by_base:
            continue
        for lab, s, e in by_base[cand]:
            if s <= day < e and lab in R.columns:
                return lab
    return None

# ---------- 披露事件 ----------
frames = []
for ch, f in [("house", "house_ptr_transactions.csv"),
              ("senate", "senate_ptr_transactions.csv")]:
    d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
    d = d[d.transaction_type.isin(["P", "S"]) & (~d.option.astype(bool)) & d.ticker.notna()]
    d = d[d.asset_type.isna() | d.asset_type.isin(["ST", "CS"])]
    d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
    d["transaction_date"] = pd.to_datetime(d.transaction_date, errors="coerce")
    d["lag"] = (d.filing_date - d.transaction_date).dt.days
    d = d[(d.lag >= 0) & (d.lag <= 365)]
    d["chamber"] = ch
    frames.append(d)
ev_all = pd.concat(frames, ignore_index=True)
n_all = len(ev_all)
print("events after filters (n_all):", n_all)
d_np = dates.values
pos = np.searchsorted(d_np, ev_all.filing_date.values, side="right")
keep = pos < len(dates)
ev_all = ev_all[keep].copy()
ev_all["entry_i"] = pos[keep]
ev_all["entry"] = dates[pos[keep]]
ev_all["label"] = [label_of(t, d) for t, d in zip(ev_all.ticker, ev_all.entry)]
ev = ev_all[ev_all.label.notna()].copy()
ev = ev[(ev.entry >= START - pd.Timedelta(days=40)) & (ev.entry <= END)]
print("events mapped:", len(ev), ev.chamber.value_counts().to_dict())

# ---------- 持仓 -> 日收益 ----------
def daily_returns(opens):
    """opens: DataFrame[label, entry_i] 去重后的开仓。返回全 dates 的日收益 Series 与持仓天数占比。"""
    opens = opens.drop_duplicates(["label", "entry_i"])
    # 每只股票的持有区间并集（区间端点用交易日序号）
    held = {}  # label -> list of (a, b) 半开区间 [a, b)
    for lab, ei in zip(opens.label, opens.entry_i):
        a, b = int(ei) + 1, min(int(ei) + 1 + H, len(dates))
        held.setdefault(lab, []).append((a, b))
    # 逐日：当日持有只数与权重；权重矩阵按列（股票）构造，避免逐行循环过大
    n_days = len(dates)
    w = np.zeros((n_days, len(R.columns)))
    col = {c: i for i, c in enumerate(R.columns)}
    for lab, ivs in held.items():
        j = col[lab]
        for a, b in ivs:
            w[a:b, j] = 1.0  # 重叠区间不加倍
    n_held = (w > 0).sum(axis=1, keepdims=True)
    w = np.divide(w, n_held, out=np.zeros_like(w), where=n_held > 0)
    gross = (w * R.values).sum(axis=1)
    turn = np.abs(np.diff(w, axis=0, prepend=0)).sum(axis=1)
    r = pd.Series(gross - COST * turn, index=dates)
    invested = (n_held[:, 0] > 0)
    return r, invested, len(opens)

def sharpe(s, freq=252):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return None
    return float(s.mean() / s.std(ddof=1) * np.sqrt(freq))

def cumret(s):
    return float((1 + pd.Series(s).dropna()).prod() - 1)

def maxdd(s):
    eq = (1 + pd.Series(s).dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())

def report(name, r_full, legs):
    r = r_full.loc[win_idx]
    b = spy_ret.loc[win_idx]
    n = len(r)
    k = int(n * 0.8)
    s_scr, s_hold = r.iloc[:k], r.iloc[k:]
    b_scr, b_hold = b.iloc[:k], b.iloc[k:]
    # 熊市段
    dd = spy_close_long / spy_close_long.cummax() - 1
    bear_days = dd[dd <= -0.20].index
    idx_b = r.index.intersection(bear_days)
    s_bear = r.loc[idx_b]
    b_bear = spy_ret.loc[idx_b]
    out = {
        "legs": int(legs),
        "screen": {"n": len(s_scr), "strat": sharpe(s_scr), "spy": sharpe(b_scr),
                   "gate": max(0.6, sharpe(b_scr) + 0.5)},
        "holdout": {"n": len(s_hold), "strat": sharpe(s_hold), "spy": sharpe(b_hold),
                    "gate": max(0.6, sharpe(b_hold) + 0.5)},
        "bear": {"n_days": int(len(s_bear)), "strat": sharpe(s_bear), "spy": sharpe(b_bear)},
        "full": {"strat": sharpe(r), "spy": sharpe(b), "strat_cum": cumret(r),
                 "spy_cum": cumret(b), "strat_maxdd": maxdd(r), "spy_maxdd": maxdd(b)},
        "non_bear": {"n_days": int(len(r.index.difference(bear_days))),
                     "strat": sharpe(r.loc[r.index.difference(bear_days)]),
                     "spy": sharpe(b.loc[b.index.difference(bear_days)])},
    }
    out["screen"]["pass"] = out["screen"]["strat"] >= out["screen"]["gate"]
    out["holdout"]["pass"] = out["holdout"]["strat"] >= out["holdout"]["gate"]
    out["bear"]["pass"] = out["bear"]["strat"] >= out["bear"]["spy"]
    out["compliant"] = bool(out["screen"]["pass"] and out["holdout"]["pass"]
                            and out["bear"]["pass"] and legs >= 100)
    return out

# ---------- r34：参议员买入 ----------
sb = ev[(ev.chamber == "senate") & (ev.transaction_type == "P")][["label", "entry_i"]]
r34, inv34, legs34 = daily_returns(sb)
rep34 = report("r34", r34, legs34)

# ---------- r38：聚集买入 ----------
buys = ev[ev.transaction_type == "P"].sort_values("filing_date")
rows = []
for lab, g in buys.groupby("label"):
    fd = g.filing_date.values
    nm = g.filer_name.values
    ei = g.entry_i.values
    for i in range(len(g)):
        m = (fd > fd[i] - np.timedelta64(30, "D")) & (fd <= fd[i])
        if len(set(nm[m])) >= 3:
            rows.append((lab, ei[i]))
cl = pd.DataFrame(rows, columns=["label", "entry_i"])
r38, inv38, legs38 = daily_returns(cl)
rep38 = report("r38", r38, legs38)

# ---------- 对照 ----------
def compare(tag, rep, legs, invested, ref_path):
    ref = json.load(open(ref_path))
    rr = ref["report"]
    print(f"\n===== {tag} =====")
    checks = []
    def chk(name, mine, theirs):
        if isinstance(mine, str) or isinstance(theirs, str):
            ok = (mine == theirs)
        else:
            ok = (mine is None and theirs is None) or (
                mine is not None and theirs is not None and abs(mine - theirs) <= 1e-9)
        checks.append(ok)
        flag = "OK " if ok else "DIFF"
        print(f"  [{flag}] {name}: mine={mine} theirs={theirs}")
    chk("legs", legs, rr["legs"])
    chk("events_mapped", len(ev), ref["meta"]["events_mapped"])
    chk("events_total_after_filters", n_all, ref["meta"]["events_total_after_filters"])
    chk("screen.n", rep["screen"]["n"], rr["screen"]["n"])
    chk("screen.strat_sharpe", rep["screen"]["strat"], rr["screen"]["strat_sharpe"])
    chk("screen.spy_sharpe", rep["screen"]["spy"], rr["screen"]["spy_sharpe"])
    chk("screen.gate", rep["screen"]["gate"], rr["screen"]["gate"])
    chk("holdout.n", rep["holdout"]["n"], rr["holdout"]["n"])
    chk("holdout.strat_sharpe", rep["holdout"]["strat"], rr["holdout"]["strat_sharpe"])
    chk("holdout.spy_sharpe", rep["holdout"]["spy"], rr["holdout"]["spy_sharpe"])
    chk("holdout.gate", rep["holdout"]["gate"], rr["holdout"]["gate"])
    chk("bear.n_days", rep["bear"]["n_days"], rr["bear"]["n_days"])
    chk("bear.strat_sharpe", rep["bear"]["strat"], rr["bear"]["strat_sharpe"])
    chk("bear.spy_sharpe", rep["bear"]["spy"], rr["bear"]["spy_sharpe"])
    chk("full.strat_sharpe", rep["full"]["strat"], rr["full"]["strat_sharpe"])
    chk("full.spy_sharpe", rep["full"]["spy"], rr["full"]["spy_sharpe"])
    chk("full.strat_cum", rep["full"]["strat_cum"], rr["full"]["strat_cum"])
    chk("full.spy_cum", rep["full"]["spy_cum"], rr["full"]["spy_cum"])
    chk("full.strat_maxdd", rep["full"]["strat_maxdd"], rr["full"]["strat_maxdd"])
    chk("full.spy_maxdd", rep["full"]["spy_maxdd"], rr["full"]["spy_maxdd"])
    chk("non_bear.n_days", rep["non_bear"]["n_days"], rr["non_bear"]["n_days"])
    chk("non_bear.strat_sharpe", rep["non_bear"]["strat"], rr["non_bear"]["strat_sharpe"])
    chk("non_bear.spy_sharpe", rep["non_bear"]["spy"], rr["non_bear"]["spy_sharpe"])
    chk("invested_days_pct", round(float(pd.Series(invested, index=dates).loc[win_idx].mean() * 100), 1),
        ref["extra"]["invested_days_pct"])
    chk("screen_dates[0]", str(win_idx[0].date()), ref["extra"]["screen_dates"][0])
    chk("holdout_dates[0]", str(win_idx[int(len(win_idx) * 0.8)].date()), ref["extra"]["holdout_dates"][0])
    print(f"  ==> {sum(checks)}/{len(checks)} match; compliant mine={rep['compliant']} theirs={rr['compliant']}")
    return checks

c34 = compare("r34-quantconnect-senate-buys", rep34, legs34, inv34, "results_r34.json")
c38 = compare("r38-congress-cluster-buys", rep38, legs38, inv38, "results_r38.json")
allc = c34 + c38
print(f"\nTOTAL: {sum(allc)}/{len(allc)} match")
json.dump({"r34": rep34, "r38": rep38, "legs34": legs34, "legs38": legs38,
           "matches": f"{sum(allc)}/{len(allc)}"},
          open("recheck_r34_r38.json", "w"), indent=1, default=str)
