"""Batch4: VEQTOR/RiskControl/80-20/Smash/VolBreak/Expansion/RSRS/28. PRE_REGISTER_batch4.md.
Run PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:/tmp/akprobe"""
import json, os, urllib.request
import numpy as np, pandas as pd
from common_bt import *

END = pd.Timestamp("2026-11-30")

def fetch_ohlc(ticker):
    path = os.path.join(WORK, "ohlc_%s.csv" % ticker.replace("^", ""))
    if not os.path.exists(path):
        u = ("https://query1.finance.yahoo.com/v8/finance/chart/%s"
             "?period1=1104537600&period2=1798761600&interval=1d&events=div,splits" % ticker)
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        d = json.load(urllib.request.urlopen(req, timeout=40))
        r = d["chart"]["result"][0]; q = r["indicators"]["quote"][0]
        adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
        df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"],
                           "close": q["close"], "adj": adj},
                          index=pd.to_datetime(r["timestamp"], unit="s").normalize())
        df = df[~df.index.duplicated()].dropna()
        f = df.adj / df.close
        for c in ["open", "high", "low", "close"]:
            df[c] = df[c] * f
        df.to_csv(path)
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    print(ticker, len(df), df.index[0].date(), df.index[-1].date())
    return df

def gate_daily(eid, strat_by_cost, spy_close, meta, turnover=0.0, has_short=False):
    strat = strat_by_cost[5].loc[:END].dropna()
    spy = spy_close.reindex(strat.index, method="ffill").pct_change()
    if spy.isna().any():  # first CN day: use prior SPY close
        spy.iloc[0] = 0.0
    assert spy.notna().all(), eid
    bear = bear_mask_daily(spy_close, strat.index)
    out = run_gate(strat, spy, freq="D", self_financing=False,
                   turnover_per_year=turnover / (len(strat)/252),
                   strat_by_cost={10: strat_by_cost[10].reindex(strat.index),
                                  20: strat_by_cost[20].reindex(strat.index)},
                   has_short=has_short, bear=bear)
    meta.update({"n_days": len(strat)})
    print(eid, out["tier"], "t=%.2f ho_t=%.2f trades=%s" % (
        out["full"]["t_gate"], out["holdout"]["t_gate"], meta.get("trades_legs")))
    write_results("results_%s.json" % eid.split("-")[0], out, meta)
    return out

def weights_gate(eid, panel, weights, meta):
    outs, legs, turn = {}, 0, 0.0
    for bps in (5, 10, 20):
        s, turn, legs = strat_daily(panel, weights, cost_bps=bps)
        outs[bps] = s
    meta["trades_legs"] = int(legs)
    return gate_daily(eid, outs, panel["SPY"], meta, turnover=turn,
                      has_short=bool((weights < -1e-9).any().any()))

def event_gate(eid, pnl_by_cost, spy_close, meta, turnover):
    # pnl: daily trade pnl on full capital; add RF cash return
    outs = {}
    for bps, pnl in pnl_by_cost.items():
        rf = rf_series(pnl.index)
        outs[bps] = pnl + rf
    return gate_daily(eid, outs, spy_close, meta, turnover=turnover,
                      has_short=True)

