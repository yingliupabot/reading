"""22 条重跑的公用部分：Yahoo 复权日线、国库券利率、成本、调 common/gate.py 的 judge()。
数据缓存在 RESCORE_WORK（默认系统临时目录），不进仓库。价格止于 2026-12-23 收盘，和当天的每日任务一致。"""
import json, os, sys, tempfile, time
import numpy as np, pandas as pd, requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import gate  # noqa: E402

WORK = os.environ.get("RESCORE_WORK") or os.path.join(tempfile.gettempdir(), "rescore_work")
os.makedirs(WORK, exist_ok=True)
START, END = "2006-01-01", "2026-12-24"          # END 不含当天
FIELDS = ["Open", "High", "Low", "Close", "RawClose", "RawOpen", "Div"]

SPREAD = {}
for line in open(os.path.join(HERE, "..", "common", "spreads.csv"), encoding="utf-8"):
    p = line.strip().split(",")
    if len(p) > 2 and not line.startswith("#") and p[0] != "ETF":
        SPREAD[p[0]] = float(p[1])


def fetch(t, start="1993-01-01"):
    """复权 OHLC：开高低按 复权收盘 ÷ 原始收盘 的比例调。RawClose 是 Yahoo 只调过拆股的收盘。"""
    path = os.path.join(WORK, "px_%s.csv" % t.replace("^", "_").replace("=", "_"))
    if not os.path.exists(path):
        for k in range(4):
            r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/" + t, timeout=60,
                             headers={"User-Agent": "Mozilla/5.0"},
                             params=dict(period1=int(pd.Timestamp(start).timestamp()), period2=int(time.time()) + 86400,
                                         interval="1d", events="div,split"))
            if r.status_code != 429:
                break
            time.sleep(3 * (k + 1))
        r.raise_for_status()
        z = r.json()["chart"]["result"][0]
        day = lambda s: pd.to_datetime(s, unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
        q = z["indicators"]["quote"][0]
        d = pd.DataFrame({"Open": q["open"], "High": q["high"], "Low": q["low"], "RawClose": q["close"],
                          "Close": z["indicators"]["adjclose"][0]["adjclose"]}, index=day(z["timestamp"]), dtype=float)
        d = d[~d.index.duplicated(keep="last")].dropna(subset=["Close", "RawClose"])
        d["RawOpen"] = d["Open"]
        for c in ("Open", "High", "Low"):
            d[c] = d[c] * d["Close"] / d["RawClose"]
        div = z.get("events", {}).get("dividends", {})
        dv = pd.Series({day(int(k)): v["amount"] for k, v in div.items()}, dtype=float)
        d["Div"] = dv.groupby(level=0).sum().reindex(d.index).fillna(0.0) if len(dv) else 0.0
        d[FIELDS].to_csv(path)
    d = pd.read_csv(path, index_col=0, parse_dates=True)
    return d[d.index < END]


def panel(tickers, col="Close"):
    spy = fetch("SPY").index
    return pd.DataFrame({t: fetch(t)[col].reindex(spy) for t in tickers})


def rf(idx):
    d, src = gate.load_rf_daily_with_source(os.path.join(WORK, "ff_rf_daily.csv"))
    s = pd.Series(d, dtype=float); s.index = pd.to_datetime(s.index); s = s.sort_index()
    return s.reindex(idx, method="ffill"), src, int((idx > s.index[-1]).sum())


def swing_cost(ts):
    return [max(5.0, SPREAD.get(t, 20.0)) for t in ts]


def ib_cost(ts, idx):
    """短线：窗口里没复权的中位价 + 价差表（表外 20）。"""
    return [gate.ib_cost_bps(float(fetch(t)["RawClose"].reindex(idx).median()), SPREAD.get(t, 20.0)) for t in ts]


def month_ends(idx):
    """每个月最后一个交易日；最后一个月没走完的不算。"""
    s = pd.Series(idx, index=idx).groupby(idx.to_period("M")).last()
    return pd.DatetimeIndex(s.values if idx[-1] + pd.offsets.BDay(1) > s.index[-1].end_time else s.values[:-1])


def on_month_ends(idx, decide):
    rows = {d: decide(d) for d in month_ends(idx)}
    return pd.DataFrame({d: r for d, r in rows.items() if r is not None}).T.astype(float).fillna(0.0)


def save(rid, out, idx, w, extra):
    a, b = (idx.get_loc(pd.Timestamp(x)) for x in out["window"])
    px = panel(["QQQ", "SPY"]).reindex(idx)
    cum = {k: round(float(px[k].iloc[b] / px[k].iloc[a - 1] - 1), 4) for k in px}
    res = dict(id=rid, tier=out, cum_qqq=cum["QQQ"], cum_spy=cum["SPY"], **extra)
    if w is not None:
        res["turnover_per_year"] = round(float(w.diff().abs().sum(axis=1).iloc[a:b + 1].sum() / ((b - a + 1) / 252)), 2)
        res["share_of_days_invested"] = round(float((w.abs().sum(axis=1).iloc[a:b + 1] > 0).mean()), 3)
    json.dump(res, open(os.path.join(HERE, "results_%s.json" % rid), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = out["report_only"]
    print("%-52s %-6s t %6.2f 后 %-6s 笔 %4d 拿 %6.1f天 夏普 %.2f/%.2f 年 %.1f%%/%.1f%% 撤 %.0f%% | %s" % (
        rid, out["grade"], out["t"], out["post_t"], out["trades"], out["hold_days"], r["sharpe_excess"], r["sharpe_excess_qqq"],
        100 * r["cagr"], 100 * r["cagr_qqq"], 100 * r["max_drawdown"], out["why"]), flush=True)
    return res


def run(rid, w, published, *, frequency, market="美国ETF", cash_like=(), ours=False, todays_list=None, start=START, end=END,
        cost=None, close=None, open_=None, **extra):
    """w：决定那天收盘后的目标权重（日期 × 标的），中间的日子沿用上一次。短线自动换成 IB 实际成本再算。"""
    ts = list(w.columns)
    idx = fetch("SPY").index
    idx = idx[(idx >= start) & (idx < end)]
    full = w.reindex(idx.union(w.index)).ffill().reindex(idx).fillna(0.0)
    c = (panel(ts) if close is None else close).reindex(idx)
    o = (panel(ts, "Open") if open_ is None else open_).reindex(idx)
    o = o.where(o > 0, c)                                      # 缺开盘价的日子用收盘价
    f, src, filled = rf(idx)
    qs = panel(["QQQ", "SPY"]).pct_change(fill_method=None).reindex(idx).fillna(0.0)
    kw = dict(market=market, frequency=frequency, fixed_names=False, open_=o.values, ours=ours, todays_list=todays_list,
              cash_like=[ts.index(t) for t in cash_like])
    go = lambda cb: gate.judge(c.values, full.values, qs["QQQ"].values, qs["SPY"].values, f.values, [d.date() for d in idx],
                               published, cost_bps=cb, **kw)
    out = go(cost or swing_cost(ts))
    if out["short_line"] and cost is None:
        out = go(ib_cost(ts, idx))
    return save(rid, out, idx, full, dict(rf_source=src, rf_filled_days=filled, tickers=ts, **extra))
