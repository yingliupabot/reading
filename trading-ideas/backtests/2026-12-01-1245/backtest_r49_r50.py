"""2026-12-01 第二轮：r49/r49b（议员迟报交易反向）与 r50（期权到期周效应，SPY）。规则见 PRE_REGISTER.md 追加段。
共用函数从本目录 backtest_congress2.py 的同名逻辑照抄（为了让两个脚本各自独立可跑）。
用法：python backtest_r49_r50.py DATA  -> results_<id>.json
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
panel = lib.load_panel()
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()
ret_all = panel.pct_change(fill_method=None)
ret = ret_all.loc["2014-06-01":]
dates = ret.index
spy_all = ret_all["SPY"]

mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["base"] = mem.ticker.str.replace(r"-\d{6}$", "", regex=True)
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
ren = pd.read_csv(os.path.join(D, "sp", "renames.csv"))
ren = dict(zip(ren.old, ren.new))
by_base = {k: g[["ticker", "start", "end"]].values for k, g in mem.groupby("base")}

def label(t, d):
    t = str(t).strip().upper().replace(".", "-").replace("/", "-")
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

def to_catalog(rep, trades):
    f = rep["full"]
    return {"sample": rep["window"], "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
            "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
            "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%",
            "trades": int(trades)}

def finish(k, r, gross, ix, legs, extra, meta):
    r = r.loc[ix]; spy = spy_all.loc[ix]
    sample = f"{ix[0]:%Y-%m}->{ix[-1]:%Y-%m}"
    rep = lib.report(k, r, r, 252, spy_close, spy, legs, sample)
    bm = lib.bear_mask(spy_close); nb = ix.difference(bm[bm].index)
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
    extra.update({"gross_no_cost_sharpe": lib.fmt(lib.sharpe(gross.loc[ix], 252)), "gross_no_cost_cum": lib.fmt(lib.cumret(gross.loc[ix]), 4),
                  "screen_dates": [str(ix[0].date()), str(ix[int(len(ix) * 0.8) - 1].date())],
                  "holdout_dates": [str(ix[int(len(ix) * 0.8)].date()), str(ix[-1].date())]})
    out = {"catalog_result": to_catalog(rep, legs), "report": rep, "extra": extra, "meta": meta}
    json.dump(out, open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(out["catalog_result"], ensure_ascii=False))
    print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear", "non_bear")}))
    print("   ", json.dumps(extra, ensure_ascii=False))

# ================= r49 / r49b：迟报反向 =================
ev = []
for ch, f in [("house", "house_ptr_transactions.csv"), ("senate", "senate_ptr_transactions.csv")]:
    d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
    d = d[d.transaction_type.isin(["P", "S"]) & (~d.option.astype(bool)) & d.ticker.notna()]
    d = d[d.asset_type.isna() | d.asset_type.isin(["ST", "CS"])].copy()
    d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
    d["transaction_date"] = pd.to_datetime(d.transaction_date, errors="coerce")
    d["lag"] = (d.filing_date - d.transaction_date).dt.days
    d = d[(d.lag > 45) & (d.lag <= 365)]
    d["chamber"] = ch
    ev.append(d)
ev = pd.concat(ev, ignore_index=True)
pos = dates.searchsorted(ev.filing_date.values, side="right")
ev = ev[pos < len(dates)].copy(); pos = pos[pos < len(dates)]
ev["entry_i"] = pos; ev["entry"] = dates[pos]
ev = ev[(ev.entry >= pd.Timestamp(START) - pd.Timedelta(days=40)) & (ev.entry <= pd.Timestamp(END))]
n_late = len(ev)
ev["label"] = [label(t, d) for t, d in zip(ev.ticker, ev.entry)]
ev = ev[ev.label.notna()]
print("late events in window", n_late, "mapped", len(ev), ev.groupby(["chamber", "transaction_type"]).size().to_dict())
idx = ret.loc[START:END].index
Wl, nl = book(ev[ev.transaction_type == "S"])      # 迟报卖出 -> 做多
Ws, ns = book(ev[ev.transaction_type == "P"])      # 迟报买入 -> 做空
for k, W, legs in [("r49-congress-late-filing-fade", Wl - Ws, nl + ns), ("r49b-congress-late-sells-long", Wl, nl)]:
    gross = pd.Series((W * RV).sum(1), index=dates)
    turn = np.abs(np.diff(W, axis=0, prepend=0)).sum(1)
    r = gross - COST * pd.Series(turn, index=dates)
    extra = {"trades_long": nl, "trades_short": ns if k.startswith("r49-") else 0,
             "invested_days_pct": round(float((np.abs(W).sum(1) > 0)[dates.isin(idx)].mean() * 100), 1),
             "members": int(ev.filer_name.nunique()),
             "top5_member_share": round(float(ev.drop_duplicates(["label", "entry_i"]).filer_name.value_counts(normalize=True).head(5).sum()), 3)}
    finish(k, r, gross, idx, legs, extra, {"late_events_in_window": int(n_late), "mapped": int(len(ev)), "window": [START, END]})

# ================= r50：期权到期周 =================
ix50 = spy_all.loc["2006-01-03":END].index
td = pd.Series(ix50, index=ix50)
opex = []
for (y, m), g in td.groupby([td.index.year, td.index.month]):
    first = pd.Timestamp(y, m, 1)
    fri = first + pd.Timedelta(days=(4 - first.weekday()) % 7) + pd.Timedelta(weeks=2)   # 第三个星期五
    ok = g[g <= fri]
    if len(ok) == 0:
        continue
    opex.append(ok.iloc[-1])                         # 休市则取之前最近一个交易日
opex = pd.DatetimeIndex(opex)
hold = pd.Series(0.0, index=ix50)
entries = 0
for o in opex:
    mon = o - pd.Timedelta(days=o.weekday())
    days = ix50[(ix50 >= mon) & (ix50 <= o)]
    if len(days):
        hold.loc[days] = 1.0                          # 这些交易日的收益计入（前一交易日收盘进场）
        entries += 1
spy50 = spy_all.loc[ix50].fillna(0.0)
w = hold
turn = w.diff().abs().fillna(w.iloc[0])
gross = w * spy50
r = gross - COST * turn
ix50r = ix50[1:]
finish("r50-opex-week-spy", r, gross, ix50r, entries,
       {"invested_days_pct": round(float(w.loc[ix50r].mean() * 100), 1), "opex_count": int(len(opex)),
        "first_opex": str(opex[0].date()), "last_opex": str(opex[opex <= pd.Timestamp(END)][-1].date())},
       {"window": [str(ix50r[0].date()), END]})
