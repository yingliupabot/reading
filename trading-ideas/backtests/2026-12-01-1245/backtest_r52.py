"""2026-12-01 第二轮：r52/r52b 议员首次买入（机会型交易，Cohen-Malloy-Pomorski 2012 的议员版）。规则见 PRE_REGISTER.md 追加三。
股票池映射与持仓簿照抄本目录 backtest_r49_r50.py。用法：python backtest_r52.py DATA -> results_<id>.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

START, END = "2016-01-04", "2026-11-25"
panel = lib.load_panel()
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()
ret = panel.loc["2014-06-01":].pct_change(fill_method=None)
dates = ret.index
spy = ret["SPY"]

mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["base"] = mem.ticker.str.replace(r"-\d{6}$", "", regex=True)
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
ren = pd.read_csv(os.path.join(D, "sp", "renames.csv")); ren = dict(zip(ren.old, ren.new))
by_base = {k: g[["ticker", "start", "end"]].values for k, g in mem.groupby("base")}

def norm(t):
    return str(t).strip().upper().replace(".", "-").replace("/", "-")

def label(t, d):
    t = norm(t)
    for cand in (t, ren.get(t)):
        if cand is None or cand not in by_base:
            continue
        for lab, s, e in by_base[cand]:
            if s <= d < e and lab in ret.columns:
                return lab
    return None

R = ret.fillna(0.0); cols = {c: i for i, c in enumerate(R.columns)}; RV = R.values

def book(sel, H=21):
    sel = sel.drop_duplicates(["label", "entry_i"])
    cnt = np.zeros_like(RV)
    for lab, ei in zip(sel.label, sel.entry_i):
        cnt[ei + 1:min(ei + 1 + H, len(dates)), cols[lab]] += 1
    held = (cnt > 0).astype(float); n = held.sum(1, keepdims=True)
    return np.divide(held, n, out=np.zeros_like(held), where=n > 0), len(sel)

ev = []
for ch, f in [("house", "house_ptr_transactions.csv"), ("senate", "senate_ptr_transactions.csv")]:
    d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
    d = d[d.transaction_type.isin(["P", "S"]) & (~d.option.astype(bool)) & d.ticker.notna()]
    d = d[d.asset_type.isna() | d.asset_type.isin(["ST", "CS"])].copy()
    d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
    d["transaction_date"] = pd.to_datetime(d.transaction_date, errors="coerce")
    d["lag"] = (d.filing_date - d.transaction_date).dt.days
    d = d[(d.lag >= 0) & (d.lag <= 365)]
    d["chamber"] = ch
    ev.append(d)
ev = pd.concat(ev, ignore_index=True)
ev["tk"] = ev.ticker.map(norm)
first_filing = ev.groupby("filer_name").filing_date.min()
# 同一议员同一 ticker 的最早申报日（任意方向）；"首次买入" = 本笔申报日就是这个最早日（同日多笔都算首次）
first_touch = ev.groupby(["filer_name", "tk"]).filing_date.transform("min")
buys = ev[(ev.transaction_type == "P") & (ev.filing_date == first_touch) &
          (ev.filing_date >= ev.filer_name.map(first_filing) + pd.Timedelta(days=365))].copy()
n_first = len(buys)
pos = dates.searchsorted(buys.filing_date.values, side="right")
buys = buys[pos < len(dates)].copy(); buys["entry_i"] = pos[pos < len(dates)]; buys["entry"] = dates[buys.entry_i]
buys = buys[(buys.entry >= pd.Timestamp(START) - pd.Timedelta(days=40)) & (buys.entry <= pd.Timestamp(END))]
buys["label"] = [label(t, d) for t, d in zip(buys.ticker, buys.entry)]
buys = buys[buys.label.notna()]
all_buys = int((ev.transaction_type == "P").sum())
print("all buys", all_buys, "first-time buys", n_first, "in window & S&P", len(buys), buys.chamber.value_counts().to_dict())
idx = ret.loc[START:END].index
W, legs = book(buys)
for k, hedge in [("r52-congress-first-time-buys", False), ("r52b-congress-first-time-buys-hedged", True)]:
    gross = (W * RV).sum(1)
    Wf = W
    if hedge:
        inv = W.sum(1)
        gross = gross - inv * RV[:, cols["SPY"]]
        Wf = np.concatenate([W, -inv[:, None]], 1)
    turn = np.abs(np.diff(Wf, axis=0, prepend=0)).sum(1)
    gross = pd.Series(gross, index=dates); r = gross - COST * pd.Series(turn, index=dates)
    rr = r.loc[idx]
    sample = f"{idx[0]:%Y-%m}->{idx[-1]:%Y-%m}"
    rep = lib.report(k, rr, rr, 252, spy_close, spy.loc[idx], legs, sample)
    bm = lib.bear_mask(spy_close); nb = idx.difference(bm[bm].index)
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(rr.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
    f_ = rep["full"]
    cat = {"sample": sample, "sharpe": lib.fmt(f_["strat_sharpe"]), "baseline_sharpe": lib.fmt(f_["spy_sharpe"]),
           "strategy": f"{f_['strat_cum']*100:+.2f}%", "baseline": f"{f_['spy_cum']*100:+.2f}%",
           "excess_pp": round((f_["strat_cum"] - f_["spy_cum"]) * 100, 2), "max_dd": f"{f_['strat_maxdd']*100:.2f}%",
           "trades": int(legs)}
    u = buys.drop_duplicates(["label", "entry_i"])
    extra = {"gross_no_cost_sharpe": lib.fmt(lib.sharpe(gross.loc[idx], 252)), "gross_no_cost_cum": lib.fmt(lib.cumret(gross.loc[idx]), 4),
             "invested_days_pct": round(float((W.sum(1) > 0)[dates.isin(idx)].mean() * 100), 1),
             "members": int(u.filer_name.nunique()), "top5_member_share": round(float(u.filer_name.value_counts(normalize=True).head(5).sum()), 3),
             "screen_dates": [str(idx[0].date()), str(idx[int(len(idx) * 0.8) - 1].date())],
             "holdout_dates": [str(idx[int(len(idx) * 0.8)].date()), str(idx[-1].date())]}
    out = {"catalog_result": cat, "report": rep, "extra": extra,
           "meta": {"all_buys": all_buys, "first_time_buys": int(n_first), "in_window_sp500": int(len(buys)), "window": [START, END]}}
    json.dump(out, open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(cat, ensure_ascii=False))
    print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear", "non_bear")}))
    print("   ", json.dumps(extra, ensure_ascii=False))
