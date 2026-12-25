"""2026-12-25 第二批：7 条旧的不及格照原规则重跑，口径见 PRE_REGISTER_batch2.md。
用法：python3 rescore7.py            全跑
     python3 rescore7.py r626 r651   只跑几条
r643 要 $RESCORE_WORK/sp/prices.parquet 和 membership_intervals.parquet（github.com/Johnbrick123/sp500-data 的 data 发布）。"""
import os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, requests
import bt
from bt import panel, run, month_ends

GLOBAL10 = "SPY QQQ IWM EFA EEM VNQ GLD DBC IEF TLT".split()
EXIT = {"SIVB": -0.996, "SBNY": -0.998}


def switch(enter, leave):
    """enter 那天收盘起拿着，leave 那天收盘起空仓；同一天两个都成立时，看当时拿没拿。"""
    on, out = False, np.zeros(len(enter))
    for i, (a, b) in enumerate(zip(enter.values, leave.values)):
        on = (not b) if on else bool(a)
        out[i] = on
    return pd.Series(out, index=enter.index)


def r279():
    p = panel(["TLT", "USO"]).dropna()
    up = pd.DataFrame({"TLT": p["TLT"] - p["TLT"].rolling(14).mean(), "USO": p["USO"] - p["USO"].rolling(30).mean()})
    s = pd.Series(np.nan, index=p.index)
    s[(up < 0).all(axis=1)], s[(up > 0).all(axis=1)] = 1.0, 0.0
    return run("r279-uso-tlt-longonly-rescue", s.ffill().dropna().to_frame("TLT"), "2026-12-12", frequency="日频", ours=True)


def tfaa(lazy):
    from scipy.optimize import minimize
    p = panel(GLOBAL10 + ["TIP", "BIL"]); m = p.loc[month_ends(p.index)]
    score = sum(m / m.shift(k) - 1 for k in (1, 3, 6, 12)) / 4
    ret, rows, last = m.pct_change(fill_method=None), {}, None
    for i, d in enumerate(m.index):
        s = score.iloc[i]
        if s.isna().any():
            continue
        w = pd.Series(0.0, index=GLOBAL10)
        if s["TIP"] > 0:
            top = sorted(GLOBAL10, key=lambda t: (-s[t], t))[:6]
            h, x = ret.iloc[i - 35:i + 1][top].dropna(), np.repeat(1 / 6, 6)
            if len(h) >= 36:
                v = h.cov().values; v = 0.5 * v + 0.5 * np.diag(np.diag(v))
                z = minimize(lambda q: q @ v @ q * 1e4, x, bounds=[(0, 0.25)] * 6, method="SLSQP", options={"ftol": 1e-12},
                             constraints=[{"type": "eq", "fun": lambda q: q.sum() - 1}])
                if not z.success:
                    raise RuntimeError("最小方差没解出来：%s %s" % (d.date(), z.message))
                x = z.x
            w[top] = x; key = tuple(sorted(top))
        else:
            key = "IEF" if s["IEF"] > s["BIL"] else "现金"
            if key == "IEF":
                w["IEF"] = 1.0
        if not (lazy and last and last[0] == key):
            last = (key, w)
        rows[d] = last[1]
    return pd.DataFrame(rows).T


def r626():
    return run("r626-tfaa-threefold", tfaa(False), "2026-12-10", frequency="月频")


def r626b():
    return run("r626b-tfaa-low-turnover-rescue", tfaa(True), "2026-12-17", frequency="月频", ours=True)


