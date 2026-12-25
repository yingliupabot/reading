"""2026-12-25 重跑 22 条：规则照原代码，不改参数；口径见 PRE_REGISTER.md。
用法：python3 rescore.py            全跑（4 个进程）
     python3 rescore.py r193 r195   只跑几条
r58 要 $RESCORE_WORK/equitypc_cboe.csv（cdn.cboe.com/resources/options/volume_and_call_put_ratios/equitypc.csv），
r5 要 pmms.csv（freddiemac.com/pmms/docs/PMMS_history.csv），r18 要 cons.csv（github.com/datasets/s-and-p-500-companies）。"""
import itertools, os, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd, requests
import bt
from bt import gate, panel, run, on_month_ends, month_ends

SPY_IDX = bt.fetch("SPY").index
ETFS = ("SPY QQQ XHB TLT GLD DBC TIP IEF BIL SHY EEM VEA AGG IWM VNQ EFA UUP DIA IYT VIXM EWA EWC EWG EWH EWJ EWS EWU EWY "
        "EWT EWZ FXI LQD").split()


def me_px(ts, start="2004-01-31"):
    """完整月份的月末收盘。"""
    p = panel(ts)
    return p.loc[month_ends(p.index)].loc[start:]


def mom(m, n):
    return m / m.shift(n) - 1


def avg_mom(m, ns):
    return sum(mom(m, n) for n in ns) / len(ns)


def week_last(idx):
    return pd.DatetimeIndex(pd.Series(idx, index=idx).groupby(idx.to_period("W-FRI")).last().values)


def wilder(c, n):
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def r5():
    m = pd.read_csv(os.path.join(bt.WORK, "pmms.csv"), skipinitialspace=True)
    m = pd.Series(pd.to_numeric(m["pmms30"], errors="coerce").values, index=pd.to_datetime(m["date"])).dropna()
    wk = pd.DataFrame({"m": m.resample("W-FRI").last(), "x": panel(["XHB"])["XHB"].dropna().resample("W-FRI").last()}).dropna()
    sig = (wk["m"] - wk["m"].shift(12)) > 0.25                       # 前 12 周没有变化值，照原代码拿 XHB
    days = week_last(SPY_IDX)
    lab = days.to_period("W-FRI").end_time.normalize()
    s = pd.Series(sig.reindex(lab).values, index=days).dropna().astype(bool)
    s = s[s.index >= panel(["XHB"])["XHB"].first_valid_index()]
    w = pd.DataFrame({"SPY": s.astype(float), "XHB": (~s).astype(float)})
    return run("r5-mortgage-homebuilder-rotation", w, "2026-05-31", frequency="周频")


