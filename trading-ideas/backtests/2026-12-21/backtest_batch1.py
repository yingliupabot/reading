"""Batch1 backlog r757/r761-r766/r768. See PRE_REGISTER_batch1.md (frozen 2026-12-21)."""
import json, os
import numpy as np, pandas as pd
import common_bt as cb, yahoo_fetch as yf

HERE = os.path.dirname(os.path.abspath(__file__))
END = "2026-12-19"

def panel(tickers, start="2002-01-01"):
    cols = {}
    for t in tickers:
        df = yf.fetch(t, start=start)
        cols[t] = df["Close"]
    p = pd.DataFrame(cols).sort_index()
    return p[p.index < END]

def ohlc(ticker, start="2002-01-01"):
    df = yf.fetch(ticker, start=start)
    return df[df.index < END]

def simulate(panel_close, decisions, borrow=True, deviation=None):
    """decisions: dict date->target weight Series (decision close, applied next day).
    Weights drift between rebalances. Cash = 1-sum(w): earns rf if >0, pays rf if <0.
    deviation: (targets_dict_by_date...) not used here; see r763 custom.
    Returns dict bps->daily Series, turnover_total, legs."""
    idx = panel_close.index
    dret = panel_close.pct_change()
    rf = cb.rf_series(idx)
    out = {b: pd.Series(0.0, index=idx) for b in (5, 10, 20)}
    active = pd.Series(0.0, index=panel_close.columns)
    pending = None  # (effective_date, weights)
    dec_dates = sorted(decisions)
    turnover = 0.0; legs = 0
    started = False
    for i, d in enumerate(idx):
        if pending is not None and d >= pending[0]:
            w = pending[1].reindex(panel_close.columns).fillna(0.0)
            dw = (w - active).abs()
            turnover += dw.sum(); legs += int((dw > 1e-9).sum())
            for b in out:
                out[b].loc[d] -= dw.sum() * b / 10000.0
            active = w; pending = None; started = True
        if started:
            r = dret.loc[d].fillna(0.0)
            cash = 1.0 - active.sum()
            base = float((active * r).sum()) + cash * rf.loc[d]
            if borrow:
                base += float(active[active < 0].sum()) * (0.005 / 252.0)
            for b in out:
                out[b].loc[d] += base
            # drift
            grown = active * (1 + r)
            tot = grown.sum() + cash * (1 + rf.loc[d])
            if tot > 0:
                active = grown / tot
        if d in decisions:
            nxt = idx[i + 1] if i + 1 < len(idx) else None
            if nxt is not None:
                pending = (nxt, decisions[d])
    first = min(decisions)
    for b in out:
        out[b] = out[b][out[b].index > first]
    return out, turnover, legs

def finish(rid, strat_by_bps, spy_daily, freq, meta, legs, turnover_total, years,
           bear_close=None, has_short=False):
    if freq == "M":
        strat = {b: cb.to_monthly(s) for b, s in strat_by_bps.items()}
        spy = cb.to_monthly(spy_daily)
        idx = strat[5].index.intersection(spy.index)
        strat = {b: s.loc[idx] for b, s in strat.items()}; spy = spy.loc[idx]
        bear = cb.bear_mask_monthly(bear_close, list(idx))
    else:
        strat = strat_by_bps; spy = spy_daily
        idx = strat[5].index.intersection(spy.index)
        strat = {b: s.loc[idx] for b, s in strat.items()}; spy = spy.loc[idx]
        bear = cb.bear_mask_daily(bear_close, idx)
    tpy = turnover_total / years
    out = cb.run_gate(strat[5], spy, freq=freq,
                      strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=tpy, bear=bear, has_short=has_short)
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(legs); out["turnover_per_year"] = float(tpy)
    out["cash_convention"] = "CASH=max(0,1-long) for long/short; leveraged cash<0 pays rf (r763)"
    print("\n===", rid, "legs", legs, "turnover/yr %.2f" % tpy, "n", len(idx))
    cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out

