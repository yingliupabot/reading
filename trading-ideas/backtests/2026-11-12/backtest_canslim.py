"""r16-canslim: O'Neil CANSLIM growth screen (monthly, measurable subset only).
Pre-registered in PRE_REGISTER.md. Monthly screen at month-end (point-in-time
quarterly data: only filings with `filed` <= screen month-end are visible):
  C: latest quarterly EPS YoY >= 25% (frame-filtered quarterly EPS, filed date)
  A: 3y EPS CAGR (TTM now vs TTM 12 quarters ago) >= 25% and ROE >= 17%
     (ROE = TTM net income / latest equity)
  revenue YoY >= 25%
  L: 12m return cross-sectional percentile >= 80 (IBD RS proxy)
  N: close >= 0.85 x 52-week high
  M: new buys only when SPY close > 200d MA
Top 15 by RS, equal weight among selected. Sell: monthly rebalance drops names
failing the screen; daily 7.5% hard stop (close < buy x 0.925 -> sell at close);
20% profit-take: sell half at close when close >= buy x 1.20 (once per position).
Execution: month-end signal, next trading day close. Cash earns 0%.
"""
import pandas as pd, numpy as np, json, sys, pickle
sys.path.insert(0, ".")
from lib import report

with open("canslim_quarterly.pkl", "rb") as f:
    Q = pickle.load(f)
# convert filed-date strings to Timestamps once (screen_at filters on them often)
for t in Q:
    for c in ["filed_eps", "filed_rev", "filed_ni", "filed_eq"]:
        Q[t][c] = pd.to_datetime(Q[t][c])
panel = pd.read_pickle("panel_close.pkl")
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
cal = spy_px.index
panel = panel.reindex(cal)

me = panel.resample("M").last()
spy_me = spy_px.resample("M").last()
spy_ma200 = spy_px.rolling(200, min_periods=200).mean()
high52 = panel.rolling(252, min_periods=252).max()
ret12 = me / me.shift(12) - 1

def latest_asof(df, col, filed_col, m):
    """Latest value of col whose filed date <= month-end m (m is a Timestamp)."""
    sub = df[df[filed_col].notna()]
    if sub.empty:
        return None, None
    mask = pd.to_datetime(sub[filed_col]) <= m
    sub = sub[mask]
    if sub.empty:
        return None, None
    row = sub.iloc[-1]
    return row[col], sub.index[-1]

def screen_at(m):
    """Return list of (ticker, rs_pct) passing all filters at month-end m."""
    # 12m returns cross-section
    r12 = ret12.loc[m].dropna()
    passing = []
    for t in Q:
        df = Q[t]
        if t not in me.columns or pd.isna(me.loc[m, t]):
            continue
        # EPS YoY (latest quarter vs 4 quarters ago, point-in-time)
        eps_now, q_now = latest_asof(df, "eps", "filed_eps", m)
        if eps_now is None or q_now is None:
            continue
        # quarterly EPS series as of m (all quarters with filed <= m)
        sub = df[df["filed_eps"] <= m]
        eps_s = sub["eps"].dropna()
        if len(eps_s) < 17:
            continue
        eps_yoy = eps_s.iloc[-1] / eps_s.iloc[-5] - 1 if eps_s.iloc[-5] > 0 else np.nan
        if not (eps_yoy >= 0.25):
            continue
        rev_s = sub["rev"].dropna()
        if len(rev_s) < 5:
            continue
        rev_yoy = rev_s.iloc[-1] / rev_s.iloc[-5] - 1 if rev_s.iloc[-5] > 0 else np.nan
        if not (rev_yoy >= 0.25):
            continue
        ttm = eps_s.iloc[-4:].sum()
        ttm3y = eps_s.iloc[-16:-12].sum()
        if ttm3y <= 0:
            continue
        cagr = (ttm / ttm3y) ** (1 / 3) - 1
        if not (cagr >= 0.25):
            continue
        ni_s = sub["ni"].dropna()
        eq_now, _ = latest_asof(df, "eq", "filed_eq", m)
        if len(ni_s) < 4 or eq_now is None or eq_now <= 0:
            continue
        roe = ni_s.iloc[-4:].sum() / eq_now
        if not (roe >= 0.17):
            continue
        # price filters (52w high read at the last trading day <= month-end)
        if t not in r12.index:
            continue
        rs = float((r12 <= r12[t]).mean() * 100)
        if rs < 80:
            continue
        px = me.loc[m, t]
        li = cal.searchsorted(m, side="right") - 1
        if px < 0.85 * high52.iloc[li][t]:
            continue
        passing.append((t, rs))
    passing.sort(key=lambda x: -x[1])
    return passing