def r17():
    """盘中止损：自己逐日模拟，再用 site_tier()。A = 次日开盘进出，B = 次日收盘进出；止损两份都按止损价，开盘已低过的按开盘价。"""
    d = bt.fetch("SPY")
    f = d["Close"] / d["RawClose"]
    c, h, l, o = d["RawClose"], d["High"] / f, d["Low"] / f, d["RawOpen"]
    wk = c.resample("W-FRI").last()
    macd = wk.ewm(span=12, adjust=False).mean() - wk.ewm(span=26, adjust=False).mean()
    hist = macd - macd.ewm(span=9, adjust=False).mean()
    rising = (hist > hist.shift(1))
    wl = week_last(d.index)
    up = pd.Series(rising.reindex(wl.to_period("W-FRI").end_time.normalize()).values, index=wl)
    bias = up.astype(float).reindex(d.index).ffill().shift(1).fillna(0.0)    # 只看上一个走完的周
    k = (100 * (c - l.rolling(5).min()) / (h.rolling(5).max() - l.rolling(5).min())).rolling(3).mean()
    a0 = d.index.searchsorted(pd.Timestamp(bt.START))
    C, H, L, O, F, A = (x.values for x in (c, h, l, o, f, d["Close"]))
    n = len(d)
    seg = []                       # (决定买的那天, 决定卖/止损那天, 止损价或 None)
    pos = armed = False; sig = None; out_next = False; stop = np.nan; ent = None
    for i in range(a0, n):
        if pos:
            stop = max(stop, min(L[i - 1], L[i - 2]))
            if out_next:           # 昨天（周末）收盘决定走，今天成交，先于盘中止损
                seg.append((ent, i - 1, None)); pos = out_next = False
            elif L[i] <= stop:
                seg.append((ent, i, stop)); pos = False
        else:
            if sig is not None:
                if C[i] > H[sig]:
                    pos, ent, stop = True, i, L[sig] * 0.99
                sig = None
            if not pos and np.isfinite(k.iloc[i]):
                if k.iloc[i] < 30:
                    armed = True
                elif armed and bool(bias.iloc[i]):
                    sig, armed = i, False
        if pos and d.index[i] in up.index and not bool(up.loc[d.index[i]]):
            out_next = True
    if pos:
        seg.append((ent, n - 1, None))

    def sim(late, bps):
        r, held = np.zeros(n), np.zeros(n)
        for e, x, st in seg:
            b = e + 1                                  # 成交那天
            if b >= n:
                continue
            last = x if st is not None else min(x + 1, n - 1)
            if late and st is not None and last <= b:  # 收盘才买，当天盘中已经止损：没买成
                continue
            for i in range(b, last + 1):
                start = (C[i] if late else O[i]) * F[i] if i == b else A[i - 1]
                if i == last and st is not None:
                    end = min(st, O[i]) * F[i]
                    if i == b:
                        end = min(end, start)
                elif i == last and x + 1 < n:
                    end = A[i] if late else O[i] * F[i]
                else:
                    end = A[i]
                r[i] += end / start - 1 - (bps / 1e4) * ((i == b) + (i == last and (st is not None or x + 1 < n)))
                held[i] = 1.0
        return r, held
    first = seg[0][0] + 1
    idx = d.index[first:]
    rfv, src, filled = bt.rf(d.index)
    bps = bt.ib_cost(["SPY"], idx)[0]
    mk = lambda late, m: (lambda z: (z[0] + (1 - z[1]) * rfv.values)[first:])(sim(late, m * bps))
    held = sim(False, bps)[1][first:]
    q, s = (bt.fetch(t)["Close"].reindex(d.index).pct_change(fill_method=None).values[first:] for t in ("QQQ", "SPY"))
    out = gate.site_tier(mk(False, 1), q, s, s, rfv.values[first:], [x.date() for x in idx], "1993-12-31", market="美国ETF",
                         frequency="日频", hold_days=float(held.sum() / len(seg)), trades=2 * len(seg), fixed_names=False,
                         short=1.0 if held.sum() / len(seg) < 5 else 0.0, top=s, strat_late=mk(True, 1), strat_2x=mk(False, 2),
                         cost_bps=[bps])
    return bt.save("r17-triple-screen-elder", out, d.index, None, dict(entries=len(seg), tickers=["SPY"], rf_source=src,
                   rf_filled_days=filled, share_of_days_invested=round(float(held.mean()), 3)))


