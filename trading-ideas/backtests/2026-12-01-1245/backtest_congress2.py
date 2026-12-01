"""2026-12-01 第二轮：r46/r46b（议员期权买入→做多正股）与 r47/r47b（国会总体净买入择时 SPY）。
规则见 PRE_REGISTER.md。门、80/20、熊市段、成本用本目录 lib.py 的 report()。
股票池映射 label() 与持仓簿 book()/run() 照抄 ../2026-11-30-1247/backtest_congress.py。
用法：bash download_data.sh DATA && python backtest_congress2.py DATA  -> results_<id>.json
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
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()     # 熊市段前高从 2006 年起算
ret = panel.loc["2014-06-01":].pct_change(fill_method=None)
dates = ret.index
spy = ret["SPY"]
idx = ret.loc[START:END].index

# ---------- 股票池映射（照抄 2026-11-30-1247） ----------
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

def raw_events():
    out = []
    for ch, f in [("house", "house_ptr_transactions.csv"), ("senate", "senate_ptr_transactions.csv")]:
        d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
        d = d[d.transaction_type.isin(["P", "S"]) & d.ticker.notna()].copy()
        d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
        d["transaction_date"] = pd.to_datetime(d.transaction_date, errors="coerce")
        d["lag"] = (d.filing_date - d.transaction_date).dt.days
        d = d[(d.lag >= 0) & (d.lag <= 365)]
        d["chamber"] = ch
        out.append(d)
    return pd.concat(out, ignore_index=True)

RAW = raw_events()

R = ret.fillna(0.0)
cols = {c: i for i, c in enumerate(R.columns)}
RV = R.values

def book(sel, H):
    sel = sel.drop_duplicates(["label", "entry_i"])
    cnt = np.zeros_like(RV)
    for lab, ei in zip(sel.label, sel.entry_i):
        j = cols[lab]
        a, b = ei + 1, min(ei + 1 + H, len(dates))
        cnt[a:b, j] += 1
    held = (cnt > 0).astype(float)
    n = held.sum(1, keepdims=True)
    W = np.divide(held, n, out=np.zeros_like(held), where=n > 0)
    return W, len(sel)

def run_book(W):
    gross = (W * RV).sum(1)
    turn = np.abs(np.diff(W, axis=0, prepend=0)).sum(1)
    r = pd.Series(gross - COST * turn, index=dates)
    invested = pd.Series(np.abs(W).sum(1) > 0, index=dates)
    return r, invested

def to_catalog(rep, trades):
    f = rep["full"]
    return {"sample": rep["window"], "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
            "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
            "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%",
            "trades": int(trades)}

def finish(k, r, ix, legs, extra, meta):
    r = r.loc[ix]
    sample = f"{ix[0]:%Y-%m}->{ix[-1]:%Y-%m}"
    rep = lib.report(k, r, r, 252, spy_close, spy.loc[ix], legs, sample)
    bm = lib.bear_mask(spy_close); nb = ix.difference(bm[bm].index)
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
    gross_note = extra.pop("_gross", None)
    if gross_note is not None:
        extra["gross_no_cost_sharpe"] = lib.fmt(lib.sharpe(gross_note.loc[ix], 252))
        extra["gross_no_cost_cum"] = lib.fmt(lib.cumret(gross_note.loc[ix]), 4)
    extra.update({"screen_dates": [str(ix[0].date()), str(ix[int(len(ix) * 0.8) - 1].date())],
                  "holdout_dates": [str(ix[int(len(ix) * 0.8)].date()), str(ix[-1].date())]})
    out = {"catalog_result": to_catalog(rep, legs), "report": rep, "extra": extra, "meta": meta}
    json.dump(out, open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(out["catalog_result"], ensure_ascii=False))
    print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear", "non_bear")}))
    print("   ", json.dumps(extra, ensure_ascii=False))
    return out

# ================= r46 / r46b：议员期权买入 =================
opt = RAW[RAW.option.astype(bool) & (RAW.transaction_type == "P")].copy()
pos = dates.searchsorted(opt.filing_date.values, side="right")
opt = opt[pos < len(dates)].copy(); pos = pos[pos < len(dates)]
opt["entry_i"] = pos; opt["entry"] = dates[pos]
n_opt_all = len(opt)
opt = opt[(opt.entry >= pd.Timestamp(START) - pd.Timedelta(days=40)) & (opt.entry <= pd.Timestamp(END))]
n_opt_win = len(opt)
opt["label"] = [label(t, d) for t, d in zip(opt.ticker, opt.entry)]
optm = opt[opt.label.notna()].copy()
print("r46 option buys: all", n_opt_all, "in window", n_opt_win, "mapped to S&P", len(optm), optm.chamber.value_counts().to_dict())

for k, H in [("r46-congress-option-buys", 21), ("r46b-congress-option-buys-63d", 63)]:
    W, legs = book(optm, H)
    r, inv = run_book(W)
    gross = pd.Series((W * RV).sum(1), index=dates)
    extra = {"H": H, "invested_days_pct": round(float(inv.loc[idx].mean() * 100), 1),
             "members": int(optm.filer_name.nunique()),
             "top_members": {k2: int(v) for k2, v in optm.drop_duplicates(["label", "entry_i"]).filer_name.value_counts().head(5).items()},
             "top_member_share": round(float(optm.drop_duplicates(["label", "entry_i"]).filer_name.value_counts(normalize=True).iloc[0]), 3),
             "top_tickers": {k2: int(v) for k2, v in optm.drop_duplicates(["label", "entry_i"]).label.value_counts().head(5).items()},
             "_gross": gross}
    meta = {"option_buy_rows_all": int(n_opt_all), "option_buy_rows_in_window": int(n_opt_win),
            "mapped_to_sp500": int(len(optm)), "window": [START, END]}
    finish(k, r, idx, legs, extra, meta)

# ================= r47 / r47b：国会总体净买入择时 =================
stk = RAW[(~RAW.option.astype(bool)) & (RAW.asset_type.isna() | RAW.asset_type.isin(["ST", "CS"]))].copy()
stk = stk[stk.filing_date >= pd.Timestamp(START)]
# 申报日 -> 第一个 >= 申报日的交易日（周末申报归到下一交易日）；信号在 t 只用严格早于 t 的申报
pos = dates.searchsorted(stk.filing_date.values, side="left")
stk = stk[pos < len(dates)].copy(); pos = pos[pos < len(dates)]
stk["d_i"] = pos
nb_ = np.zeros(len(dates)); ns_ = np.zeros(len(dates))
np.add.at(nb_, stk.d_i[stk.transaction_type == "P"].values, 1)
np.add.at(ns_, stk.d_i[stk.transaction_type == "S"].values, 1)
B = pd.Series(nb_, index=dates); S = pd.Series(ns_, index=dates)
# t 时刻可用：截至 t-1 的 63 个交易日
B63 = B.shift(1).rolling(63).sum(); S63 = S.shift(1).rolling(63).sum()
first_data = dates[dates.searchsorted(pd.Timestamp(START))]
NBR = (B63 - S63) / (B63 + S63)
NBR[dates < dates[dates.searchsorted(first_data) + 63]] = np.nan     # 63 天全部落在 2015-01-02 之后才算
MED = NBR.rolling(252).median()
sig_ok = NBR.notna() & MED.notna()
first_valid = sig_ok[sig_ok].index[0]
ix47 = ret.loc[first_valid:END].index[1:]       # 信号在 t 定，t+1 计收益
print("r47 events:", len(stk), "buys", int(B.sum()), "sells", int(S.sum()), "first valid signal", first_valid.date())

for k, flip in [("r47-congress-aggregate-netbuy-timing", False), ("r47b-congress-aggregate-netbuy-contrarian", True)]:
    hold = (NBR > MED) if not flip else (NBR <= MED)
    hold = hold & sig_ok
    w = hold.astype(float).shift(1).fillna(0.0)        # t 的信号 -> t+1 的仓位
    w = w.loc[ix47]
    turn = w.diff().abs(); turn.iloc[0] = w.iloc[0]
    gross = w * spy.loc[ix47]
    r = gross - COST * turn
    entries = int(((w.diff() > 0) | ((w.index == w.index[0]) & (w > 0))).sum())
    extra = {"invested_days_pct": round(float(w.mean() * 100), 1), "switches": int((w.diff().abs() > 0).sum()),
             "nbr_mean": lib.fmt(NBR.loc[ix47].mean()), "nbr_median_of_window": lib.fmt(NBR.loc[ix47].median()),
             "_gross": gross.reindex(dates).fillna(0.0)}
    meta = {"stock_events_used": int(len(stk)), "first_valid_signal": str(first_valid.date()), "window": [str(ix47[0].date()), END]}
    finish(k, r.reindex(dates).fillna(0.0), ix47, entries, extra, meta)
