"""2026-12-03 补跑轮：r60/r60b 国会多数党买入（规则见 PRE_REGISTER.md 追加段）。
由 backtest_r57.py 复制（即 2026-12-02-2217/backtest_r53.py 的事件清洗、股票池映射、持仓簿、run()、姓名匹配原样），只把"本州"换成"多数党"。
用法：bash download_data.sh DATA && python3 build_party.py DATA && python3 backtest_r60.py DATA [--salvage] -> results_<id>.json
"""
import json, sys, os, re, unicodedata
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

# ---------- 议员身份：filer_name -> bioguide（照抄 r53） ----------
def nm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z\s-]", " ", s)
    toks = [t for t in s.replace("-", " ").split() if t not in {"jr", "sr", "ii", "iii", "iv", "hon", "dr", "mr", "mrs", "ms"}]
    return toks

leg = pd.read_csv(os.path.join(D, "legislators.csv")).fillna("")
leg_rows = []
for b, f, l, nick, full, st in leg.itertuples(index=False):
    firsts = {x for x in [*(nm(f)[:1]), *(nm(nick)[:1]), *(nm(full)[:1])] if x}
    leg_rows.append((b, firsts, nm(l), st))

def match(filer, st):
    t = nm(filer)
    if not t: return None
    cands = []
    for b, firsts, last, lst in leg_rows:
        if last and len(t) >= len(last) and t[-len(last):] == last:
            cands.append((b, t[0] in firsts, lst))
    strong = [c for c in cands if c[1]]
    for pool in (strong, cands):
        if len(pool) == 1: return pool[0][0]
        if st and len(pool) > 1:
            p2 = [c for c in pool if c[2] == st]
            if len(p2) == 1: return p2[0][0]
    return None

tp = pd.read_csv(os.path.join(D, "terms_party.csv"), parse_dates=["start", "end"])
tp_by = {b: g for b, g in tp.groupby("bioguide")}
def party_at(b, ch, d):
    g = tp_by.get(b)
    if g is None: return None
    g = g[(g["type"] == ("rep" if ch == "house" else "sen")) & (g.start <= d) & (g.end >= d)]
    if g.empty: return None
    p = g.party.iloc[-1]
    return "Democrat" if p == "Independent" else p     # 独立人士按党团算民主党
def majority(ch, d):
    if ch == "house":
        return "Republican" if d < pd.Timestamp("2019-01-03") or d >= pd.Timestamp("2023-01-03") else "Democrat"
    return "Democrat" if pd.Timestamp("2021-01-20") <= d < pd.Timestamp("2025-01-03") else "Republican"

# ---------- 事件 ----------
ev = []
for ch, f in [("house", "house_ptr_transactions.csv"), ("senate", "senate_ptr_transactions.csv")]:
    d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
    d = d[(d.transaction_type == "P") & (~d.option.astype(bool)) & d.ticker.notna()]
    d = d[d.asset_type.isna() | d.asset_type.isin(["ST", "CS"])].copy()
    d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
    d["transaction_date"] = pd.to_datetime(d.transaction_date, errors="coerce")
    d["lag"] = (d.filing_date - d.transaction_date).dt.days
    d = d[(d.lag >= 0) & (d.lag <= 365)]
    d["chamber"] = ch
    ev.append(d)
ev = pd.concat(ev, ignore_index=True)
n_buys = len(ev)
pos = dates.searchsorted(ev.filing_date.values, side="right")
ev = ev[pos < len(dates)].copy(); ev["entry_i"] = pos[pos < len(dates)]; ev["entry"] = dates[ev.entry_i]
ev = ev[(ev.entry >= pd.Timestamp(START) - pd.Timedelta(days=40)) & (ev.entry <= pd.Timestamp(END))]
ev["label"] = [label(t, d) for t, d in zip(ev.ticker, ev.entry)]
n_win = len(ev)
ev = ev[ev.label.notna()].copy()
n_sp = len(ev)
fil = ev[["filer_name", "state_dst"]].drop_duplicates("filer_name")
bmap = {r.filer_name: match(r.filer_name, str(r.state_dst)[:2] if isinstance(r.state_dst, str) else "") for r in fil.itertuples()}
ev["bioguide"] = ev.filer_name.map(bmap)
ev["party"] = [party_at(b, ch, d) if isinstance(b, str) else None for b, ch, d in zip(ev.bioguide, ev.chamber, ev.filing_date)]
ev["maj"] = [majority(ch, d) for ch, d in zip(ev.chamber, ev.filing_date)]
known = ev.party.notna()
ev["is_maj"] = known & (ev.party == ev.maj)
u = ev.drop_duplicates(["filer_name"])
meta = {"all_buys": int(n_buys), "in_window": int(n_win), "in_window_sp500": int(n_sp),
        "filers": int(u.shape[0]), "filers_matched": int(u.bioguide.notna().sum()),
        "events_party_known": int(known.sum()), "events_party_unknown": int((~known).sum()),
        "majority_events": int(ev.is_maj.sum()), "minority_events": int((known & ~ev.is_maj).sum()),
        "majority_by_party_chamber": {f"{c}-{p}": int(n) for (c, p), n in ev[ev.is_maj].groupby(["chamber", "party"]).size().items()}}