months = me.index
decisions = [m for m in months if m >= pd.Timestamp("2009-01-31") and m <= pd.Timestamp("2026-10-31")]
# attach each month-end screen to the last trading day of that month
dec_idx = {}
for m in decisions:
    li = cal.searchsorted(m, side="right") - 1
    dec_idx[li] = m
screens = {}
for m in decisions:
    screens[m] = screen_at(m)
    if m.month == 12:
        print(m.date(), "passing:", len(screens[m]))
n_pass = [len(v) for v in screens.values()]
print("passing per screen: min", min(n_pass), "median", int(np.median(n_pass)), "max", max(n_pass))

# --- daily portfolio simulation ---
def next_td(d):
    i = cal.searchsorted(d, side="right")
    return cal[min(i, len(cal) - 1)]

pos = {}   # ticker -> [shares, buy_price, took_half]
cash = 1.0
trades = 0
acct_val = np.full(len(cal), np.nan)
pending = {}  # exec day idx -> list of (kind, ticker, weight_target or None)
for i in range(len(cal)):
    # apply pending trades at today's close
    if i in pending:
        for (kind, t, w) in pending[i]:
            if kind == "sell":
                if t in pos:
                    sh, bp, th = pos.pop(t)
                    cash += sh * panel.iloc[i][t] * (1 - 0.0005)
                    trades += 1
            elif kind == "buy":
                # w = target dollars
                px = panel.iloc[i][t]
                if np.isnan(px) or cash < w * 1.0005:
                    continue
                sh = w / px
                cash -= w * 1.0005
                pos[t] = [sh, px, False]
                trades += 1
        del pending[i]
    # daily stop / profit-take checks (close-based)
    for t in list(pos.keys()):
        px = panel.iloc[i][t]
        if np.isnan(px):
            continue
        sh, bp, th = pos[t]
        if px < bp * 0.925:
            cash += sh * px * (1 - 0.0005)
            del pos[t]
            trades += 1
        elif (not th) and px >= bp * 1.20:
            half = sh / 2
            cash += half * px * (1 - 0.0005)
            pos[t] = [sh - half, bp, True]
            trades += 1
    # month-end screen -> schedule trades for next trading day close
    if i in dec_idx:
        m = dec_idx[i]
        top15 = [t for t, _ in screens[m][:15]]
        gate_open = bool(spy_px.iloc[i] > spy_ma200.iloc[i])
        ei = min(i + 1, len(cal) - 1)
        acts = []
        held = set(pos.keys())
        # sells: held names not in top15
        for t in held - set(top15):
            acts.append(("sell", t, None))
        # buys: top15 names not held, if gate open; equal weight among selected
        if gate_open:
            acct = cash + sum(sh * panel.iloc[i][t] for t, (sh, _, _) in pos.items())
            n_sel = len(top15)
            for t in top15:
                if t not in held:
                    acts.append(("buy", t, acct / n_sel))
        if acts:
            pending[ei] = acts
    # end-of-day account value
    acct_val[i] = cash + sum(sh * panel.iloc[i][t] for t, (sh, _, _) in pos.items())

acct_s = pd.Series(acct_val, index=cal)
strat_daily = acct_s.pct_change(fill_method=None).dropna()
first_pos = int(np.argmax(acct_val != 1.0))
strat_daily = strat_daily.iloc[first_pos:]
print("trades:", trades, "| strat daily n:", len(strat_daily),
      strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = (1 + strat_daily).resample("M").prod() - 1
spy_m = (1 + spy_px.pct_change(fill_method=None).reindex(strat_daily.index).fillna(0.0)).resample("M").prod() - 1
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r16-canslim", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2009-02->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_canslim.json", "w"), indent=2, ensure_ascii=False)