SPY = ohlc("SPY")["Close"]
spy_d = SPY.pct_change().dropna()

def month_end_dates(idx, months=None):
    s = pd.Series(idx, index=idx)
    me = s.groupby([idx.year, idx.month]).last()
    dates = [pd.Timestamp(d) for d in me.values]
    if months:
        dates = [d for d in dates if d.month in months]
    return dates

# ---------- r762 MSCI adaptive ----------
def r762():
    ticks = ["USMV", "HDV", "QUAL", "MTUM", "VLUE", "RSP"]
    p = panel(ticks + ["SPY"], start="2013-01-01").dropna(subset=ticks)
    dec = {}
    for d in month_end_dates(p.index, months={1, 4, 7, 10}):
        hist = p.loc[:d, ticks]
        if len(hist) < 64: continue
        ret63 = hist.iloc[-1] / hist.iloc[-64] - 1
        vol = hist.pct_change().iloc[-63:].std()
        score = ret63 / vol
        ranks = score.rank()  # 1 lowest .. 6 highest
        dec[d] = ranks / 21.0
    strat, to, legs = simulate(p[ticks], dec)
    meta = {"id": "r762-msci-adaptive-momentum-signal", "freq": "D (quarterly decisions)",
            "note": "rank/21 weights, ETF proxies USMV/HDV/QUAL/MTUM/VLUE/RSP"}
    return finish("r762", strat, spy_d, "D", meta, legs, to, len(strat[5]) / 252,
                  bear_close=SPY)

# ---------- r763 90/60 ----------
def r763():
    ticks = ["SPY", "SHY", "IEI", "IEF", "TLT"]
    p = panel(ticks, start="2006-01-01").dropna()
    target = pd.Series({"SPY": .90, "SHY": .15, "IEI": .15, "IEF": .15, "TLT": .15})
    # decisions: quarterly month-ends + deviation>5pp checked daily (decision that close)
    # First pass with quarterly only to get drift path is complex; do inline sim here.
    idx = p.index; dret = p.pct_change(); rf = cb.rf_series(idx)
    qdates = set(month_end_dates(idx, months={2, 5, 8, 11}))
    out = {b: pd.Series(0.0, index=idx) for b in (5, 10, 20)}
    active = pd.Series(0.0, index=ticks); pending = None
    turnover = 0.0; legs = 0; started = False; nreb = 0
    for i, d in enumerate(idx):
        if pending is not None and d >= pending:
            dw = (target - active).abs(); turnover += dw.sum()
            legs += int((dw > 1e-9).sum()); nreb += 1
            for b in out: out[b].loc[d] -= dw.sum() * b / 10000.0
            active = target.copy(); pending = None; started = True
        if started:
            r = dret.loc[d].fillna(0.0); cash = 1 - active.sum()
            base = float((active * r).sum()) + cash * rf.loc[d]
            for b in out: out[b].loc[d] += base
            grown = active * (1 + r); tot = grown.sum() + cash * (1 + rf.loc[d])
            active = grown / tot
            if pending is None and (d in qdates or (active - target).abs().max() > 0.05):
                if i + 1 < len(idx): pending = idx[i + 1]
        elif d in qdates and pending is None and i + 1 < len(idx):
            pending = idx[i + 1]
    first = min(qdates)
    strat = {b: s[s.index > first] for b, s in out.items()}
    # monthly eval from 2007-02
    strat = {b: s[s.index >= "2007-02-01"] for b, s in strat.items()}
    meta = {"id": "r763-wisdomtree-efficient-core-9060", "freq": "M",
            "note": "90 SPY +15x4 bond ladder, cash -50pct pays rf, quarterly+5ppdev, rebalances=%d" % nreb}
    return finish("r763", strat, spy_d, "M", meta, legs, turnover, 19.8, bear_close=SPY)

