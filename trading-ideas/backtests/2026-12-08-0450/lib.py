"""2026-12-08 第二轮（claude）共用骨架：数据、quant-100 式日频引擎、月频聚合、调 gate.py。

门一律用 ../common/gate.py（不另写）。用法见 backtest_*.py。
数据（不进仓库）：
  _work/data/sp/prices.parquet          Johnbrick123/sp500-data release（download_data.sh）
  _work/rf_daily_hybrid.csv             Ken French 日度 RF（到 2021-11-30）+ FRED DTB3/252（之后），make_rf.py 生成
"""
import json, os, sys, math
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import gate  # noqa: E402

WORK = os.environ.get("WORK", os.path.join(HERE, "_work"))
PRICES = os.path.join(WORK, "data", "sp", "prices.parquet")
RF_CSV = os.path.join(WORK, "rf_daily_hybrid.csv")
COST = 0.0005
BEAR_ANCHOR = "2006-01-03"


def load_closes(tickers, start="2005-01-01", end="2026-11-30"):
    p = pd.read_parquet(PRICES, columns=["date", "ticker", "adj_close"])
    p = p[p.ticker.isin(tickers)]
    c = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    c = c.loc[start:end, tickers]
    spy_days = c["SPY"].dropna().index if "SPY" in c else c.dropna(how="all").index
    return c.loc[spy_days]


def rf_daily_series(idx):
    rf = gate.load_rf_daily(RF_CSV)
    keys = sorted(rf)
    last = rf[keys[-1]]
    s = pd.Series({pd.Timestamp(k): v for k, v in rf.items()}).sort_index()
    out = s.reindex(idx).ffill().fillna(last)
    filled = int((idx > pd.Timestamp(keys[-1])).sum())
    return out, filled


def run_daily(target, closes, rf_d):
    """target: DataFrame（日期 × 标的）在调仓日给目标权重、其余日 NaN；前向填充持有。
    收盘 t 定仓，吃 t→t+1 收益；未投资部分按 rf 计息；成本 5bps × Σ|Δw|，在定仓当日扣。返回 (日收益, 换手, 调仓次数)。"""
    w = target.reindex(closes.index).ffill().fillna(0.0)
    ret = closes.pct_change(fill_method=None).fillna(0.0)
    held = w.shift(1).fillna(0.0)
    turnover = (w - w.shift(1, fill_value=0.0)).abs().sum(axis=1)
    cash = 1.0 - held.sum(axis=1)
    port = (held * ret).sum(axis=1) + cash * rf_d.shift(1).fillna(0.0) - COST * turnover
    n_trades = int((turnover > 1e-9).sum())
    return port, turnover, n_trades


def week_end_mask(idx):
    s = pd.Series(idx, index=idx)
    nxt = s.shift(-1)
    return (nxt.dt.to_period("W") != s.dt.to_period("W")) | nxt.isna()


def load_vix(idx, path=None):
    path = path or os.path.join(WORK, "rf", "VIXCLS.csv")
    v = pd.read_csv(path); v.columns = ["date", "vix"]
    v["date"] = pd.to_datetime(v.date); v["vix"] = pd.to_numeric(v.vix, errors="coerce")
    v = v.dropna().set_index("date").vix
    last = v.index[-1]
    out = v.reindex(idx).ffill()
    return out, int((idx > last).sum()), str(last.date())


def month_end_mask(idx):
    s = pd.Series(idx, index=idx)
    nxt = s.shift(-1)
    return (nxt.dt.month != s.dt.month) | nxt.isna()


def bear_daily(spy_close):
    c = spy_close.loc[BEAR_ANCHOR:]
    return (c / c.cummax() <= 0.80).reindex(spy_close.index).fillna(False)


def to_monthly(daily):
    return (1 + daily).groupby(daily.index.to_period("M")).prod() - 1


def max_dd(r):
    w = np.cumprod(1 + np.asarray(r))
    return float((w / np.maximum.accumulate(w) - 1).min())


