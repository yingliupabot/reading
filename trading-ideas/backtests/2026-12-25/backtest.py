"""2026-12-25 batch r916-r928. Rules in PRE_REGISTER.md (frozen before run)."""
import json, os, traceback
import numpy as np, pandas as pd
import judge_bt, yahoo_fetch, gate
HERE = os.path.dirname(os.path.abspath(__file__))
SECTORS11 = ["XLK","XLY","XLE","XLI","XLV","XLB","XLU","XLP","XLF","XLRE","XLC"]

def ohlc(t):
    df = yahoo_fetch.fetch(t, start="2004-01-01")
    return df[df.index < judge_bt.END]

def closes(tickers):
    return pd.DataFrame({t: ohlc(t)["Close"] for t in tickers})

def run_maybe_ib(name, w, published, frequency, cash=()):
    res = judge_bt.run(name, w, published, frequency=frequency, cash_like_tickers=cash)
    if res["tier"]["short_line"]:
        costs = []
        for t in w.columns:
            df = ohlc(t)
            med = float(df[df.index >= "2006-01-01"]["Close"].median())
            costs.append(gate.ib_cost_bps(med, judge_bt.SPREADS.get(t, 20.0)))
        print(name, "short line -> ib costs", [round(c,2) for c in costs])
        res = judge_bt.run(name, w, published, frequency=frequency,
                           cash_like_tickers=cash, cost_override=costs,
                           extra={"ib_cost_rerun": True})
    return res

def state_weights(entry, exit_):
    """entry/exit boolean Series on same index; position after decision close."""
    pos = np.zeros(len(entry)); cur = 0.0
    e, x = entry.fillna(False).values, exit_.fillna(False).values
    for i in range(len(entry)):
        if cur == 0 and e[i]: cur = 1.0
        elif cur == 1 and x[i]: cur = 0.0
        pos[i] = cur
    return pd.Series(pos, index=entry.index)

def rsi(close, n=5):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1 + up/dn.replace(0, np.nan))