# ---------- r761 managed futures ----------
def r761():
    fut = ["CL=F","NG=F","RB=F","HO=F","ZS=F","ZC=F","ZW=F","GC=F","SI=F","HG=F",
           "LE=F","HE=F","KC=F","CT=F","SB=F","ZN=F","ZB=F"]
    fx = ["6A=F","6B=F","6C=F","6E=F","6J=F","6S=F"]  # CME FX futures, 2002+
    p = panel(fut + fx, start="2002-01-01")
    energy = {"CL=F","NG=F","RB=F","HO=F"}
    me = p.resample("M").last()
    mret = me.pct_change()
    dec = {}
    for d in me.index:
        if d < pd.Timestamp("2006-12-01"): continue
        hist = me.loc[:d]
        if len(hist) < 37: continue
        vol = mret.loc[:d].iloc[-36:].std()
        keep = vol.nsmallest(len(vol) - 3).index
        w = pd.Series(0.0, index=p.columns)
        for t in keep:
            signs = [np.sign(hist[t].iloc[-1] / hist[t].iloc[-1-k] - 1) for k in (3, 6, 12)]
            s = sum(signs)
            mag = 0.05 if abs(s) == 3 else 0.05 * 2 / 3
            wt = mag * (1 if s > 0 else -1)
            if t in energy and wt < 0: wt = 0.0
            w[t] = wt
        # redistribute energy-zeroed weight proportionally, cap gross 1.0
        gross = w.abs().sum()
        if gross > 0 and gross < 1.0:
            w = w * min(1.0 / gross, 1.25) if gross < 0.8 else w
        # map month-end decision to last trading day <= d
        td = p.index[p.index <= d]
        if len(td): dec[td[-1]] = w
    strat, to, legs = simulate(p, dec, borrow=False)
    strat = {b: s[s.index >= "2007-01-01"] for b, s in strat.items()}
    meta = {"id": "r761-wisdomtree-managed-futures-replica", "freq": "M",
            "note": "23 pool (cocoa dropped, Yahoo CC=F broken), drop 3 vol, 3/6/12 vote, energy long-only, futures no borrow"}
    return finish("r761", strat, spy_d, "M", meta, legs, to, 19.9, bear_close=SPY,
                  has_short=True)

# ---------- r764 Lizard ----------
def r764():
    ticks = ["XLK","XLF","XLE","XLV","XLI","XLP","XLU","XLY","XLB"]
    slot = 1/9
    dfs = {t: ohlc(t, start="2005-01-01") for t in ticks}
    idx = dfs["SPY"].index if "SPY" in dfs else SPY.index
    idx = SPY[(SPY.index >= "2006-01-01")].index
    rf = cb.rf_series(idx)
    pnl = {b: pd.Series(0.0, index=idx) for b in (5, 10, 20)}
    trades = 0; turnover = 0.0
    for t in ticks:
        df = dfs[t].reindex(idx)
        o, h, l, c = df["Open"], df["High"], df["Low"], df["Close"]
        rng = (h - l).replace(0, np.nan)
        top = (o - l) / rng >= 0.75
        topc = (c - l) / rng >= 0.75
        bot = (o - l) / rng <= 0.25
        botc = (c - l) / rng <= 0.25
        newlow = (l < l.shift(1).rolling(9).min())
        newhigh = (h > h.shift(1).rolling(9).max())
        long_setup = newlow & top & topc
        short_setup = newhigh & bot & botc
        for i in range(len(idx) - 1):
            d, nd = idx[i], idx[i+1]
            if long_setup.iloc[i] and h.iloc[i+1] > h.iloc[i] * 1.0015:
                fill = max(o.iloc[i+1], h.iloc[i] * 1.0015)
                r = slot * (c.iloc[i+1] / fill - 1); trades += 1; turnover += 2*slot
                for b in pnl: pnl[b].loc[nd] += r - 2*slot*b/10000
            elif short_setup.iloc[i] and l.iloc[i+1] < l.iloc[i] * 0.9985:
                fill = min(o.iloc[i+1], l.iloc[i] * 0.9985)
                r = slot * (1 - c.iloc[i+1] / fill); trades += 1; turnover += 2*slot
                for b in pnl: pnl[b].loc[nd] += r - 2*slot*b/10000 - slot*0.005/252
    # cash interest on idle: approximate full cash rf minus deployed slot-days handled roughly:
    # add rf * (1 - avg deployed) each day via deployed fraction reconstruction skipped;
    # conservative: add rf*(1-0.1) flat? Instead add rf on (1 - trades slot share that day)
    strat = {b: s + rf * 0.95 for b, s in pnl.items()}  # approx idle cash, disclosed
    meta = {"id": "r764-cooper-lizard-etf-basket", "freq": "D", "trades": trades,
            "note": "9 sector SPDR 1/9 slots, trigger 0.15%, exit same-day close, idle cash rf approx 95%"}
    return finish("r764", strat, spy_d, "D", meta, trades, turnover,
                  len(idx)/252, bear_close=SPY, has_short=True)

