"""国会披露跟单变体回测（r34 r35 r36 r38 r38b r39 r40 r41 r45）。规则见 PRE_REGISTER_congress.md。
门、80/20 分段、熊市段、成本用本目录 lib.py 的 report()（照抄 muse 2026-11-23/lib.py，只换了 load_daily）。
用法：bash download_data.sh DATA && python backtest_congress.py DATA  -> results_<id>.json
"""
import json, re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

START, END = "2015-01-02", "2026-11-25"
H = 21

panel = lib.load_panel()
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()     # 熊市段前高从 2006 年起算
ret = panel.loc["2014-06-01":].pct_change(fill_method=None)
dates = ret.index
spy = ret["SPY"]
idx = ret.loc[START:END].index

# ---------- 股票池映射：披露 ticker + 日期 -> 价格表里的 label ----------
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

def load_events():
    out = []
    for ch, f in [("house", "house_ptr_transactions.csv"), ("senate", "senate_ptr_transactions.csv")]:
        d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
        d = d[d.transaction_type.isin(["P", "S"]) & (~d.option.astype(bool)) & d.ticker.notna()]
        d = d[d.asset_type.isna() | d.asset_type.isin(["ST", "CS"])]
        d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
        d["transaction_date"] = pd.to_datetime(d.transaction_date, errors="coerce")
        d["lag"] = (d.filing_date - d.transaction_date).dt.days
        d = d[(d.lag >= 0) & (d.lag <= 365)]
        d["chamber"] = ch
        out.append(d)
    e = pd.concat(out, ignore_index=True)
    # 进场日 = 申报日之后第一个交易日
    pos = dates.searchsorted(e.filing_date.values, side="right")
    e = e[pos < len(dates)].copy(); pos = pos[pos < len(dates)]
    e["entry_i"] = pos
    e["entry"] = dates[pos]
    e["label"] = [label(t, d) for t, d in zip(e.ticker, e.entry)]
    n_all = len(e)
    e = e[e.label.notna()].copy()
    return e, n_all

ev, n_all = load_events()
ev = ev[(ev.entry >= pd.Timestamp(START) - pd.Timedelta(days=40)) & (ev.entry <= pd.Timestamp(END))]
print("events mapped:", len(ev), "of", n_all, ev.chamber.value_counts().to_dict())

R = ret.fillna(0.0)
cols = {c: i for i, c in enumerate(R.columns)}
RV = R.values

def book(sel):
    """sel: DataFrame[label, entry_i] -> 每日权重矩阵（等权，持有 H 天），开仓次数"""
    sel = sel.drop_duplicates(["label", "entry_i"])
    W = np.zeros_like(RV)
    cnt = np.zeros_like(RV)
    for lab, ei in zip(sel.label, sel.entry_i):
        j = cols[lab]
        a, b = ei + 1, min(ei + 1 + H, len(dates))   # 收益日
        cnt[a:b, j] += 1
    held = (cnt > 0).astype(float)
    n = held.sum(1, keepdims=True)
    W = np.divide(held, n, out=np.zeros_like(held), where=n > 0)
    return W, len(sel)

def run(Wl, Ws=None, hedge_spy=False):
    W = Wl.copy()
    if Ws is not None:
        W = Wl - Ws
    gross = (W * RV).sum(1)
    if hedge_spy:
        inv = Wl.sum(1)                       # 有多头持仓时做空等名义 SPY
        gross = gross - inv * RV[:, cols["SPY"]]
        Wfull = np.concatenate([W, -inv[:, None]], 1)
    else:
        Wfull = W
    turn = np.abs(np.diff(Wfull, axis=0, prepend=0)).sum(1)
    r = pd.Series(gross - COST * turn, index=dates)
    invested = pd.Series(np.abs(Wfull).sum(1) > 0, index=dates)
    return r, invested

LEADERS = re.compile(r"McConnell|Reid|Schumer|Thune|Durbin|Cornyn|Barrasso", re.I)
sen, hou = ev[ev.chamber == "senate"], ev
buys, sells = ev[ev.transaction_type == "P"], ev[ev.transaction_type == "S"]
sb, ss = buys[buys.chamber == "senate"], sells[sells.chamber == "senate"]

