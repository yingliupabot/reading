"""r16-canslim data build: parse SEC EDGAR companyfacts JSONs (edgar_facts/) into
per-ticker quarterly series. Quarterly values are taken ONLY from entries whose
`frame` matches CY<year>Q<1-4> (the quarter's own value); entries with frame None
are YTD aggregates and entries with frame CY<year> are annual — both excluded,
so no YTD differencing is needed. Dedupe by frame, keeping the EARLIEST `filed`
(the first filing that reported the quarter; later 10-Qs repeat it as a
comparative figure, and keeping the latest filed would wrongly delay
availability by up to a year). Point-in-time use is enforced in the backtest by
filtering on the `filed` date.
Tags: EPS = EarningsPerShareDiluted (fallback Basic); Revenue = first of
RevenueFromContractWithCustomerExcludingAssessedTax / Revenues / SalesRevenueNet /
SalesRevenueGoodsNet with >=20 quarterly entries; NetIncomeLoss; Equity =
StockholdersEquity (fallback ...IncludingPortionAttributableToNoncontrollingInterest).
Output: canslim_quarterly.pkl {ticker: DataFrame indexed by Period[Q],
columns eps, rev, ni, eq, filed_eps, filed_rev, filed_ni, filed_eq}.
The filed_* columns hold the AVAILABILITY date: the original 10-Q/10-K filing
date for that quarter (from edgar_subs/ submissions history, matched on the
quarter's end date), because companyfacts surfaces only the most recently filed
version per (tag, frame) — its `filed` date is up to a year late. Fallback when
the submissions history does not reach a quarter: end + 45d (10-Q) / +60d (10-K).
"""
import json, os, glob, re, pickle
import pandas as pd, numpy as np

QRE = re.compile(r"^CY(\d{4})Q([1-4])(I?)$")
ARE = re.compile(r"^CY(\d{4})$")

def load_availability(cik):
    """Map (form, reportDate) -> earliest filingDate from the submissions JSONs
    (main file + older -001/-002 index files when present).
    Falls back to {} when files are missing."""
    out = {}
    paths = [f"edgar_subs/CIK{cik}.json"] + sorted(
        glob.glob(f"edgar_subs/CIK{cik}-submissions-*.json"))
    for path in paths:
        if not os.path.exists(path):
            continue
        try:
            d = json.load(open(path))
        except Exception:
            continue
        rec = d.get("filings", {}).get("recent", {})
        forms = rec.get("form", [])
        fdates = rec.get("filingDate", [])
        rdates = rec.get("reportDate", [])
        for form, fd, rd in zip(forms, fdates, rdates):
            if form in ("10-Q", "10-K", "10-Q/A", "10-K/A") and rd:
                key = (form if form in ("10-Q", "10-K") else form[:4], rd)
                if key not in out or fd < out[key]:
                    out[key] = fd
    return out

def availability(avail, form, end, fallback_days=45):
    """Original filing date for the filing whose reportDate == end; fallback
    end + fallback_days when the submissions history does not reach that far."""
    if end:
        for f in ("10-Q", "10-K"):
            if (f, end) in avail:
                return avail[(f, end)]
    try:
        return (pd.Timestamp(end) + pd.Timedelta(days=fallback_days)).strftime("%Y-%m-%d")
    except Exception:
        return None

def qframe_entries(units, avail):
    """Return (quarterly dict {(year, q): (val, avail_date)},
    annual dict {year: (val, avail_date, end)}).
    Quarterly frames: CY<year>Q<1-4> (flow) and CY<year>Q<1-4>I (balance-sheet,
    'I' = instant). Entries with frame None are YTD aggregates (excluded).
    NOTE on companyfacts: for a given (tag, frame) the API surfaces only the
    most recently filed version, so its `filed` date is up to a year late
    (comparative re-filing in the next year's 10-Q). Availability is therefore
    taken from the submissions filing history (original 10-Q/10-K for that
    quarter's end date), NOT from companyfacts' `filed`."""
    out, ann = {}, {}
    for unit, arr in units.items():
        for e in arr:
            fr = e.get("frame")
            if not fr:
                continue
            if e.get("form") not in ("10-Q", "10-K"):
                continue
            end = e.get("end", "")
            mm = QRE.match(fr)
            if mm:
                key = (int(mm.group(1)), int(mm.group(2)))
                av = availability(avail, e.get("form"), end, 45)
                if key not in out:
                    out[key] = (float(e["val"]), av)
                continue
            am = ARE.match(fr)
            if am and e.get("form") == "10-K":
                y = int(am.group(1))
                av = availability(avail, "10-K", end, 60)
                if y not in ann:
                    ann[y] = (float(e["val"]), av, end)
    return out, ann

