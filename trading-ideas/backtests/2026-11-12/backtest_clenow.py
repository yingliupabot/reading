"""r16-clenow: Clenow 'Stocks on the Move' regression momentum.
Pre-registered in PRE_REGISTER.md. Weekly (Wednesday close signal, Thursday
close execution). Score = exp(90d log-price regression slope x 252) - 1, times
R^2. Buy only when SPY close > 200d MA; filter out stocks below 100d MA or with
a >=15% overnight gap in the past 90d. Sell when a holding drops out of the top
20% of the ranking, below its 100d MA, or gaps >=15%. Sizing: shares = 0.1% of
account value / 20d ATR; ATR resize every other week. Cash earns 0% (book
convention, disclosed). Buys in score order until cash runs out (full-size
positions only; residual cash stays idle).
Simulation is event-driven: decisions computed at Wednesday close from the
current state; holdings/cash change only at Thursday close (execution day).
"""
import pandas as pd, numpy as np, json, sys, pickle
sys.path.insert(0, ".")
from lib import report

with open("panel_ohlcv.pkl", "rb") as f:
    raw = pickle.load(f)
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
cal = spy_px.index

tickers = sorted(raw.keys())
n, m = len(cal), len(tickers)
P = np.full((n, m), np.nan)
O = np.full((n, m), np.nan)
H = np.full((n, m), np.nan)
L = np.full((n, m), np.nan)
for j, t in enumerate(tickers):
    d = raw[t].copy()
    d.index = pd.to_datetime(d.index)
    fac = (d["Adj Close"] / d["Close"]).to_numpy()
    adj = pd.DataFrame({
        "P": d["Adj Close"].to_numpy(),
        "O": d["Open"].to_numpy() * fac,
        "H": d["High"].to_numpy() * fac,
        "L": d["Low"].to_numpy() * fac,
    }, index=d.index)
    adj = adj.reindex(cal)
    P[:, j] = adj["P"].to_numpy()
    O[:, j] = adj["O"].to_numpy()
    H[:, j] = adj["H"].to_numpy()
    L[:, j] = adj["L"].to_numpy()
P = pd.DataFrame(P, index=cal, columns=tickers).ffill().to_numpy()
O = pd.DataFrame(O, index=cal, columns=tickers).ffill().to_numpy()
H = pd.DataFrame(H, index=cal, columns=tickers).ffill().to_numpy()
L = pd.DataFrame(L, index=cal, columns=tickers).ffill().to_numpy()

logP = np.log(P)
prevC = np.vstack([np.full((1, m), np.nan), P[:-1]])
TR = np.maximum.reduce([H - L, np.abs(H - prevC), np.abs(L - prevC)])
TR = np.where(np.isnan(TR), np.nan, TR)
ma100 = pd.DataFrame(P, index=cal).rolling(100, min_periods=100).mean().to_numpy()
atr20 = pd.DataFrame(TR, index=cal).rolling(20, min_periods=20).mean().to_numpy()
gap = np.abs(O / prevC - 1.0)
gap90 = pd.DataFrame(gap, index=cal).rolling(90, min_periods=90).max().to_numpy()
spy_ma200 = spy_px.rolling(200, min_periods=200).mean()

weds = [d for d in cal if d.weekday() == 2]
weds = [d for d in weds if d >= pd.Timestamp("2006-05-31") and d <= pd.Timestamp("2026-11-04")]
print("wednesdays:", len(weds), weds[0].date(), "->", weds[-1].date())

tvec = np.arange(90, dtype=float)
tbar = tvec.mean()
tvar = ((tvec - tbar) ** 2).sum()

def scores_at(i):
    block = logP[i - 89:i + 1]
    ok = ~np.isnan(block).any(axis=0)
    y = block[:, ok]
    ybar = y.mean(axis=0)
    cov = ((tvec[:, None] - tbar) * (y - ybar)).sum(axis=0)
    slope = cov / tvar
    ystd = y.std(axis=0, ddof=0)
    tstd = tvec.std(ddof=0)
    corr = cov / (90 * tstd * ystd)
    r2 = np.where(np.isnan(corr), 0.0, corr ** 2)
    ann = np.exp(slope * 252) - 1
    sc = ann * r2
    out = np.full(m, np.nan)
    out[ok] = sc
    return out

cash = 1.0
shares = {}          # ticker idx -> shares (current, reflects executions so far)
trades = 0
pending = {}         # exec day index -> list of actions
pending_notion = {}  # exec day index -> traded notional (for cost)
acct_val = np.full(n, np.nan)
wed_idx = {cal.get_loc(w): wi for wi, w in enumerate(weds)}