def volume(t):
    path = os.path.join(bt.WORK, "vol_%s.csv" % t)
    if not os.path.exists(path):
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/" + t, timeout=60, headers={"User-Agent": "Mozilla/5.0"},
                         params=dict(period1=int(pd.Timestamp("1999-01-01").timestamp()), period2=int(time.time()), interval="1d"))
        r.raise_for_status(); z = r.json()["chart"]["result"][0]
        day = pd.to_datetime(z["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
        v = pd.Series(z["indicators"]["quote"][0]["volume"], index=day, dtype=float)
        v[~v.index.duplicated(keep="last")].dropna().to_csv(path)
    return pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]


def qqq():
    d = bt.fetch("QQQ"); c = d["Close"]; g = c.diff(); up, dn = g.clip(lower=0), -g.clip(upper=0)
    rsi = lambda a, b: 100 - 100 / (1 + a / b.replace(0, np.nan))
    wild = rsi(up.ewm(alpha=1 / 3, adjust=False).mean(), dn.ewm(alpha=1 / 3, adjust=False).mean())
    cutler = rsi(up.rolling(3).mean(), dn.rolling(3).mean())
    v = volume("QQQ").reindex(c.index); e = c.ewm(span=100, adjust=False).mean()
    vwap = ((d["High"] + d["Low"] + c) / 3 * v).rolling(10).sum() / v.rolling(10).sum()
    return c, wild, cutler, (wild < 22) & (e > e.shift(5)) & (c <= 0.99 * vwap)


def r651():
    c, _, cut, _ = qqq()
    return run("r651-qqq-cutler-rsi3", switch(cut < 10, c > c.shift(1)).to_frame("QQQ"), "2026-11-12", frequency="日频")


def r650b():
    _, wild, cut, dip = qqq()
    return run("r650b-qqq-dip-combined", switch(dip | (cut < 10), wild > 55).to_frame("QQQ"), "2026-12-18", frequency="日频", ours=True)


def r651b():
    _, wild, cut, _ = qqq()
    return run("r651b-qqq-cutler-rsi-exit", switch(cut < 10, wild > 55).to_frame("QQQ"), "2026-12-18", frequency="日频", ours=True)


def r643():
    sp = os.path.join(bt.WORK, "sp")
    mem = pd.read_parquet(os.path.join(sp, "membership_intervals.parquet"))
    p = pd.read_parquet(os.path.join(sp, "prices.parquet"), columns=["date", "ticker", "open", "close", "adj_close"],
                        filters=[("date", ">=", pd.Timestamp("2000-06-01"))])
    p = p[(p["date"] < bt.END) & p["ticker"].isin(set(mem["ticker"]) | {"SPY"})]
    C = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    O = (p["open"] * p["adj_close"] / p["close"]).groupby([p["date"], p["ticker"]]).last().unstack().reindex_like(C)
    days = C.index[C["SPY"].notna()]; C, O = C.loc[days], O.loc[days]
    me = month_ends(days); m = C.loc[me]; ret = m.pct_change(fill_method=None)
    rf = (1 + bt.rf(days)[0]).groupby(days.to_period("M")).prod() - 1
    ex = ret.sub(rf.reindex(me.to_period("M")).values, axis=0)
    since, until = mem["start"], mem["end"].fillna(pd.Timestamp("2099-01-01"))
    rows = {}
    for i, d in enumerate(me):
        if i < 60 or d < pd.Timestamp("2005-12-01"):
            continue
        names = [t for t in mem["ticker"][(since <= d) & (until > d)].unique() if t in C.columns and t != "SPY"]
        y, x = ex.iloc[i - 59:i + 1][names], ex["SPY"].iloc[i - 59:i + 1].values
        y = y.loc[:, y.notna().sum() >= 54]
        X = np.column_stack([np.ones(60), x, (x - x.mean()) ** 2]); b = {}
        for t in y:
            k = y[t].notna().values
            b[t] = np.linalg.lstsq(X[k], y[t].values[k], rcond=None)[0][2]
        s = pd.Series(b).sort_values(); n = len(s) // 5
        w = pd.Series(0.0, index=C.columns); w[s.index[:n]], w[s.index[-n:]] = 1 / n, -1 / n
        rows[d] = w
    W = pd.DataFrame(rows).T; W = W.loc[:, (W != 0).any()]
    full = W.reindex(days).ffill().fillna(0.0)
    held = (full != 0) | (full.shift(1) != 0) | (full.shift(2) != 0)              # 今天决定、明天卖，后天才不要价格
    member = pd.DataFrame(False, index=days, columns=C.columns)
    for t, a, z in zip(mem["ticker"], since, until):
        if t in member:
            member.loc[(days >= a) & (days < z), t] = True
    cols = [t for t in C.columns if t != "SPY" and (member[t].loc["2006":].any())]
    member, held = member[cols], held.reindex(columns=cols, fill_value=False)
    last = {t: C[t].last_valid_index() for t in cols}
    broke = {}
    F = C[cols].ffill()
    for t, r in EXIT.items():                                                   # 卖不掉的两只，最后一个价之后按下一笔成交算
        if t in F and held.loc[last[t]:, t].any():
            F.loc[F.index > last[t], t] *= 1 + r; broke[t] = str(last[t].date())
    px = C[cols].where(member).where(~held, F)
    # 开盘价只留真的买卖那天的，别的日子 run() 会填收盘价，成绩不变。不然 gate 查复权口径时，会把 2009 年初天天开盘后大跌的 ACAS 当成口径错
    deal = (full != full.shift(1)).shift(1, fill_value=False).reindex(columns=cols, fill_value=False)
    op = O[cols].where(px.notna() & C[cols].notna() & deal)
    gone = int(sum(held.loc[held.index > last[t], t].any() for t in cols if last[t] < days[-1]))
    print("名单 %d 只，每边 %d 到 %d 只，持有中停止交易 %d 只，银行两只：%s" % (
        len(cols), int((W > 0).sum(axis=1).min()), int((W > 0).sum(axis=1).max()), gone, broke), flush=True)
    return run("r643-sp500-coskewness", W.reindex(columns=cols, fill_value=0.0), "2000-06-30", frequency="月频", market="美股",
               todays_list=False, cost=5.0, close=px, open_=op, names_per_side=[int((W > 0).sum(axis=1).min()), int((W > 0).sum(axis=1).max())],
               stopped_while_held=gone, banks=broke)


if __name__ == "__main__":
    todo = sys.argv[1:] or ["r643", "r626", "r626b", "r279", "r651", "r650b", "r651b"]
    for t in GLOBAL10 + ["TIP", "BIL", "USO"]:
        bt.fetch(t)
    volume("QQQ")
    with ProcessPoolExecutor(4) as ex:
        for f in [ex.submit(globals()[n]) for n in todo]:
            f.result()
    print("全部跑完")