def fill_fiscal_q4(q, ann):
    """The fiscal Q4 quarter is never filed with a quarterly frame (the 10-K
    reports the full year instead). Fill it as annual - sum of the other three
    quarters of that fiscal year. The fiscal year's four calendar quarters are
    the quarter containing the annual entry's `end` date plus the three
    preceding calendar quarters. Only fills when exactly one is missing and the
    other three + annual are present. Exact for revenue/net income; for EPS it
    is approximate to within share-count drift (~a cent)."""
    q = dict(q)
    for y, (aval, afiled, end) in ann.items():
        try:
            end_d = pd.Timestamp(end)
        except Exception:
            continue
        eq = (end_d.year, (end_d.month - 1) // 3 + 1)
        # the four calendar quarters of this fiscal year, ending with eq
        quarters = []
        yy, qq = eq
        for _ in range(4):
            quarters.append((yy, qq))
            qq -= 1
            if qq == 0:
                qq = 4; yy -= 1
        quarters = quarters[::-1]
        missing = [k for k in quarters if k not in q]
        if len(missing) == 1 and all(k in q for k in quarters if k != missing[0]):
            q[missing[0]] = (aval - sum(q[k][0] for k in quarters if k != missing[0]), afiled)
    return q

def pick_series(g, tag_list, avail, min_n=20):
    for tag in tag_list:
        if tag not in g:
            continue
        s, ann = qframe_entries(g[tag].get("units", {}), avail)
        if len(s) >= min_n:
            return fill_fiscal_q4(s, ann)
    return {}

cik_map = json.load(open("edgar_cik_map.json"))  # ticker -> cik
panel = pd.read_pickle("panel_close.pkl")
tickers = sorted(panel.columns)

result = {}
stats = {"ok": 0, "short": 0, "missing": 0}
for t in tickers:
    cik = cik_map.get(t)
    if not cik:
        stats["missing"] += 1
        continue
    path = f"edgar_facts/CIK{cik}.json"
    if not os.path.exists(path):
        stats["missing"] += 1
        continue
    try:
        d = json.load(open(path))
    except Exception:
        stats["missing"] += 1
        continue
    g = d.get("facts", {}).get("us-gaap", {})
    avail = load_availability(cik)
    eps = pick_series(g, ["EarningsPerShareDiluted", "EarningsPerShareBasic"], avail)
    rev = pick_series(g, ["RevenueFromContractWithCustomerExcludingAssessedTax",
                          "Revenues", "SalesRevenueNet", "SalesRevenueGoodsNet",
                          "SalesRevenueServicesNet"], avail)
    ni = pick_series(g, ["NetIncomeLoss"], avail)
    eq = pick_series(g, ["StockholdersEquity",
                         "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"], avail)
    keys = sorted(set(eps) | set(rev) | set(ni) | set(eq))
    if len(keys) < 16:
        stats["short"] += 1
        continue
    idx = pd.PeriodIndex([pd.Period(year=y, quarter=q, freq="Q") for (y, q) in keys], freq="Q")
    df = pd.DataFrame(index=idx)
    for col, s in [("eps", eps), ("rev", rev), ("ni", ni), ("eq", eq)]:
        df[col] = [s[k][0] if k in s else np.nan for k in keys]
        df["filed_" + col] = [s[k][1] if k in s else None for k in keys]
    result[t] = df
    stats["ok"] += 1

with open("canslim_quarterly.pkl", "wb") as f:
    pickle.dump(result, f)
print("tickers with quarterly series:", len(result), stats)
qs = [len(df) for df in result.values()]
print("quarters per ticker: min", min(qs), "median", int(np.median(qs)), "max", max(qs))
print("tickers with >=40 quarters:", sum(1 for q in qs if q >= 40))