# r38 聚集：申报日往前 30 天内 >=3 位不同议员申报买入
def cluster(b, k=3, days=30):
    b = b.sort_values("filing_date")
    rows = []
    for lab, g in b.groupby("label"):
        fd = g.filing_date.values; nm = g.filer_name.values; ei = g.entry_i.values
        for i in range(len(g)):
            m = (fd > fd[i] - np.timedelta64(days, "D")) & (fd <= fd[i])
            if len(set(nm[m])) >= k:
                rows.append((lab, ei[i]))
    return pd.DataFrame(rows, columns=["label", "entry_i"])

# r41 命中率
def hitrate(b, min_n=10, thr=0.55):
    b = b.sort_values("entry_i").copy()
    lv = (1 + R).cumprod().values
    out = []
    for nm, g in b.groupby("filer_name"):
        ei = g.entry_i.values; js = [cols[l] for l in g.label]
        hits = []
        for k in range(len(g)):
            a, z = ei[k], min(ei[k] + H, len(dates) - 1)
            sr = lv[z, js[k]] / lv[a, js[k]] - 1
            mr = lv[z, cols["SPY"]] / lv[a, cols["SPY"]] - 1
            hits.append((z, sr > mr))
        for k in range(len(g)):
            past = [h for z, h in hits[:k] if z < ei[k]]
            if len(past) >= min_n and np.mean(past) >= thr:
                out.append((g.label.values[k], ei[k]))
    return pd.DataFrame(out, columns=["label", "entry_i"])

specs = {
    "r34-quantconnect-senate-buys": dict(long=sb),
    "r35-senate-buy-minus-sell-ls": dict(long=sb, short=ss),
    "r36-senate-late-filing-ls": dict(long=sb[sb.lag > 45], short=ss[ss.lag > 45]),
    "r38-congress-cluster-buys": dict(long=cluster(buys)),
    "r38b-congress-cluster-buys-hedged": dict(long=cluster(buys), hedge=True),
    "r39-congress-large-buys": dict(long=buys[buys.amount_low >= 100001]),
    "r40-congress-fast-disclosure": dict(long=buys[buys.lag <= 7]),
    "r41-congress-hitrate-filter": dict(long=hitrate(buys)),
    "r45-senate-leadership-buys": dict(long=sb[sb.filer_name.str.contains(LEADERS)]),
}

def to_catalog(rep, trades):
    f = rep["full"]
    return {"sample": rep["window"], "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
            "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
            "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%",
            "trades": int(trades)}

sample = f"{idx[0]:%Y-%m}->{idx[-1]:%Y-%m}"
for k, sp in specs.items():
    Wl, nl = book(sp["long"])
    Ws, ns = (book(sp["short"]) if "short" in sp else (None, 0))
    r, inv = run(Wl, Ws, sp.get("hedge", False))
    r = r.loc[idx]
    rep = lib.report(k, r, r, 252, spy_close, spy.loc[idx], nl + ns, sample)
    bm = lib.bear_mask(spy_close); nb = idx.difference(bm[bm].index)   # 非熊市段（RULES 要求并列）
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
    extra = {"invested_days_pct": round(float(inv.loc[idx].mean() * 100), 1), "trades_long": nl, "trades_short": ns,
             "screen_dates": [str(idx[0].date()), str(idx[int(len(idx) * 0.8) - 1].date())],
             "holdout_dates": [str(idx[int(len(idx) * 0.8)].date()), str(idx[-1].date())]}
    if "filer_name" in sp["long"]:
        extra["members"] = int(sp["long"].filer_name.nunique())
        extra["top_member_share"] = round(float(sp["long"].filer_name.value_counts(normalize=True).iloc[0]), 3)
    out = {"catalog_result": to_catalog(rep, nl + ns), "report": rep, "extra": extra,
           "meta": {"events_mapped": int(len(ev)), "events_total_after_filters": int(n_all), "H": H, "window": [START, END]}}
    json.dump(out, open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(out["catalog_result"], ensure_ascii=False), json.dumps({x: rep[x] for x in ("screen", "holdout", "bear")}))