# ---------- r765 Alligator ----------
def smma(s, n):
    out = pd.Series(np.nan, index=s.index)
    vals = s.values; acc = np.nan
    for i, v in enumerate(vals):
        if np.isnan(v): continue
        acc = v if np.isnan(acc) else (acc * (n - 1) + v) / n
        out.iloc[i] = acc
    return out

def r765():
    ticks = ["XLK","XLF","XLE","XLV","XLI","XLP","XLU","XLY","XLB","SPY"]
    slot = 0.1
    idx = SPY[SPY.index >= "2006-01-01"].index
    rf = cb.rf_series(idx)
    pnl = {b: pd.Series(0.0, index=idx) for b in (5, 10, 20)}
    trades = 0; turnover = 0.0; deployed = pd.Series(0.0, index=idx)
    for t in ticks:
        df = ohlc(t, start="2005-01-01").reindex(idx)
        o, h, l, c = df["Open"], df["High"], df["Low"], df["Close"]
        med = (h + l) / 2
        teeth = smma(med, 8).shift(5)
        up_frac = pd.Series(np.nan, index=idx)   # confirmed at i, center i-2
        dn_frac = pd.Series(np.nan, index=idx)
        hv, lv = h.values, l.values
        for i in range(4, len(idx)):
            j = i - 2
            if hv[j] > hv[j-1] and hv[j] > hv[j-2] and hv[j] > hv[j+1] and hv[j] > hv[j+2]:
                up_frac.iloc[i] = hv[j]
            if lv[j] < lv[j-1] and lv[j] < lv[j-2] and lv[j] < lv[j+1] and lv[j] < lv[j+2]:
                dn_frac.iloc[i] = lv[j]
        pos = 0; buy_stop = sell_stop = None; entry = None
        for i in range(len(idx)):
            d = idx[i]
            # fills at today's range vs stops set before today
            if pos == 0:
                if buy_stop is not None and h.iloc[i] >= buy_stop:
                    fill = max(o.iloc[i], buy_stop); pos = 1; entry = fill
                    trades += 1; turnover += slot
                    r = slot * (c.iloc[i] / fill - 1)
                    for b in pnl: pnl[b].loc[d] += r - slot*b/10000
                    deployed.loc[d] += slot; buy_stop = sell_stop = None
                    continue
                if sell_stop is not None and l.iloc[i] <= sell_stop:
                    fill = min(o.iloc[i], sell_stop); pos = -1; entry = fill
                    trades += 1; turnover += slot
                    r = slot * (1 - c.iloc[i] / fill)
                    for b in pnl: pnl[b].loc[d] += r - slot*b/10000 - slot*0.005/252
                    deployed.loc[d] += slot; buy_stop = sell_stop = None
                    continue
            else:
                r = slot * pos * (c.iloc[i] / c.iloc[i-1] - 1)
                for b in pnl: pnl[b].loc[d] += r - (slot*0.005/252 if pos < 0 else 0)
                deployed.loc[d] += slot
                if (pos == 1 and c.iloc[i] < teeth.iloc[i]) or (pos == -1 and c.iloc[i] > teeth.iloc[i]):
                    pos = 0; trades += 1; turnover += slot
                    for b in pnl: pnl[b].loc[d] -= slot*b/10000
            # update stops at close
            if pos == 0:
                if not np.isnan(up_frac.iloc[i]) and up_frac.iloc[i] > teeth.iloc[i]:
                    buy_stop = up_frac.iloc[i] * 1.0001
                if not np.isnan(dn_frac.iloc[i]) and dn_frac.iloc[i] < teeth.iloc[i]:
                    sell_stop = dn_frac.iloc[i] * 0.9999
    strat = {b: s + rf * (1 - deployed.clip(upper=1)) for b, s in pnl.items()}
    meta = {"id": "r765-williams-alligator-fractals", "freq": "D", "trades": trades,
            "note": "10 slots, Teeth SMMA8 lag5, fractal stops, exit close cross Teeth"}
    return finish("r765", strat, spy_d, "D", meta, trades, turnover,
                  len(idx)/252, bear_close=SPY, has_short=True)

