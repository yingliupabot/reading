"""2026-12-26（claude，0445 PT）原样沿用 2026-12-24-0445。日内共用件：读 5 分钟线、日线、rf，成本。打分只用 ../common/gate.py。"""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "common"))
import gate
W = os.environ.get("WORK", os.path.join(HERE, "_work"))
SPLITS = [("2017-01-12", 2), ("2018-05-24", 3), ("2021-01-21", 2), ("2022-01-13", 2), ("2025-11-20", 2)]
SPREAD = {"SPY": 0.3, "QQQ": 0.3, "TQQQ": 2.0}
BORROW = 0.005 / 252


def bars(sym):
    d = pd.read_csv(os.path.join(W, "intra", sym.lower() + "-5m.tsv"), sep="\t")
    d["Date"] = pd.to_datetime(d["Date"], format="%m/%d/%Y %H:%M:%S")
    d = d.drop_duplicates("Date").set_index("Date").sort_index()
    d["day"] = d.index.normalize(); d["hm"] = d.index.strftime("%H:%M")
    return d


def by_day(d):
    """每天一组数组，第 i 个 = 09:30 起第 i 根。熔断停牌那几天（2020-03-09/12/16/18）缺的 bar 补上，位置才和钟点对得上：
    高低收用停牌前最后一根的收盘，成交量 0；开盘用复牌后第一根的开盘（停牌时下的单要等复牌才成交）。
    2026-12-24 复核时发现，第一次跑没补，那几天之后的 bar 都错位；只影响这 4 天。"""
    out = {}
    for k, g in d.groupby("day"):
        i = ((g.index - k).total_seconds() / 60 - 570) / 5
        g = g.set_index(i.astype(int))[["Open", "High", "Low", "Close", "Volume"]].astype(float); g = g.reindex(range(int(g.index.max()) + 1))
        g["Open"] = g["Open"].bfill(); g["Close"] = g["Close"].ffill().fillna(g["Open"]); g["Volume"] = g["Volume"].fillna(0)
        for c in ("High", "Low"): g[c] = g[c].fillna(g["Close"])
        out[k] = {c: g[c].values for c in g}
    return out


_p = None
def daily(cols=("SPY", "QQQ")):
    global _p
    if _p is None:
        x = pd.read_parquet(os.path.join(W, "data", "sp", "prices.parquet"), columns=["date", "ticker", "adj_close"])
        x = x[x.ticker.isin(["SPY", "QQQ"])]
        _p = x.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    return _p[list(cols)]


def rf_on(idx):
    rf = gate.load_rf_daily(os.path.join(W, "rf_daily_hybrid.csv"))
    s = pd.Series({pd.Timestamp(k): v for k, v in rf.items()}).sort_index()
    return s.reindex(idx, method="ffill").values


def raw_median(sym, d):
    """窗口内未复权收盘中位价"""
    c = d.groupby("day")["Close"].last()
    if sym == "TQQQ":
        f = pd.Series(1.0, index=c.index)
        for day, k in SPLITS:
            f[c.index < pd.Timestamp(day)] *= k
        c = c * f
    return float(c.median())


def cost(sym, d):
    return gate.ib_cost_bps(raw_median(sym, d), SPREAD[sym])


def grid(d):
    """5 分钟线和日线都有的交易日，返回 (idx, qqq, spy, rf)"""
    p = daily(); idx = pd.DatetimeIndex([x for x in sorted(d.day.unique()) if x in p.index])
    r = p.pct_change()
    return idx, r["QQQ"].reindex(idx).values, r["SPY"].reindex(idx).values, rf_on(idx)


def save(rid, tier, extra=None, rets=None):
    out = {"id": rid, "tier": tier, "rf_source": "hybrid（Ken French 到 2021-11-30 + FRED DTB3/252，GitHub 副本）"}
    out.update(extra or {})
    json.dump(out, open(os.path.join(HERE, "results_%s.json" % rid), "w"), ensure_ascii=False, indent=1, default=float)
    if rets is not None:
        rets.to_csv(os.path.join(HERE, "returns_%s.csv" % rid), float_format="%.8f")
    print(rid, tier["grade"], "t", tier["t"], tier["t_by"], "late", tier["t_late"], "post", tier["post_t"], "| trades", tier["trades"],
          "hold", tier["hold_days"], "cost", tier["cost_bps"], tier["window"], tier["why"], tier["report_only"], tier["use"])
    return out


def total(r):
    return float(np.prod(1 + np.asarray(r)) - 1)