def r18():
    con = pd.read_csv(os.path.join(bt.WORK, "cons.csv"))
    con = con[con["GICS Sector"] != "Financials"]
    tick = {s.replace(".", "-"): int(k) for s, k in zip(con["Symbol"], con["CIK"])}

    def frame(tag, per):
        p = os.path.join(bt.WORK, "sec_%s_%s.csv" % (tag, per))
        if not os.path.exists(p):
            for k in range(6):                       # 一次一个，被限速就多等
                time.sleep(0.5 + 15 * k)
                r = requests.get("https://data.sec.gov/api/xbrl/frames/us-gaap/%s/USD/%s.json" % (tag, per), timeout=60,
                                 headers={"User-Agent": "research-script/1.0"})
                if r.status_code != 429:
                    break
            rows = [] if r.status_code == 404 else (r.raise_for_status(), r.json()["data"])[1]
            pd.DataFrame([(x["cik"], x["end"], x["val"]) for x in rows], columns=["cik", "end", "val"]).to_csv(p, index=False)
        return pd.read_csv(p)
    gp = pd.concat([frame("GrossProfit", "CY%d" % y) for y in range(2008, 2026)])
    at = pd.concat([frame("Assets", "CY%dQ%dI" % q) for q in itertools.product(range(2008, 2027), (1, 2, 3, 4)) if q < (2026, 4)])
    fund = gp.drop_duplicates(["cik", "end"], keep="last").merge(at.drop_duplicates(["cik", "end"], keep="last"), on=["cik", "end"])
    fund = fund[fund["val_y"] > 0].assign(end=lambda z: pd.to_datetime(z["end"]), gpa=lambda z: z["val_x"] / z["val_y"])

    def px(t):
        try:
            return bt.fetch(t, "2005-01-01")
        except (requests.HTTPError, KeyError, TypeError) as e:
            print("r18 没有价格", t, type(e).__name__); return None
    with ThreadPoolExecutor(8) as ex:
        P = {t: d for t, d in zip(tick, ex.map(px, tick)) if d is not None}
    close = pd.DataFrame({t: d["Close"] for t, d in P.items()}).reindex(SPY_IDX)
    open_ = pd.DataFrame({t: d["Open"] for t, d in P.items()}).reindex(SPY_IDX)
    rows, cohort = {}, {}
    for y in range(2009, 2027):
        R = SPY_IDX[(SPY_IDX.year == y) & (SPY_IDX.month == 6)][-1]
        g = fund[(fund["end"] + pd.Timedelta(days=90) < R) & (fund["end"] > R - pd.DateOffset(months=18))]
        g = g.sort_values("end").groupby("cik")["gpa"].last()
        s = pd.Series({t: g.get(k, np.nan) for t, k in tick.items() if t in P and np.isfinite(close.at[R, t])}).dropna()
        cohort[y] = [len(s), 0]
        if len(s) < 100:
            continue
        top = s[s >= s.quantile(0.9)].index
        cohort[y][1] = len(top)
        rows[R] = pd.Series(1.0 / len(top), index=top)
    w = pd.DataFrame(rows).T.reindex(columns=close.columns).fillna(0.0)
    return run("r18-gpa-long", w, "2026-11-14", frequency="年频", market="美股", ours=True, todays_list=True,
               cost=[5.0] * w.shape[1], close=close.ffill(limit=5), open_=open_, cohort=cohort)


def r58():
    x = pd.read_csv(os.path.join(bt.WORK, "equitypc_cboe.csv"), skiprows=2)
    x.columns = [c.strip() for c in x.columns]
    s = pd.Series(pd.to_numeric(x["P/C Ratio"]).values, index=pd.to_datetime(x["DATE"].str.strip())).sort_index()
    a = s.rolling(10).mean()
    z = ((a - a.rolling(252).mean()) / a.rolling(252).std(ddof=1)).dropna()
    w = pd.DataFrame({"SPY": (z > 0).astype(float)})
    w = w[w.index.isin(SPY_IDX)]
    return run("r58-equity-pcr-10dma-contrarian", w, "2001-05-31", frequency="日频", end="2019-10-05")


def r193():
    m = me_px(["SPY", "TLT", "GLD", "DBC"])
    s = avg_mom(m, (1, 3, 6, 12))[["TLT", "GLD", "DBC"]]
    def f(d):
        if d not in s.index or s.loc[d].isna().any():
            return None
        return {"SPY": 0.6, s.loc[d].idxmax(): 0.4}
    return run("r193-carlson-adaptive-6040", on_month_ends(SPY_IDX, f), "2026-12-11", frequency="月频")


def r195():
    m = me_px(["SPY", "QQQ", "EEM", "VEA", "AGG", "TIP", "IEF", "BIL"])
    tot = sum(mom(m, n) for n in (1, 3, 6, 12))
    can = 12 * mom(m, 1) + 4 * mom(m, 3) + 2 * mom(m, 6) + mom(m, 12)
    a3 = avg_mom(m, (3, 6, 12))[["SPY", "QQQ", "EEM"]]
    def f(d):
        if d not in m.index or tot.loc[d].isna().any():
            return None
        if tot.at[d, "TIP"] <= 0 or tot.at[d, "SPY"] <= 0:
            return {"IEF" if tot.at[d, "IEF"] >= tot.at[d, "BIL"] else "BIL": 1.0}
        if (can.loc[d, ["SPY", "VEA", "EEM", "AGG"]] > 0).all():
            return {a3.loc[d].idxmax(): 1.0}
        return {"SPY": 1.0}
    return run("r195-haa-simple-upgrade", on_month_ends(SPY_IDX, f), "2026-10-31", frequency="月频", cash_like=["BIL"])


