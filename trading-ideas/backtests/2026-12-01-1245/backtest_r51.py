"""2026-12-01 第二轮：r51/r51b 国会净买入行业轮动（9 个老 SPDR 行业 ETF）。规则见 PRE_REGISTER.md 追加二。
用法：python backtest_r51.py DATA  -> results_<id>.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

START, END = "2015-01-02", "2026-11-25"
ETF = {"Materials": "XLB", "Energy": "XLE", "Financials": "XLF", "Industrials": "XLI", "Information Technology": "XLK",
       "Consumer Staples": "XLP", "Utilities": "XLU", "Health Care": "XLV", "Consumer Discretionary": "XLY"}
panel = lib.load_panel()
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()
etfs = sorted(ETF.values())
px = panel[etfs + ["SPY"]].loc["2014-06-01":END]
ret = px.pct_change(fill_method=None)
dates = ret.index

con = pd.read_csv(os.path.join(D, "constituents.csv"))
sec = {str(s).upper().replace(".", "-"): ETF.get(g) for s, g in zip(con.Symbol, con["GICS Sector"])}

ev = []
for f in ["house_ptr_transactions.csv", "senate_ptr_transactions.csv"]:
    d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
    d = d[d.transaction_type.isin(["P", "S"]) & (~d.option.astype(bool)) & d.ticker.notna()]
    d = d[d.asset_type.isna() | d.asset_type.isin(["ST", "CS"])].copy()
    d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
    d["transaction_date"] = pd.to_datetime(d.transaction_date, errors="coerce")
    d["lag"] = (d.filing_date - d.transaction_date).dt.days
    d = d[(d.lag >= 0) & (d.lag <= 365) & (d.filing_date >= pd.Timestamp(START))]
    ev.append(d)
ev = pd.concat(ev, ignore_index=True)
n_ev = len(ev)
ev["etf"] = [sec.get(str(t).strip().upper().replace(".", "-").replace("/", "-")) for t in ev.ticker]
ev = ev[ev.etf.notna()].copy()
pos = dates.searchsorted(ev.filing_date.values, side="left")
ev = ev[pos < len(dates)].copy(); ev["d_i"] = pos[pos < len(dates)]
print("events", n_ev, "mapped to 9 sectors", len(ev), ev.etf.value_counts().to_dict())

Bm = pd.DataFrame(0.0, index=dates, columns=etfs); Sm = Bm.copy()
for (e, t), g in ev.groupby(["etf", "transaction_type"]):
    cnt = np.bincount(g.d_i.values, minlength=len(dates)).astype(float)
    (Bm if t == "P" else Sm)[e] += cnt
B63 = Bm.shift(1).rolling(63).sum(); S63 = Sm.shift(1).rolling(63).sum()
first_ok = dates[dates.searchsorted(pd.Timestamp(START)) + 63]
tot = B63 + S63
net = ((B63 - S63) / tot).where(tot >= 10, 0.0)
net[dates < first_ok] = np.nan
ix = ret.loc[first_ok:END].index[1:]
spy = ret["SPY"]

def topk(row, k, low):
    r = row.sort_index()                                   # 并列按代码字母序
    order = r.sort_values(ascending=low, kind="mergesort").index[:k]
    w = pd.Series(0.0, index=r.index); w[order] = 1.0 / k
    return w

for k, low in [("r51-congress-sector-netbuy-top3", False), ("r51b-congress-sector-netbuy-bottom3", True)]:
    W = net.loc[first_ok:END].apply(lambda row: topk(row, 3, low), axis=1)
    Wt = W.shift(1).reindex(ix).fillna(0.0)               # t 的信号 -> t+1 持仓
    gross = (Wt * ret.loc[ix, etfs].fillna(0.0)).sum(1)
    turn = Wt.diff().abs().sum(1); turn.iloc[0] = Wt.iloc[0].abs().sum()
    r = gross - COST * turn
    entries = int(((Wt > 0) & (Wt.shift(1).fillna(0) == 0)).sum().sum())
    sample = f"{ix[0]:%Y-%m}->{ix[-1]:%Y-%m}"
    rep = lib.report(k, r, r, 252, spy_close, spy.loc[ix], entries, sample)
    bm = lib.bear_mask(spy_close); nb = ix.difference(bm[bm].index)
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
    f_ = rep["full"]
    cat = {"sample": sample, "sharpe": lib.fmt(f_["strat_sharpe"]), "baseline_sharpe": lib.fmt(f_["spy_sharpe"]),
           "strategy": f"{f_['strat_cum']*100:+.2f}%", "baseline": f"{f_['spy_cum']*100:+.2f}%",
           "excess_pp": round((f_["strat_cum"] - f_["spy_cum"]) * 100, 2), "max_dd": f"{f_['strat_maxdd']*100:.2f}%",
           "trades": entries}
    ew = ret.loc[ix, etfs].fillna(0.0).mean(1)
    extra = {"gross_no_cost_sharpe": lib.fmt(lib.sharpe(gross, 252)), "gross_no_cost_cum": lib.fmt(lib.cumret(gross), 4),
             "equal_weight_9_sectors_sharpe": lib.fmt(lib.sharpe(ew, 252)), "annual_turnover": lib.fmt(turn.sum() / (len(ix) / 252), 2),
             "avg_weight_by_etf": {e: lib.fmt(Wt[e].mean()) for e in etfs},
             "screen_dates": [str(ix[0].date()), str(ix[int(len(ix) * 0.8) - 1].date())],
             "holdout_dates": [str(ix[int(len(ix) * 0.8)].date()), str(ix[-1].date())]}
    out = {"catalog_result": cat, "report": rep, "extra": extra,
           "meta": {"events": int(n_ev), "mapped": int(len(ev)), "window": [str(ix[0].date()), END]}}
    json.dump(out, open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(cat, ensure_ascii=False))
    print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear", "non_bear")}))
    print("   ", json.dumps(extra, ensure_ascii=False))