# ---------- CN helpers ----------
def spy_asof(dates):
    s = SPY.reindex(SPY.index.union(dates)).ffill().reindex(dates)
    return s.pct_change()

# ---------- r766 four ETF ----------
def r766():
    ticks = ["510180.SS", "159915.SZ", "513100.SS", "518880.SS"]
    p = panel(ticks, start="2013-01-01").dropna()
    logp = np.log(p)
    w = np.linspace(1, 2, 25); x = np.arange(25)
    xw = (w * x).sum() / w.sum()
    scores = pd.DataFrame(index=p.index, columns=ticks, dtype=float)
    for t in ticks:
        y = logp[t].values
        for i in range(24, len(p)):
            yy = y[i-24:i+1]; yw = (w * yy).sum() / w.sum()
            beta = (w * (x - xw) * (yy - yw)).sum() / (w * (x - xw)**2).sum()
            fit = yw + beta * (x - xw)
            ss_res = (w * (yy - fit)**2).sum(); ss_tot = (w * (yy - yw)**2).sum()
            r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0
            scores.iloc[i][t] = (np.exp(252 * beta) - 1) * r2
    dec = {}
    for d in p.index[24:]:
        s = scores.loc[d].dropna()
        s = s[(s > 0) & (s <= 5)]
        wts = pd.Series(0.0, index=ticks)
        if len(s): wts[s.idxmax()] = 1.0
        dec[d] = wts
    # count switches
    seq = [dec[d].idxmax() if dec[d].max() > 0 else "CASH" for d in sorted(dec)]
    switches = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    print("r766 switches", switches)
    strat, to, legs = simulate(p, dec)
    spy = spy_asof(strat[5].index)
    ok = spy.notna()
    strat = {b: s[ok] for b, s in strat.items()}; spy = spy[ok]
    meta = {"id": "r766-cn-four-etf-momentum-score", "freq": "D", "switches": switches,
            "note": "25d weighted slope*R2, score in (0,5], CNY cash earns USD rf (mismatch disclosed)"}
    return finish("r766", strat, spy, "D", meta, legs, to, len(strat[5])/252,
                  bear_close=SPY)