for i in range(n):
    # --- apply executions due today ---
    if i in pending:
        for act in pending[i]:
            kind = act[0]
            if kind == "sell":
                j = act[1]
                if j in shares:
                    cash += shares[j] * P[i, j]
                    del shares[j]
                    trades += 1
            elif kind == "buy":
                j, tgt = act[1], act[2]
                cs = tgt * P[i, j]
                if cash >= cs:
                    cash -= cs
                    shares[j] = tgt
                    trades += 1
            elif kind == "resize":
                j, tgt = act[1], act[2]
                if j in shares:
                    diff = tgt - shares[j]
                    cs = diff * P[i, j]
                    if diff <= 0 or cash >= cs:
                        cash -= cs
                        shares[j] = tgt
                        trades += 1
        # cost: charged on total traded notional of today's executions
        notion = pending_notion.get(i, 0.0)
        if notion > 0:
            cash -= notion * 0.0005
        del pending[i]
        pending_notion.pop(i, None)
    # --- Wednesday decision ---
    if i in wed_idx:
        wi = wed_idx[i]
        sc = scores_at(i)
        valid = ~np.isnan(sc)
        order = np.argsort(-np.where(valid, sc, -np.inf))
        n_valid = int(valid.sum())
        top20_cut = int(np.ceil(0.20 * n_valid))
        top20 = set(order[:top20_cut].tolist())
        price = P[i]
        above100 = price > ma100[i]
        no_gap = gap90[i] < 0.15
        eligible = valid & above100 & no_gap
        gate_open = bool(spy_px.iloc[i] > spy_ma200.iloc[i])
        ei = min(i + 1, n - 1)
        acts = []
        notion = 0.0
        # sells (share counts fixed at decision; priced at execution)
        for j in list(shares.keys()):
            if (j not in top20) or (not above100[j]) or (not no_gap[j]) or (not valid[j]):
                acts.append(("sell", j, 0.0))
                notion += shares[j] * price[j]
        # ATR resize every other week
        if wi % 2 == 0:
            acct = cash + sum(shares[j] * price[j] for j in shares)
            for j in list(shares.keys()):
                if j in [a[1] for a in acts if a[0] == "sell"]:
                    continue
                if np.isnan(atr20[i, j]) or atr20[i, j] <= 0:
                    continue
                target = 0.001 * acct / atr20[i, j]
                diff = target - shares[j]
                if abs(diff) < 1e-9:
                    continue
                acts.append(("resize", j, target))
                notion += abs(diff) * price[j]
        # buys
        if gate_open:
            acct = cash + sum(shares[j] * price[j] for j in shares)
            cands = [j for j in order if eligible[j] and j not in shares and j in top20]
            for j in cands:
                if np.isnan(atr20[i, j]) or atr20[i, j] <= 0:
                    continue
                tgt = 0.001 * acct / atr20[i, j]
                cs = tgt * price[j]
                if cash < cs:
                    break
                # Queued in score order; at execution they are applied in order
                # and skipped if cash runs out (book: buy until cash runs out).
                acts.append(("buy", j, tgt))
                notion += cs
        if acts:
            pending[ei] = acts
            pending_notion[ei] = notion
    # --- end-of-day account value ---
    px_today = P[i]
    acct_val[i] = cash + sum(shares[j] * px_today[j] for j in shares)

acct_s = pd.Series(acct_val, index=cal)
strat_daily = acct_s.pct_change(fill_method=None).dropna()
# start the return series at the first execution day (before that the account is
# all cash and returns are identically zero; including them would drag the
# screen segment and shift the 80/20 split)
first_exec = cal[cal.get_loc(weds[0]) + 1]
strat_daily = strat_daily.loc[first_exec:]
print("trades:", trades, "| strat daily n:", len(strat_daily),
      strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_w = (1 + strat_daily).resample("W-WED").prod() - 1
spy_w = (1 + spy_px.pct_change(fill_method=None).reindex(strat_daily.index).fillna(0.0)).resample("W-WED").prod() - 1
common = strat_w.index.intersection(spy_w.index)
strat_w, spy_w = strat_w.loc[common], spy_w.loc[common]
print("weeks:", len(strat_w))

out = report("r16-clenow", strat_daily, strat_w, 52, spy_px, spy_w, trades,
             "2006-06->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_clenow.json", "w"), indent=2, ensure_ascii=False)
