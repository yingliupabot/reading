"""2026-12-02 补跑轮：r53/r53b 委员会对口买入（规则见 PRE_REGISTER.md）。
股票池映射与持仓簿照抄 2026-12-01-1245/backtest_r52.py。
用法：bash download_data.sh DATA && python build_history.py DATA && python backtest_r53.py DATA -> results_<id>.json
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

# ---------- 委员会 -> 行业映射（PRE_REGISTER 定死） ----------
MAP = {
    "HSAG": ["Consumer Staples", "Materials"], "HSAS": ["Industrials"], "HSBA": ["Financials", "Real Estate"],
    "HSIF": ["Health Care", "Energy", "Utilities", "Communication Services"], "HSII": ["Energy", "Materials"],
    "HSPW": ["Industrials"], "HSSY": ["Information Technology"], "HSWM": ["Health Care"],
    "HSHM": ["Industrials", "Information Technology"],
    "SSAF": ["Consumer Staples", "Materials"], "SSAS": ["Industrials"], "SSBK": ["Financials", "Real Estate"],
    "SSCM": ["Communication Services", "Information Technology", "Industrials", "Consumer Discretionary"],
    "SSEG": ["Energy", "Utilities", "Materials"], "SSEV": ["Utilities", "Industrials", "Materials"],
    "SSFI": ["Health Care"], "SSHR": ["Health Care"], "SSHS": ["Industrials", "Information Technology"],
}
# 旧版 GICS 名称归一（数据清洗，不是规则）
SEC_FIX = {"Telecommunications Services": "Communication Services", "Telecommunication Services": "Communication Services",
           "Alternative Carriers": "Communication Services", "Regional Banks": "Financials", "Airlines": "Industrials"}
sector = pd.read_csv(os.path.join(D, "sector_hist.csv")).set_index("ticker").sector.replace(SEC_FIX).to_dict()

# ---------- 议员身份：filer_name -> bioguide ----------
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

cm = pd.read_csv(os.path.join(D, "committee_monthly.csv"), parse_dates=["month_end"])
cm = cm[cm.committee.isin(MAP)]
secs_by = {}  # (month_end, bioguide) -> set(sectors)
for (me, b), g in cm.groupby(["month_end", "bioguide"]):
    s = set()
    for c in g.committee: s.update(MAP[c])
    secs_by[(me, b)] = s
months = np.array(sorted(cm.month_end.unique()))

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
fil = ev[["filer_name", "state_dst"]].drop_duplicates("filer_name")
bmap = {r.filer_name: match(r.filer_name, str(r.state_dst)[:2] if isinstance(r.state_dst, str) else "") for r in fil.itertuples()}
ev["bioguide"] = ev.filer_name.map(bmap)
pos = dates.searchsorted(ev.filing_date.values, side="right")
ev = ev[pos < len(dates)].copy(); ev["entry_i"] = pos[pos < len(dates)]; ev["entry"] = dates[ev.entry_i]
ev = ev[(ev.entry >= pd.Timestamp(START) - pd.Timedelta(days=40)) & (ev.entry <= pd.Timestamp(END))]
ev["label"] = [label(t, d) for t, d in zip(ev.ticker, ev.entry)]
n_win = len(ev)
ev = ev[ev.label.notna()].copy()
n_sp = len(ev)
ev["sector"] = ev.label.str.replace(r"-\d{6}$", "", regex=True).map(sector)
n_nosec = int(ev.sector.isna().sum())
ev = ev[ev.sector.notna()].copy()
# 申报日之前最近一个月末
mi = np.searchsorted(months, ev.filing_date.values, side="left") - 1
ev["me"] = [months[i] if i >= 0 else pd.NaT for i in mi]
ev["csecs"] = [secs_by.get((pd.Timestamp(m), b), set()) if isinstance(b, str) and pd.notna(m) else set() for m, b in zip(ev.me, ev.bioguide)]
ev["aligned"] = [s in cs for s, cs in zip(ev.sector, ev.csecs)]
ev["has_comm"] = ev.csecs.map(bool)
u = ev.drop_duplicates(["filer_name"])
meta = {"all_buys": int(n_buys), "in_window": int(n_win), "in_window_sp500": int(n_sp), "dropped_no_sector": n_nosec,
        "with_sector": int(len(ev)), "filers": int(u.shape[0]), "filers_matched": int(u.bioguide.notna().sum()),
        "events_matched_pct": round(float(ev.bioguide.notna().mean() * 100), 1),
        "events_with_mapped_committee_pct": round(float(ev.has_comm.mean() * 100), 1),
        "aligned_events": int(ev.aligned.sum()), "nonaligned_events": int((~ev.aligned).sum()),
        "aligned_by_sector": ev[ev.aligned].sector.value_counts().to_dict()}
print(json.dumps(meta, ensure_ascii=False))
print("unmatched filers sample:", [f for f, b in bmap.items() if b is None][:25])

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

run("r53-congress-committee-aligned-buys", ev[ev.aligned], False)
run("r53-control-nonaligned-buys", ev[~ev.aligned], False)
if "--salvage" in sys.argv:
    run("r53b-congress-committee-aligned-buys-hedged", ev[ev.aligned], True)