def evaluate(port_d, spy_d, closes, start, end, freq, name, turnover=None, n_trades=None, extra=None):
    """freq: 'M'（月频收益）或 'D'（日频）。窗口 [start, end]。"""
    spy_close = closes["SPY"]
    bear_d = bear_daily(spy_close)
    pdx = port_d.loc[start:end]; sdx = spy_d.loc[start:end]
    if freq == "M":
        s = to_monthly(pdx); b = to_monthly(sdx)
        me = month_end_mask(spy_close.index)
        bear = bear_d[me].loc[start:end]
        bear.index = bear.index.to_period("M")
        bear = bear.reindex(s.index).fillna(False).values
        dates = [p.to_timestamp(how="end").normalize().date() for p in s.index]
        # 用该月最后一个交易日做期末日期
        last_td = spy_close.loc[start:end].groupby(spy_close.loc[start:end].index.to_period("M")).apply(lambda x: x.index[-1])
        dates = [d.date() for d in last_td.reindex(s.index)]
        ppy = 12
    elif freq == "W":
        idx = pdx.index
        wk = idx.to_period("W")
        s = (1 + pdx).groupby(wk).prod() - 1; b = (1 + sdx).groupby(wk).prod() - 1
        last_td = pd.Series(idx, index=idx).groupby(wk).last()
        bear = bear_d.reindex(last_td.values).values
        dates = [pd.Timestamp(d).date() for d in last_td.values]
        ppy = 52
    else:
        s = pdx; b = sdx; bear = bear_d.loc[start:end].values
        dates = [d.date() for d in s.index]; ppy = 252
    n = len(s); split = int(0.8 * n)
    rf = gate.load_rf_daily(RF_CSV)
    rf_p, filled = gate.rf_for_periods(dates, rf)
    out = gate.evaluate(s.values, b.values, rf_p, split, periods_per_year=ppy, bear_mask=bear, rf_filled=filled)
    yrs = n / ppy
    def ann(x): return float(np.prod(1 + np.asarray(x)) ** (1 / yrs) - 1)
    hs = s.values[split:]; hb = b.values[split:]
    out.update({
        "strategy": name, "frequency": {"M": "monthly", "W": "weekly", "D": "daily"}[freq],
        "window": {"start": str(dates[0]), "end": str(dates[-1]), "n_periods": n, "split_index": split,
                   "split_date": str(dates[split])},
        "cumulative": {"strategy_total": float(np.prod(1 + s.values) - 1), "spy_total": float(np.prod(1 + b.values) - 1),
                       "holdout_strategy": float(np.prod(1 + hs) - 1), "holdout_spy": float(np.prod(1 + hb) - 1)},
        "annualized": {"strategy": ann(s.values), "spy": ann(b.values)},
        "max_drawdown": {"strategy": max_dd(s.values), "spy": max_dd(b.values)},
        "cost": "5bps one-way per unit turnover",
        "rf_source": "Ken French daily RF to 2021-11-30 (GitHub copy fernando-duarte/ERP) + FRED DTB3/252 after (GitHub copy eitank123/InverterModel)",
        "trades": {"rebalances_with_change": n_trades,
                   "turnover_per_year": float(turnover.loc[start:end].sum() / yrs) if turnover is not None else None},
    })
    if extra:
        out.update(extra)
    return out


def write(name, out):
    path = os.path.join(HERE, "results_%s.json" % name)
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    f = out["full"]; h = out["holdout"]; sg = out["segments"]
    print("%s: tier=%s | %s | label=%s" % (name, out["tier"], out["reason"], out["label"]))
    print("  full t_gate %.2f (ols %.2f nw %.2f) alpha %.2f%%/yr beta %.2f corr %.2f | holdout alpha %.2f%%/yr beta %.2f" % (
        f["t_gate"], f["t_ols"], f["t_nw"], f["alpha_annual"] * 100, f["beta"], f["corr"], h["alpha_annual"] * 100, h["beta"]))
    print("  sharpe full %.2f/%.2f screen %.2f/%.2f holdout %.2f/%.2f bear %.2f/%.2f nonbear %.2f/%.2f" % tuple(
        x for k in ["full", "screen", "holdout", "bear", "non_bear"] for x in (sg[k]["sharpe"], sg[k]["spy_sharpe"])))
    print("  ann %.2f%% vs %.2f%% | mdd %.1f%% vs %.1f%% | trades %s | window %s" % (
        out["annualized"]["strategy"] * 100, out["annualized"]["spy"] * 100, out["max_drawdown"]["strategy"] * 100,
        out["max_drawdown"]["spy"] * 100, out["trades"]["rebalances_with_change"], out["window"]))