# ---------- r768 SSE volume ----------
def r768():
    df = ohlc("000001.SS", start="2005-01-01")
    df = df[df.index >= "2005-06-01"]
    c, v = df["Close"], df["Volume"]
    sig = (v > v.shift(1)) & (v.shift(1) > v.shift(2)) & (c > c.shift(1)) & (c.shift(1) > c.shift(2))
    idx = df.index[df.index >= "2006-01-01"]
    w = pd.Series(0.0, index=df.index)
    events = 0
    pos = np.where(sig.values)[0]
    for i in pos:
        if df.index[i] < pd.Timestamp("2006-01-01"): continue
        events += 1
        for k in range(1, 21):
            if i + k < len(df):
                w.iloc[i+k] = min(1.0, w.iloc[i+k] + 0.05)
    ret = c.pct_change()
    rf = cb.rf_series(df.index)
    dw = w.diff().abs().fillna(w.iloc[0] if len(w) else 0)
    strat = {}
    for b in (5, 10, 20):
        s = w.shift(0) * ret + (1 - w) * rf - dw * b / 10000
        # weight on day d was decided by signal up to d-1 (tranche starts d) -> use w as-is
        strat[b] = s.loc[idx].dropna()
    spy = spy_asof(strat[5].index); ok = spy.notna()
    strat = {b: s[ok] for b, s in strat.items()}; spy = spy[ok]
    turnover = float(dw.loc[idx].sum())
    meta = {"id": "r768-sse-volume-event-20d", "freq": "D", "events": events,
            "note": "5% tranches cap100%, SSE price index no div, USD rf on idle"}
    return finish("r768", strat, spy, "D", meta, events, turnover,
                  len(strat[5])/252, bear_close=SPY)

# ---------- r757 weak auction ----------
def r757():
    import requests
    cache = os.path.join(HERE, "_work", "treasury_auctions.json")
    if os.path.exists(cache):
        data = json.load(open(cache))
    else:
        url = ("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/"
               "accounting/od/auctions_query?format=json&page[size]=10000"
               "&filter=security_type:eq:Note,security_term:eq:10-Year"
               "&fields=auction_date,bid_to_cover_ratio,security_term")
        r = requests.get(url, timeout=60); r.raise_for_status()
        data = r.json()["data"]; json.dump(data, open(cache, "w"))
    au = pd.DataFrame(data)
    au["auction_date"] = pd.to_datetime(au["auction_date"])
    au["btc"] = pd.to_numeric(au["bid_to_cover_ratio"], errors="coerce")
    au = au.dropna().sort_values("auction_date")
    # reopenings create multiple 10Y auctions/month; keep all, trailing 12 auctions
    au["q25"] = au["btc"].shift(1).rolling(12).quantile(0.25)
    trig = au[(au["btc"] <= au["q25"]) & (au["auction_date"] >= "2006-01-01")]
    print("r757 auctions", len(au), au.auction_date.min(), au.auction_date.max(),
          "triggers", len(trig))
    ief = ohlc("IEF", start="2005-01-01")["Close"]
    idx = ief.index[ief.index >= "2006-01-01"]
    w = pd.Series(0.0, index=ief.index)
    for d in trig["auction_date"]:
        start = ief.index.searchsorted(d, side="right")
        for k in range(start, min(start + 5, len(ief))):
            w.iloc[k] = 1.0
    ret = ief.pct_change(); rf = cb.rf_series(ief.index)
    dw = w.diff().abs().fillna(0)
    strat = {b: (w * ret + (1 - w) * rf - dw * b / 10000).loc[idx].dropna()
             for b in (5, 10, 20)}
    meta = {"id": "r757-weak-treasury-auction-long-ief", "freq": "D",
            "triggers": int(len(trig)),
            "note": "10Y note auctions incl reopenings, btc<=trailing12 q25, long IEF 5d"}
    return finish("r757", strat, spy_d, "D", meta, int(len(trig)) * 2,
                  float(dw.loc[idx].sum()), len(strat[5])/252, bear_close=SPY)

if __name__ == "__main__":
    import sys
    todo = sys.argv[1:] or ["r762", "r763", "r761", "r764", "r765", "r766", "r768", "r757"]
    for name in todo:
        globals()[name]()