def main():
    spy = fetch_ohlc("SPY"); qqq = fetch_ohlc("QQQ"); iwm = fetch_ohlc("IWM")
    dia = fetch_ohlc("DIA"); vix = fetch_ohlc("^VIX"); vixy = fetch_ohlc("VIXY")
    panel = pd.DataFrame({"SPY": spy.adj, "QQQ": qqq.adj, "VIXY": vixy.adj})
    summary = {}

    # r331 VEQTOR
    idx = panel.dropna().index
    logr = np.log(spy.adj).diff()
    rv = np.sqrt(252/22 * (logr**2).rolling(22).sum())
    v = vix.adj.reindex(spy.index).ffill()
    divt = np.where(v.rolling(5).mean() >= v.rolling(20).mean(), 1, -1)
    divt = pd.Series(divt, index=spy.index)
    ivt = pd.Series(0, index=spy.index)
    ivt[divt.rolling(10).sum() == 10] = 1; ivt[divt.rolling(10).sum() == -10] = -1
    table = [(0.10, [2.5, 2.5, 10]), (0.20, [2.5, 10, 15]), (0.35, [10, 15, 25]),
             (0.45, [15, 25, 40]), (9, [25, 40, 40])]
    ret5 = spy.adj.pct_change(5)
    w = pd.DataFrame(0.0, index=idx, columns=["SPY", "VIXY", "CASH"])
    for d in idx:
        if d < pd.Timestamp("2011-02-01") or pd.isna(rv.get(d)) or ret5.get(d, 0) <= -0.02:
            w.loc[d] = [0, 0, 1]; continue
        row = [x for cap, x in table if rv[d] < cap][0]
        vol_w = row[int(ivt[d]) + 1] / 100.0
        w.loc[d] = [1 - vol_w, vol_w, 0]
    w = w.loc["2011-02-01":END]
    summary["r331"] = weights_gate("r331-sp500-dynamic-veqtor", panel, w,
        {"id": "r331-sp500-dynamic-veqtor", "source": "S&P DJI VEQTOR methodology"})["tier"]

    # r332 Risk Control 40
    lr = np.log(qqq.adj).diff().dropna()
    def ewvol(hl, W):
        x = np.arange(W); wt = 0.5 ** (x / hl)
        var = (lr**2).rolling(W).apply(
            lambda a: np.sum(wt * a[::-1]) / (wt.sum() - (wt**2).sum()/wt.sum()), raw=True)
        return np.sqrt(252 * var)
    vol = pd.concat([ewvol(6.5, 45), ewvol(10, 70)], axis=1).min(axis=1).dropna()
    target = (0.40 / vol).round(2).clip(0, 4)
    er, cur = {}, 0.0
    for d, t in target.items():
        cur = float(np.clip(t, cur - 0.20, cur + 0.20)); er[d] = cur
    w = pd.DataFrame({"QQQ": pd.Series(er)})
    w["CASH"] = 1 - w.QQQ
    w = w.loc["2006-06-01":END]
    summary["r332"] = weights_gate("r332-nasdaq-risk-control-40", panel, w,
        {"id": "r332-nasdaq-risk-control-40", "source": "Nasdaq Risk Control 40 methodology"})["tier"]

    # Event strategies on SPY
    o, h, l, c = spy.open, spy.high, spy.low, spy.close
    rng = h - l
    def blank():
        return {bps: pd.Series(0.0, index=spy.index) for bps in (5, 10, 20)}
    # r333 80-20
    pnl, trades = blank(), 0
    pos_o = (o - l) / rng; pos_c = (c - l) / rng
    setup_bear = (pos_o >= 0.8) & (pos_c <= 0.2) & (rng >= rng.shift(1).rolling(10).mean())
    setup_bull = (pos_o <= 0.2) & (pos_c >= 0.8) & (rng >= rng.shift(1).rolling(10).mean())
    for i in range(11, len(spy) - 1):
        if spy.index[i+1] > END: break
        if setup_bear.iloc[i] and l.iloc[i+1] < l.iloc[i] and h.iloc[i+1] >= l.iloc[i]:
            trades += 1; r = c.iloc[i+1] / l.iloc[i] - 1
            for bps in pnl: pnl[bps].iloc[i+1] += r - 2*bps/10000
        elif setup_bull.iloc[i] and h.iloc[i+1] > h.iloc[i] and l.iloc[i+1] <= h.iloc[i]:
            trades += 1; r = -(c.iloc[i+1] / h.iloc[i] - 1)
            for bps in pnl: pnl[bps].iloc[i+1] += r - 2*bps/10000
    for bps in pnl: pnl[bps] = pnl[bps].loc["2006-02-01":END]
    summary["r333"] = event_gate("r333-raschke-80-20-spy", pnl, spy.adj,
        {"id": "r333-raschke-80-20-spy", "trades_legs": trades*2, "entries": trades},
        turnover=trades*2)["tier"]
    # r334 Smash Day
    pnl, trades = blank(), 0
    for i in range(1, len(spy) - 1):
        if spy.index[i+1] > END: break
        if c.iloc[i] < l.iloc[i-1] and h.iloc[i+1] > h.iloc[i]:
            trades += 1; r = c.iloc[i+1] / h.iloc[i] - 1
            for bps in pnl: pnl[bps].iloc[i+1] += r - 2*bps/10000
        elif c.iloc[i] > h.iloc[i-1] and l.iloc[i+1] < l.iloc[i]:
            trades += 1; r = -(c.iloc[i+1] / l.iloc[i] - 1)
            for bps in pnl: pnl[bps].iloc[i+1] += r - 2*bps/10000
    for bps in pnl: pnl[bps] = pnl[bps].loc["2006-02-01":END]
    summary["r334"] = event_gate("r334-williams-smash-day-spy", pnl, spy.adj,
        {"id": "r334-williams-smash-day-spy", "trades_legs": trades*2, "entries": trades},
        turnover=trades*2)["tier"]
    # r335 Vol Breakout (exit next open; pnl booked exit day approx)
    pnl, trades = blank(), 0
    for i in range(1, len(spy) - 1):
        if spy.index[i] > END: break
        stop = o.iloc[i] + 0.5 * rng.iloc[i-1]
        if h.iloc[i] >= stop:
            trades += 1; r = o.iloc[i+1] / stop - 1
            for bps in pnl: pnl[bps].iloc[i+1] += r - 2*bps/10000
    for bps in pnl: pnl[bps] = pnl[bps].loc["2006-02-01":END]
    summary["r335"] = event_gate("r335-williams-vol-breakout-spy", pnl, spy.adj,
        {"id": "r335-williams-vol-breakout-spy", "trades_legs": trades*2, "entries": trades},
        turnover=trades*2)["tier"]
    # r336 Expansion basket
    pnl, trades = blank(), 0
    for df in (spy, qqq, iwm, dia):
        oo, hh, ll, cc = df.open, df.high, df.low, df.close; rr = hh - ll
        hi42 = cc == cc.rolling(42).max(); lo42 = cc == cc.rolling(42).min()
        expand = rr >= rr.shift(1).rolling(9).max()
        for i in range(42, len(df) - 3):
            if df.index[i+1] > END: break
            if hi42.iloc[i] and expand.iloc[i] and hh.iloc[i+1] >= hh.iloc[i] + 0.15:
                entry = hh.iloc[i] + 0.15; mid = (hh.iloc[i] + ll.iloc[i]) / 2
                if ll.iloc[i+1] <= mid: exit_p, xi = mid, i+1
                elif ll.iloc[i+2] <= mid: exit_p, xi = mid, i+2
                else: exit_p, xi = cc.iloc[i+2], i+2
                trades += 1; r = 0.25 * (exit_p / entry - 1)
                for bps in pnl: pnl[bps].loc[df.index[xi]] += r - 0.25*2*bps/10000
            elif lo42.iloc[i] and expand.iloc[i] and ll.iloc[i+1] <= ll.iloc[i] - 0.15:
                entry = ll.iloc[i] - 0.15; mid = (hh.iloc[i] + ll.iloc[i]) / 2
                if hh.iloc[i+1] >= mid: exit_p, xi = mid, i+1
                elif hh.iloc[i+2] >= mid: exit_p, xi = mid, i+2
                else: exit_p, xi = cc.iloc[i+2], i+2
                trades += 1; r = -0.25 * (exit_p / entry - 1)
                for bps in pnl: pnl[bps].loc[df.index[xi]] += r - 0.25*2*bps/10000
    for bps in pnl: pnl[bps] = pnl[bps].loc["2006-03-01":END]
    summary["r336"] = event_gate("r336-cooper-expansion-breakout", pnl, spy.adj,
        {"id": "r336-cooper-expansion-breakout", "trades_legs": trades*2, "entries": trades},
        turnover=trades*2*0.25)["tier"]

    # r286/r287 akshare
    import akshare as ak
    def cn(symbol):
        df = ak.index_zh_daily_sina(symbol=symbol)
        df["date"] = pd.to_datetime(df["date"]); df = df.set_index("date").sort_index()
        print(symbol, len(df), df.index[0].date(), df.index[-1].date())
        return df
    csi300, csi500 = cn("sh000300"), cn("sh000905")
    cn_panel = pd.DataFrame({"CSI300": csi300.close, "CSI500": csi500.close,
                             "SPY": spy.adj})
    # RSRS
    hh, ll = csi500.high, csi500.low
    beta = pd.Series(index=csi500.index, dtype=float)
    for i in range(18, len(csi500)):
        x, y = ll.iloc[i-18:i].values, hh.iloc[i-18:i].values
        beta.iloc[i] = np.polyfit(x, y, 1)[0]
    z = (beta - beta.rolling(600).mean()) / beta.rolling(600).std()
    state, rows, switches = 0, {}, 0
    for d, zv in z.dropna().items():
        if d > END: break
        new = 1 if zv > 0.7 else (0 if zv < -0.7 else state)
        if new != state: switches += 1; state = new
        rows[d] = state
    w = pd.DataFrame({"CSI500": pd.Series(rows)}); w["CASH"] = 1 - w.CSI500
    outs, legs, turn = {}, 0, 0.0
    for bps in (5, 10, 20):
        s, turn, legs = strat_daily(cn_panel, w, cost_bps=bps); outs[bps] = s
    summary["r286"] = gate_daily("r286-rsrs-csi500-timing", outs, spy.adj,
        {"id": "r286-rsrs-csi500-timing", "trades_legs": int(legs),
         "switches": switches, "source": "akshare sina CSI500"}, turnover=turn)["tier"]
    # 二八 weekly
    px = cn_panel[["CSI300", "CSI500"]].dropna()
    mom = px.pct_change(20)
    week_ends = px.resample("W-FRI").last().index
    rows = {}
    for d in week_ends:
        td = px.index[px.index <= d]
        if len(td) == 0: continue
        td = td[-1]
        if td < pd.Timestamp("2006-02-01") or td > END or mom.loc[td].isna().any(): continue
        pick = mom.loc[td].idxmax()
        rows[td] = pick
    w = pd.DataFrame(0.0, index=list(rows.keys()), columns=["CSI300", "CSI500", "CASH"])
    for d, pick in rows.items(): w.loc[d, pick] = 1.0
    outs = {}
    for bps in (5, 10, 20):
        s, turn, legs = strat_daily(cn_panel, w, cost_bps=bps); outs[bps] = s
    summary["r287"] = gate_daily("r287-cn-28-rotation", outs, spy.adj,
        {"id": "r287-cn-28-rotation", "trades_legs": int(legs),
         "source": "akshare sina CSI300/500"}, turnover=turn)["tier"]

    json.dump(summary, open("batch4_summary.json", "w"), indent=1)
    from collections import Counter; print(Counter(summary.values()), summary)

if __name__ == "__main__":
    main()