def r203():
    d = bt.fetch("SPY"); f = d["Close"] / d["RawClose"]
    c, h, l = d["RawClose"], d["High"] / f, d["Low"] / f
    mid = lambda n: (h.rolling(n).max() + l.rolling(n).min()) / 2
    t, k = mid(9), mid(26)
    a, b = ((t + k) / 2).shift(26), mid(52).shift(26)
    top, bot = np.maximum(a, b), np.minimum(a, b)
    on, w = False, []
    for x in range(len(d)):
        if np.isfinite(top.iloc[x]):
            if not on and c.iloc[x] > top.iloc[x] and t.iloc[x] > k.iloc[x]:
                on = True
            elif on and (c.iloc[x] < bot.iloc[x] or t.iloc[x] <= k.iloc[x]):
                on = False
        w.append(float(on))
    return run("r203-trend10-ichimoku-spy", pd.DataFrame({"SPY": w}, index=d.index), "2026-12-11", frequency="日频")


def r214():
    pool = ["SPY", "QQQ", "IWM", "VNQ", "IEF", "TLT", "EFA", "EEM", "DBC", "GLD"]
    p = panel(pool + ["TIP", "BIL"]); r = p.pct_change(fill_method=None); m = me_px(list(p.columns))
    tot = sum(mom(m, n) for n in (1, 3, 6, 12)); a3 = avg_mom(m, (3, 6, 12))
    def f(d):
        if d not in m.index or tot.loc[d].isna().any():
            return None
        if tot.at[d, "TIP"] <= 0:
            return {tot.loc[d, ["IEF", "BIL"]].idxmax(): 1.0}
        s = a3.loc[d, pool].sort_values(ascending=False, kind="mergesort")
        q = list(s[s > a3.at[d, "BIL"]].index[:5])
        if len(q) < 3:
            return {**{t: 1 / 3 for t in q}, "BIL": 1 - len(q) / 3}
        cor = r.loc[:d].iloc[-252:][q].corr()
        best = min(itertools.combinations(q, 3), key=lambda z: cor.loc[list(z), list(z)].values.sum())
        return {t: 1 / 3 for t in best}
    return run("r214-haa-gated-triplet", on_month_ends(SPY_IDX, f), "2026-11-24", frequency="月频", cash_like=["BIL"])


def r233():
    ts = ["SPY", "EWA", "EWC", "EWG", "EWH", "EWJ", "EWS", "EWU", "EWY", "EWT", "EWZ"]
    dv = panel(ts, "Div").fillna(0.0).rolling(252, min_periods=200).sum()
    y = (dv / panel(ts, "RawClose")).where(dv > 0)
    def f(d):
        s = y.loc[d].dropna().sort_values(kind="mergesort")
        if d < pd.Timestamp("2005-12-01") or len(s) < 6:
            return None
        return {**{t: 1 / 3 for t in s.index[-3:]}, **{t: -1 / 3 for t in s.index[:3]}}
    return run("r233-country-dividend-carry", on_month_ends(SPY_IDX, f), "2013-08-31", frequency="月频")


def r295b():
    c = panel(["DIA", "IYT"]); ma = c.rolling(200).mean()
    ok = ((c > ma).all(axis=1) & ma.notna().all(axis=1)).loc["2005-12-01":]
    ok = ok[ok.index.isin(week_last(SPY_IDX))]
    w = pd.DataFrame({"SPY": ok.astype(float), "SHY": (~ok).astype(float)})
    return run("r295b-dow-theory-confirmation-weekly", w, "2026-12-12", frequency="周频", ours=True, cash_like=["SHY"])


def r297():
    p = panel(["SPY"])["SPY"].loc["1996-01-01":]
    f = bt.rf(p.index)[0]
    ma = p.rolling(200).mean(); slow, fast = p > ma, p / p.shift(21) - 1 > 0
    reg = pd.Series(np.select([slow & fast, slow & ~fast, ~slow & ~fast], ["bull", "corr", "bear"], "reb"), index=p.index, dtype=object)
    reg[ma.isna()] = None
    nxt = (p.pct_change(fill_method=None) - f).shift(-1)
    mes, w, rows, last = set(month_ends(p.index)), {}, {}, None
    for d in p.index[p.index >= pd.Timestamp(bt.START) - pd.Timedelta(days=5)]:
        if d in mes or not w:
            h = pd.DataFrame({"g": reg.loc[:d].iloc[:-1], "r": nxt.loc[:d].iloc[:-1]}).dropna()
            q = {k: g["r"].mean() / g["r"].var() if len(g) > 20 else 0.0 for k, g in h.groupby("g")}
            top = max(q.values())
            w = {k: float(np.clip(v / top, 0, 1)) if top > 0 else 0.0 for k, v in q.items()}
            last = {k: round(v, 2) for k, v in w.items()}
        rows[d] = w.get(reg.loc[d], 0.0)
    return run("r297-regime-optimal-exposure-spy", pd.DataFrame({"SPY": rows}), "2026-03-31", frequency="日频", last_weights=last)