def atr(df, n=14):
    pc = df["Close"].shift(1)
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-pc).abs(),
                    (df["Low"]-pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()

def r916():
    c = ohlc("SPY")["Close"]
    down3 = (c < c.shift(1)) & (c.shift(1) < c.shift(2)) & (c.shift(2) < c.shift(3))
    w = pd.DataFrame({"SPY": down3.astype(float)})
    run_maybe_ib("r916-qs-three-down-closes", w, "2025-11-20", "日频")

def r917():
    df = ohlc("FXI")
    rng = df["High"] - df["Low"]
    ibs = (df["Close"] - df["Low"]) / rng.replace(0, np.nan)
    sig = (ibs <= 0.10) & (rng < 0.6 * atr(df))
    w = pd.DataFrame({"FXI": sig.astype(float)})
    run_maybe_ib("r917-qs-fxi-low-ibs-narrow", w, "2026-12-01", "日频")

def r918():
    c = ohlc("SPY")["Close"]; r = rsi(c)
    entry = (r < 30) & (r < r.shift(1)) & (r.shift(1) < r.shift(2)) & \
            (r.shift(2) < r.shift(3)) & (r.shift(3) < 60) & (c > c.rolling(200).mean())
    w = pd.DataFrame({"SPY": state_weights(entry, r > 50)})
    run_maybe_ib("r918-triple-rsi-spy", w, "2026-07-08", "日频")

def r919():
    df = ohlc("SPY")
    entry = df["Close"] < df["Low"].shift(1).rolling(5).min()
    exit_ = df["Close"] > df["High"].shift(1)
    w = pd.DataFrame({"SPY": state_weights(entry, exit_)})
    run_maybe_ib("r919-spy-five-day-low", w, "2026-11-14", "日频")

def r920():
    df = ohlc("SPY")
    rng = df["High"] - df["Low"]
    ibs = (df["Close"] - df["Low"]) / rng.replace(0, np.nan)
    band = df["High"].rolling(10).max() - rng.rolling(25).mean()
    entry = (df["Close"] < band) & (ibs < 0.3)
    exit_ = df["Close"] > df["High"].shift(1)
    w = pd.DataFrame({"SPY": state_weights(entry, exit_)})
    run_maybe_ib("r920-spy-volband-ibs", w, "2026-02-01", "日频")

def r921():
    tickers = ["SPY","GLD","TLT","DBC","VNQ","XLE","XLP","IYH"]
    cols = {}
    for t in tickers:
        df = ohlc(t)
        entry = df["Close"] >= df["High"].shift(1).rolling(252).max()
        exit_ = df["Close"] < df["Close"].rolling(200).mean()
        cols[t] = state_weights(entry, exit_) / len(tickers)
    w = pd.DataFrame(cols).fillna(0.0)
    run_maybe_ib("r921-setupalpha-52wh-breakout", w, "2026-12-02", "日频")

def raven(name, golden):
    c = closes(SECTORS11)
    rows = {}
    for d in judge_bt.month_ends(c.index):
        d = pd.Timestamp(d); row = {}
        for t in SECTORS11:
            s = c[t].loc[:d].dropna()
            if len(s) < 200: row[t] = 0.0; continue
            if golden:
                ok = s.rolling(50).mean().iloc[-1] > s.rolling(200).mean().iloc[-1]
            else:
                ok = s.iloc[-1] > s.rolling(200).mean().iloc[-1]
            row[t] = (1/11) if ok else 0.0
        rows[d] = row
    w = pd.DataFrame(rows).T.fillna(0.0)
    run_maybe_ib(name, w, "2026-12-10", "月频")

def r924():
    pool = ["SPY","QQQ","EFA","EEM","TLT","IEF","GLD","DBC"]
    tickers = pool + ["SHY"]
    c = closes(tickers)
    idx = c["SPY"].dropna().index
    c = c.reindex(idx)
    w = pd.DataFrame(0.0, index=idx, columns=tickers)
    # monthly sleeves decided at month-end
    score = sum(c[pool].pct_change(n) for n in (21,63,126,252)) / 4
    for d in judge_bt.month_ends(idx):
        d = pd.Timestamp(d)
        if d not in score.index or score.loc[d].isna().all(): continue
        top3 = score.loc[d].dropna().sort_values(ascending=False).head(3)
        for t, s in top3.items():
            w.loc[d, t if s > 0 else "SHY"] += 0.40/3
        roc63 = c[["SPY","TLT"]].pct_change(63).loc[d]
        if roc63.notna().all():
            w.loc[d, roc63.idxmax()] += 0.10
    # forward-fill monthly sleeves only on their columns is wrong for daily sleeves;
    # instead: monthly part held constant between month-ends
    monthly_cols = tickers[:]
    w_m = w.copy()
    w_m[w_m.sum(axis=1) == 0] = np.nan
    w_m = w_m.ffill().fillna(0.0)
    w = w_m
    for t in ("TLT","GLD"):
        trend = (c[t] > c[t].rolling(200).mean()).astype(float) * 0.075
        w[t] = w[t] + trend.reindex(idx).fillna(0.0)
    # month-end last-5-days sleeves
    s = pd.Series(idx, index=idx)
    last5 = s.groupby([idx.year, idx.month]).tail(5).index
    for t in ("TLT","IEF"):
        add = pd.Series(0.0, index=idx); add.loc[last5] = 0.20
        w[t] = w[t] + add
    run_maybe_ib("r924-photontest-classic-etf", w, "2026-12-18", "月频", cash=("SHY",))

def fred(s):
    df = pd.read_csv(os.path.join(HERE,"_work",f"fred_{s}.csv"), parse_dates=[0])
    return df.set_index(df.columns[0])[s].replace(".", np.nan).astype(float).dropna()

def r925():
    spy_m = ohlc("SPY")["Close"].resample("M").last()
    shy_m = ohlc("SHY")["Close"].resample("M").last()
    ret = spy_m.pct_change() - shy_m.pct_change()  # excess over T-bill proxy
    joe = (fred("JTSJOL").shift(2) / fred("CE16OV").shift(1) * 100)
    joe.index = joe.index + pd.offsets.MonthEnd(0)
    rows = {}
    dates = [d for d in spy_m.index if d >= pd.Timestamp("2006-01-01")]
    for d in dates:
        train = pd.DataFrame({"y": ret.shift(-1), "x": joe}).loc[:d].dropna()
        train = train[train.index < d]
        if len(train) < 60: continue
        x, y = train["x"].values, train["y"].values
        slope = np.cov(x, y, ddof=0)[0,1] / np.var(x)
        x_now = joe.asof(d)
        if pd.isna(x_now): continue
        if slope > 0:
            fc = y.mean()
        else:
            fc = y.mean() + slope * (x_now - x.mean())
        fc = max(fc, 0.0)
        var = ret.loc[:d].tail(60).var()
        wt = min(max(fc / (4 * var), 0.0), 1.5)
        rows[d] = {"SPY": wt, "BIL": max(0.0, 1-wt)}
    w = pd.DataFrame(rows).T.fillna(0.0)
    run_maybe_ib("r925-joe-timing-spy", w, "2021-01-01", "月频", cash=("BIL",))

def r926():
    c = ohlc("QQQ")["Close"]
    above = {}
    for n in (10, 250):
        ma = c.rolling(n).mean()
        state = np.zeros(len(c)); cur = 0
        cv, mv = c.values, ma.values
        for i in range(len(c)):
            if np.isnan(mv[i]): state[i] = 0; continue
            if cur == 0 and cv[i] > mv[i]*1.02: cur = 1
            elif cur == 1 and cv[i] < mv[i]*0.98: cur = 0
            state[i] = cur
        above[n] = pd.Series(state, index=c.index)
    cnt = above[10] + above[250]
    w = pd.DataFrame({"QLD": (cnt == 2).astype(float),
                      "QQQ": (cnt == 1).astype(float)}, index=c.index)
    run_maybe_ib("r926-investmquest-ma-rotation-qqq", w, "2026-11-13", "日频")

def buywrite(name, sym, own_t, published):
    idx_df = pd.read_csv(os.path.join(HERE,"_work",f"cboe_{sym}.csv"),
                         header=None, names=["date","level"])
    idx_df["date"]=pd.to_datetime(idx_df["date"], errors="coerce")
    idx_df = idx_df.dropna().set_index("date")["level"].astype(float).sort_index()
    c = closes([own_t, "QQQ", "SPY"])
    grid = c["SPY"].dropna().index
    grid = grid[(grid >= pd.Timestamp("2006-01-01")) & (grid < pd.Timestamp(judge_bt.END))]
    lvl = idx_df.reindex(grid, method="ffill")
    strat = lvl.pct_change().fillna(0.0)
    firsts = pd.Series(grid, index=grid).groupby([grid.year, grid.month]).first().values
    def with_cost(bps):
        s = strat.copy()
        s.loc[pd.DatetimeIndex(firsts)] -= bps/10000
        return s.values
    qqq = c["QQQ"].reindex(grid).pct_change().fillna(0.0).values
    spy = c["SPY"].reindex(grid).pct_change().fillna(0.0).values
    own = c[own_t].reindex(grid).pct_change().fillna(0.0).values
    rf, rf_src, rf_filled = judge_bt.rf_series(grid)
    months = len(firsts)
    out = gate.site_tier(with_cost(10), qqq, spy, own, rf.values,
                         [d.date() for d in grid], published,
                         market="美国ETF", frequency="月频", hold_days=21,
                         trades=months*2, fixed_names=False, top=own,
                         strat_2x=with_cost(20), cost_bps=10.0)
    res = {"id": name, "tier": out, "rf_source": rf_src, "rf_filled_days": rf_filled,
           "tickers": [own_t], "cost_bps": [10.0],
           "turnover_per_year_oneway": 12.0,
           "cum_qqq": round(float(c["QQQ"].reindex(grid).iloc[-1]/c["QQQ"].reindex(grid).iloc[0]-1),4),
           "cum_spy": round(float(c["SPY"].reindex(grid).iloc[-1]/c["SPY"].reindex(grid).iloc[0]-1),4)}
    with open(os.path.join(HERE, f"results_{name}.json"), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(name, out["grade"], "t=", out["t"], "post_t=", out["post_t"],
          "trades=", out["trades"], "|", out["why"])

if __name__ == "__main__":
    for fn in [r916, r917, r918, r919, r920, r921,
               lambda: raven("r922-raven-sector-above200", False),
               lambda: raven("r923-raven-sector-golden-cross", True),
               r924, r925, r926,
               lambda: buywrite("r927-cboe-bxr-buywrite", "BXR", "IWM", "2004-06-18"),
               lambda: buywrite("r928-cboe-bxn-buywrite", "BXN", "QQQ", "2005-09-01")]:
        try:
            fn()
        except Exception:
            traceback.print_exc()
