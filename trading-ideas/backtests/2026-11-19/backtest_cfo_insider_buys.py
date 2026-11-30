"""r21-cfo-insider-buys: CFO open-market purchases, hold 90 calendar days.
Pre-registered in PRE_REGISTER.md §3g. Entry: close of first trading day
strictly after FILING_DATE. Exit: close of first trading day with date >=
entry + 90 calendar days. Equal weight across active signals; rebalance to
equal weights on every entry date; exits execute on their exact exit date
(cash idles until next entry). Cost 5bps one-way on traded notional.
Split is by SIGNAL filing date (first 80% signals = screen, last 20% =
holdout); each segment is run as its own equal-weight overlapping portfolio.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import sharpe, cumret, maxdd, bear_mask

PX = pd.read_csv("cfo_prices.csv", index_col=0, parse_dates=True).sort_index()
CAL = PX.index
SPY = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

sig = pd.read_csv("cfo_signals_cik.csv")
sig["FILING_DATE"] = pd.to_datetime(sig["FILING_DATE"])
sig = sig.sort_values("FILING_DATE").reset_index(drop=True)

def next_td(d):
    i = CAL.searchsorted(pd.Timestamp(d), side="right")
    return CAL[i] if i < len(CAL) else None

def first_td_on_or_after(d):
    i = CAL.searchsorted(pd.Timestamp(d), side="left")
    return CAL[i] if i < len(CAL) else None

# map signals to entry/exit
rows = []
for r in sig.itertuples():
    entry = next_td(r.FILING_DATE)
    if entry is None:
        continue
    exitd = first_td_on_or_after(entry + pd.Timedelta(days=90))
    if exitd is None:
        continue
    if r.Symbol not in PX.columns or pd.isna(PX.at[entry, r.Symbol]):
        continue
    rows.append({"ticker": r.Symbol, "filing": r.FILING_DATE,
                 "entry": entry, "exit": exitd})
S = pd.DataFrame(rows)
print("signals total:", len(sig), "tradeable:", len(S),
      "dropped:", len(sig) - len(S))
S.to_csv("cfo_tradeable.csv", index=False)

# NOTE: cost above is in dollars relative to a $1 start; portfolio value drifts
# from $1, so express cost as fraction of the day's pre-trade value instead.
# Re-run with cost tracked as a fraction of value at trade time.
def run_engine(sub):
    if len(sub) == 0:
        return pd.Series(0.0, index=CAL), {}
    entries, exits = {}, {}
    for i, r in enumerate(sub.itertuples()):
        entries.setdefault(r.entry, []).append(i)
        exits.setdefault(r.exit, []).append(i)
    shares, cash = {}, 1.0
    start, end = sub["entry"].min(), sub["exit"].max()
    days = CAL[(CAL >= start) & (CAL <= end)]
    ret = pd.Series(0.0, index=CAL)
    prev_v = 1.0
    for d in days:
        v = cash + sum(sh * PX.at[d, sub.iloc[i]["ticker"]]
                       for i, sh in shares.items()
                       if pd.notna(PX.at[d, sub.iloc[i]["ticker"]]))
        r = v / prev_v - 1 if prev_v else 0.0
        # exits at close
        if d in exits:
            for i in exits[d]:
                if i in shares:
                    p = PX.at[d, sub.iloc[i]["ticker"]]
                    if pd.notna(p):
                        cash += shares[i] * p
                        r -= 0.0005 * shares[i] * p / v
                    del shares[i]
        # entries: rebalance all active to equal $
        if d in entries:
            active = list(shares.keys()) + [i for i in entries[d] if i not in shares]
            cur = {}
            for i in active:
                p = PX.at[d, sub.iloc[i]["ticker"]]
                cur[i] = shares[i] * p if (i in shares and pd.notna(p)) else 0.0
            tot = cash + sum(cur.values())
            target = tot / len(active)
            turnover = sum(abs(target - cur[i]) for i in active)
            r -= 0.0005 * turnover / tot if tot else 0.0
            for i in active:
                p = PX.at[d, sub.iloc[i]["ticker"]]
                if pd.notna(p) and p > 0:
                    shares[i] = target / p
            cash = 0.0
        ret.at[d] = r
        # update prev_v to post-trade value
        prev_v = cash + sum(sh * PX.at[d, sub.iloc[i]["ticker"]]
                            for i, sh in shares.items()
                            if pd.notna(PX.at[d, sub.iloc[i]["ticker"]]))
    return ret, {}

full_ret, _ = run_engine(S)
n_screen = int(len(S) * 0.8)
screen_sig = S.iloc[:n_screen]
hold_sig = S.iloc[n_screen:]
print("screen signals:", len(screen_sig), "holdout signals:", len(hold_sig),
      "| cutoff filing:", S.iloc[n_screen - 1]["filing"].date())
screen_ret, _ = run_engine(screen_sig)
hold_ret, _ = run_engine(hold_sig)

spy_ret = SPY.pct_change()

def seg_report(name, sret, sspy):
    sret = sret[sret.index >= sret[sret != 0].first_valid_index()] if (sret != 0).any() else sret
    common = sret.index.intersection(sspy.index)
    return {"strat_sharpe": sharpe(sret.loc[common], 252),
            "spy_sharpe": sharpe(sspy.loc[common], 252),
            "n_days": len(common),
            "strat_cum": cumret(sret.loc[common]),
            "spy_cum": cumret(sspy.loc[common]),
            "strat_maxdd": maxdd(sret.loc[common]),
            "spy_maxdd": maxdd(sspy.loc[common])}

# trim each series to its active span (first non-zero to last non-zero)
def trim(s):
    nz = s[s != 0]
    return s.loc[nz.index.min():nz.index.max()] if len(nz) else s.iloc[:0]

full_t, screen_t, hold_t = trim(full_ret), trim(screen_ret), trim(hold_ret)
bm = bear_mask(SPY)
idx = full_t.index.intersection(bm[bm].index)
bear = {"n_days": int(len(idx)),
        "strat_sharpe": sharpe(full_t.loc[idx], 252),
        "spy_sharpe": sharpe(spy_ret.loc[idx], 252)}
bear["pass"] = bear["strat_sharpe"] is not None and bear["spy_sharpe"] is not None \
    and bear["strat_sharpe"] >= bear["spy_sharpe"]

sc = seg_report("screen", screen_t, spy_ret)
ho = seg_report("holdout", hold_t, spy_ret)
sc["gate"] = max(0.6, (sc["spy_sharpe"] or 0) + 0.5)
ho["gate"] = max(0.6, (ho["spy_sharpe"] or 0) + 0.5)
sc["pass"] = sc["strat_sharpe"] is not None and sc["strat_sharpe"] >= sc["gate"]
ho["pass"] = ho["strat_sharpe"] is not None and ho["strat_sharpe"] >= ho["gate"]
fu = seg_report("full", full_t, spy_ret)
out = {"id": "r21-cfo-insider-buys",
       "window": f"{S['filing'].min().date()}->{S['filing'].max().date()}",
       "legs": int(len(S)),
       "screen": sc, "holdout": ho, "bear": bear, "full": fu,
       "compliant": bool(sc["pass"] and ho["pass"] and bear["pass"] and len(S) >= 100),
       "blocked": bool(len(S) < 100)}
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_cfo_insider_buys.json", "w"), indent=2, ensure_ascii=False)