def r364():
    c4 = ["TLT", "GLD", "DBC", "UUP"]
    s = avg_mom(me_px(c4 + ["BIL"]), (1, 3, 6, 12))
    def f(d):
        if d not in s.index or s.loc[d].isna().any():
            return None
        w = dict.fromkeys(c4 + ["SPY"], 0.0)
        for t, x in zip(s.loc[d, c4].sort_values(ascending=False).index, (0.4, 0.3, 0.2, 0.1)):
            w["SPY" if s.at[d, t] < s.at[d, "BIL"] else t] += x
        return w
    return run("r364-defense-first", on_month_ends(SPY_IDX, f), "2025-07-20", frequency="月频")


def r596():
    v = panel(["VIXM"])["VIXM"].dropna(); s = wilder(v, 6)
    hit = (s.shift(1) < 80) & (s >= 80)
    w = pd.DataFrame({"SPY": 1.0, "VIXM": hit.astype(float)})
    return run("r596-quantpedia-vixm-rsi-overlay", w, "2026-12-16", frequency="日频", signals=int(hit.sum()))


def r608(rid="r608-spy-bear-regime-short"):
    c = panel(["SPY"])["SPY"]; m250, m5, s = c.rolling(250).mean(), c.rolling(5).mean(), wilder(c, 3)
    go = (c < m250 * 0.98) & (c > m5) & (s.shift(1) <= 70) & (s > 70)
    on, w = False, []
    for x in range(len(c)):
        if not on and go.iloc[x]:
            on = True
        elif on and (c.iloc[x] < m5.iloc[x] or c.iloc[x] > m250.iloc[x]):
            on = False
        w.append(-1.0 if on else 0.0)
    return run(rid, pd.DataFrame({"SPY": w}, index=c.index), "2026-03-15", frequency="日频")


def r792():
    return r608("r792-spy-bear-regime-short")


def r618():
    ts = ["SPY", "EWA", "EWC", "EWG", "EWH", "EWJ", "EWS", "EWU"]
    p = panel(ts)
    def f(d):
        if d.month not in (6, 12) or d < pd.Timestamp("2005-12-01"):
            return None
        i = p.index.get_loc(d)
        return dict.fromkeys((p.iloc[i] / p.iloc[i - 126] - 1).nlargest(4).index, 0.25)
    return run("r618-lazy-man-country-momentum", on_month_ends(SPY_IDX, f), "2025-10-31", frequency="月频")


def r635():
    p = panel(["SPY", "GLD", "TLT"]); s = sum(p / p.shift(n) - 1 for n in (63, 126, 252)) / 3
    def f(d):
        if d < pd.Timestamp("2005-12-01") or s.loc[d].isna().any():
            return None
        t = s.loc[d].idxmax()
        return {t if s.at[d, t] > 0 else "SHY": 1.0}
    return run("r635-spy-gld-tlt-momentum-rotation", on_month_ends(SPY_IDX, f), "2026-11-27", frequency="月频", cash_like=["SHY"])


def r681():
    seven = ["SPY", "EFA", "EEM", "VNQ", "IEF", "DBC", "GLD"]
    p = panel(seven + ["TIP", "TLT", "UUP"]); me = p.loc[month_ends(p.index)]
    rows = {}
    for d in p.index[(p.index.weekday == 4) & (p.index >= pd.Timestamp("2007-03-01"))]:
        h = me.loc[:d]                                    # 只有走完的月份：动量和均值都用月末价，只有「今天的 TIP」是当天的
        g = h["TIP"]; b = g.iloc[-1]
        w13 = 12 * (b / g.iloc[-2] - 1) + 4 * (b / g.iloc[-4] - 1) + 2 * (b / g.iloc[-7] - 1) + (b / g.iloc[-13] - 1)
        if p.at[d, "TIP"] > g.iloc[-12:].mean() and w13 > 0:
            s = (h[seven].iloc[-1] / h[seven].iloc[-13] - 1).dropna()
            rows[d] = dict.fromkeys(s.nlargest(4).index, 0.25)
        else:
            rows[d] = {"TLT" if p.at[d, "SPY"] > p["SPY"].loc[:d].iloc[-10:].mean() else "UUP": 1.0}
    return run("r681-kh002-tip-gate-rotation", pd.DataFrame(rows).T.fillna(0.0), "2026-12-19", frequency="周频")