print(json.dumps(meta, ensure_ascii=False))

idx = ret.loc[START:END].index
bm = lib.bear_mask(spy_close); nb = idx.difference(bm[bm].index)
def run(k, sel, hedge, save=True):
    W, legs = book(sel)
    gross = (W * RV).sum(1); Wf = W
    if hedge:
        inv = W.sum(1); gross = gross - inv * RV[:, cols["SPY"]]; Wf = np.concatenate([W, -inv[:, None]], 1)
    turn = np.abs(np.diff(Wf, axis=0, prepend=0)).sum(1)
    gross = pd.Series(gross, index=dates); r = gross - COST * pd.Series(turn, index=dates)
    rr = r.loc[idx]; sample = f"{idx[0]:%Y-%m}->{idx[-1]:%Y-%m}"
    rep = lib.report(k, rr, rr, 252, spy_close, spy.loc[idx], legs, sample)
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(rr.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
    f_ = rep["full"]
    cat = {"sample": sample, "sharpe": lib.fmt(f_["strat_sharpe"]), "baseline_sharpe": lib.fmt(f_["spy_sharpe"]),
           "strategy": f"{f_['strat_cum']*100:+.2f}%", "baseline": f"{f_['spy_cum']*100:+.2f}%",
           "excess_pp": round((f_["strat_cum"] - f_["spy_cum"]) * 100, 2), "max_dd": f"{f_['strat_maxdd']*100:.2f}%",
           "trades": int(legs)}
    uu = sel.drop_duplicates(["label", "entry_i"])
    extra = {"gross_no_cost_sharpe": lib.fmt(lib.sharpe(gross.loc[idx], 252)), "gross_no_cost_cum": lib.fmt(lib.cumret(gross.loc[idx]), 4),
             "gross_no_cost_bp_per_day": lib.fmt(gross.loc[idx].mean() * 1e4, 3),
             "invested_days_pct": round(float((W.sum(1) > 0)[dates.isin(idx)].mean() * 100), 1),
             "members": int(uu.filer_name.nunique()), "top5_member_share": round(float(uu.filer_name.value_counts(normalize=True).head(5).sum()), 3),
             "screen_dates": [str(idx[0].date()), str(idx[int(len(idx) * 0.8) - 1].date())],
             "holdout_dates": [str(idx[int(len(idx) * 0.8)].date()), str(idx[-1].date())]}
    out = {"catalog_result": cat, "report": rep, "extra": extra, "meta": {**meta, "window": [START, END]}}
    if save:
        json.dump(out, open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(cat, ensure_ascii=False))
    print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear", "non_bear")}))
    print("   ", json.dumps(extra, ensure_ascii=False))
    return out


o1 = run("r60-congress-majority-party-buys", ev[ev.is_maj], False)
o2 = run("r60-control-minority-party-buys", ev[known & ~ev.is_maj], False)
# 抢救条件（预注册）：r57 被杀，且本州组全窗口无成本日均收益高于对照组 -> 跑 r57b
print("salvage condition: majority gross bp/day", o1["extra"]["gross_no_cost_bp_per_day"], "vs control", o2["extra"]["gross_no_cost_bp_per_day"],
      "-> run r60b" if (not o1["report"]["compliant"]) and o1["extra"]["gross_no_cost_bp_per_day"] > o2["extra"]["gross_no_cost_bp_per_day"] else "-> give up")
if "--salvage" in sys.argv:
    run("r60b-congress-majority-party-buys-hedged", ev[ev.is_maj], True)
