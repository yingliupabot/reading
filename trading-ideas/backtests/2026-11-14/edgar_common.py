"""Shared helpers for r17 EDGAR annual strategies (magic-formula, piotroski,
shareholder-yield, asset-growth). See PRE_REGISTER.md for rules.
- annual_r17.pkl: {ticker: DataFrame indexed by fiscal year, columns per tag
  + filed (10-K filing date) + end (fiscal year end date)}.
- Prices: panel_close.pkl (S&P 500 current constituents; survivorship bias).
- Sectors: sp500_constituents.csv (Wikipedia, GICS).
- Rebalance: May first trading day / June last trading day; only fiscal years
  with filed date < rebalance date are used. Execution: next trading day
  close; holdings earn from the day after the execution day; cost on the
  execution day = sum |weight change| x 5bps.
"""
import pandas as pd, numpy as np, json, sys, pickle
sys.path.insert(0, ".")
from lib import report, monthly_returns

ANNUAL = pickle.load(open("annual_r17.pkl", "rb"))
PANEL = pd.read_pickle("panel_close.pkl").loc["2006-01-03":"2026-11-12"]
SPY_PX = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-11-12"]
PANEL = PANEL.reindex(SPY_PX.index)
DRET = PANEL.pct_change()
TDAYS = PANEL.index

# --- sector map (normalize Yahoo-style vs Wikipedia-style symbols) ---
_cons = pd.read_csv("sp500_constituents.csv")
def _norm(s):
    return str(s).replace(".", "-").replace("/", "-").upper()
SECTOR = {_norm(r.Symbol): r["GICS Sector"] for _, r in _cons.iterrows()}
UNMATCHED = sorted(set(_norm(t) for t in PANEL.columns) - set(SECTOR))
print(f"sector map: {len(SECTOR)} symbols; panel tickers unmatched: {len(UNMATCHED)} {UNMATCHED[:20]}")

def sector(t):
    return SECTOR.get(_norm(t))

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

def may_first_td(year):
    """First trading day of May in `year`."""
    m = TDAYS[(TDAYS.year == year) & (TDAYS.month == 5)]
    return m[0]

def june_last_td(year):
    m = TDAYS[(TDAYS.year == year) & (TDAYS.month == 6)]
    return m[-1]

def latest_fy(t, rdate):
    """Latest fiscal year whose 10-K was filed before rdate, or None."""
    df = ANNUAL.get(t)
    if df is None:
        return None
    filed = pd.to_datetime(df["filed"], errors="coerce")
    ok = df.index[filed < pd.Timestamp(rdate)]
    return int(ok.max()) if len(ok) else None

def price_before(t, rdate):
    """Last close strictly before rdate (None if unavailable)."""
    s = PANEL[t].dropna()
    s = s[s.index < pd.Timestamp(rdate)]
    return float(s.iloc[-1]) if len(s) else None

def mktcap(t, rdate, fy):
    """Market cap at rdate using latest annual shares for fiscal year fy.
    Falls back to weighted-average basic shares (flow tag, better coverage)
    when balance-sheet shares outstanding is missing that year."""
    df = ANNUAL.get(t)
    if df is None or fy not in df.index:
        return None
    sh = df.at[fy, "shares"]
    if pd.isna(sh) or sh <= 0:
        sh = df.at[fy, "shares_wa"] if "shares_wa" in df.columns else np.nan
    if pd.isna(sh) or sh <= 0:
        return None
    p = price_before(t, rdate)
    if p is None:
        return None
    return p * sh

def total_debt(t, fy):
    """Long-term debt + current debt for fiscal year fy (missing current -> 0).
    A ticker that NEVER reports long-term debt in any year is treated as
    debt-free (0); a gap in one year still excludes the ticker that year."""
    df = ANNUAL.get(t)
    if df is None or fy not in df.index:
        return None
    lt = df.at[fy, "ltdebt"]
    if pd.isna(lt):
        if df["ltdebt"].notna().sum() == 0:
            lt = 0.0
        else:
            return None
    dc = df.at[fy, "debtcur"]
    return float(lt) + (0.0 if pd.isna(dc) else float(dc))

def build_daily(holdings_list):
    """holdings_list: list of (rebalance_date, longs, shorts) where longs /
    shorts are equal-weight ticker lists (shorts empty for long-only).
    Capital $1: long-only 100% long; long-short $0.5 long / $0.5 short,
    daily return = (mean long ret - mean short ret)/2 (skipna means, r15
    convention). Cost on exec day = gross turnover (sum |weight change|,
    signed weights +0.5/n_long / -0.5/n_short for LS, 1/n for long-only)
    x 5bps. Legs = position entries (ticker enters a side it was not on).
    Returns (strat_daily Series, legs)."""
    strat_daily = pd.Series(index=TDAYS, dtype=float)
    cost_day = {}
    prev_w = {}
    legs = 0
    execs = [(next_td(TDAYS, rdate), longs, shorts) for rdate, longs, shorts in holdings_list]
    for i, (exec_day, longs, shorts) in enumerate(execs):
        w = {}
        if longs:
            wl = (0.5 if shorts else 1.0) / len(longs)
            for t in longs:
                w[t] = wl
        if shorts:
            ws = -0.5 / len(shorts)
            for t in shorts:
                w[t] = ws
        keys = set(prev_w) | set(w)
        for k in keys:
            if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
                legs += 1
        turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in keys)
        cost_day[exec_day] = turnover * 0.0005
        nxt_exec = execs[i + 1][0] if i + 1 < len(execs) else next_td(TDAYS, pd.Timestamp("2026-11-30"))
        days = TDAYS[(TDAYS > exec_day) & (TDAYS <= nxt_exec)]
        if days.empty or (not longs and not shorts):
            prev_w = w
            continue
        if shorts:
            lr = DRET.loc[days, longs].mean(axis=1, skipna=True)
            sr = DRET.loc[days, shorts].mean(axis=1, skipna=True)
            strat_daily.loc[days] = (lr - sr) / 2
        else:
            strat_daily.loc[days] = DRET.loc[days, longs].mean(axis=1, skipna=True)
        prev_w = w
    strat_daily = strat_daily.dropna()
    for d, c in cost_day.items():
        if d in strat_daily.index:
            strat_daily.loc[d] -= c
    return strat_daily, legs

def run_report(sid, strat_daily, legs, window_label):
    strat_m = monthly_returns(strat_daily)
    spy_m = monthly_returns(SPY_PX.pct_change().loc[strat_daily.index])
    common = strat_m.index.intersection(spy_m.index)
    strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
    print("months:", len(strat_m))
    out = report(sid, strat_daily, strat_m, 12, SPY_PX, spy_m, legs, window_label)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    json.dump(out, open(f"results_{sid.replace('r17-', '')}.json", "w"), indent=2, ensure_ascii=False)
    return out

def shares_at(t, fy):
    """Shares outstanding for fiscal year fy (balance-sheet shares, fallback
    to weighted-average basic shares)."""
    df = ANNUAL.get(t)
    if df is None or fy not in df.index:
        return None
    sh = df.at[fy, "shares"]
    if pd.isna(sh) or sh <= 0:
        sh = df.at[fy, "shares_wa"] if "shares_wa" in df.columns else np.nan
    return None if pd.isna(sh) or sh <= 0 else float(sh)