def r834():
    ts = ["SPY", "QQQ", "IWM", "EFA", "EEM", "EWJ", "EWG", "EWU", "FXI", "TLT", "IEF", "TIP", "LQD"]
    p = panel(ts).loc["2004-12-01":]; r = p.pct_change(fill_method=None)
    ev = []
    for t in ts:
        x = np.column_stack([(r[t].rolling(n).sum() / (np.sqrt(n) * r[t].rolling(n).std())).values for n in (21, 126, 252)])
        for i in range(1, len(p)):
            for j in range(3):
                a, b = x[i - 1, j], x[i, j]
                if np.isnan(a) or np.isnan(b):
                    continue
                if a < 3 <= b:
                    ev.append((i, t, -1)); break
                if a > -3 >= b:
                    ev.append((i, t, 1)); break
    w = pd.DataFrame(0.0, index=p.index, columns=ts); live, day = {}, {}
    for i, t, s in sorted(ev):
        if p.index[i] < pd.Timestamp(bt.START):
            continue
        live = {k: e for k, e in live.items() if e >= i}
        if t in live or len(live) >= 6 or day.get(i, 0) >= 3:
            continue
        day[i] = day.get(i, 0) + 1; e = min(i + 21, len(p) - 1); live[t] = e
        w.iloc[i:e + 1, ts.index(t)] += 0.10 * s
    return run("r834-extreme-tsmom-reversal", w, "2026-11-11", frequency="日频", events=len(ev))


def r835():
    p = panel(["SPY", "TLT", "GLD"]).loc["2004-12-01":]; w = pd.DataFrame(0.0, index=p.index, columns=p.columns)
    for t in p:
        hi, lo, on = p[t].shift(1).rolling(75).max(), p[t].shift(1).rolling(25).min(), False
        for i in range(len(p)):
            x = p[t].iloc[i]
            if on and x < lo.iloc[i]:
                on = False
            elif not on and x > hi.iloc[i]:
                on = True
            w.iat[i, w.columns.get_loc(t)] = on / 3
    return run("r835-qs-donchian-75-25-rescue", w, "2026-12-22", frequency="日频", ours=True)


def r883(rid="r883-tv-etf-rotation-momentum-volatility", filt=False):
    u = ["SPY", "QQQ", "EFA", "EEM"]; p = panel(u); r = p.pct_change(fill_method=None); ma = p["SPY"].rolling(200).mean()
    def f(d):
        i = p.index.get_loc(d)
        if d < pd.Timestamp("2005-12-01"):
            return None
        s = sum(p.iloc[i] / p.iloc[i - n] - 1 for n in (21, 63, 126, 252)) / 4 / (r.iloc[i - 251:i + 1].std() * np.sqrt(252))
        return {"SPY" if filt and p["SPY"].iloc[i] < ma.iloc[i] else s.idxmax(): 1.0}
    return run(rid, on_month_ends(SPY_IDX, f), "2026-12-23", frequency="月频")


def r883b():
    return r883("r883b-tv-etf-rotation-momentum-volatility-200dma", True)


ALL = "r18 r681 r834 r297 r5 r17 r58 r193 r195 r203 r214 r233 r295b r364 r596 r608 r618 r635 r792 r835 r883 r883b".split()


def one(n):
    try:
        globals()[n](); return None
    except Exception as e:                      # 一条坏了别的照跑，最后一起报
        import traceback; traceback.print_exc(); return "%s: %r" % (n, e)


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(bt.fetch, ETFS))
    bt.rf(SPY_IDX)
    with ProcessPoolExecutor(4) as ex:
        bad = [x for x in ex.map(one, sys.argv[1:] or ALL) if x]
    print("坏了：", bad) if bad else print("全部跑完")
    sys.exit(bool(bad))
