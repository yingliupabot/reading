"""r17 EDGAR annual parser: parse SEC EDGAR companyfacts JSONs (edgar_facts/)
into per-ticker ANNUAL series (10-K frames CY<year> only).

Design (per PRE_REGISTER): all four r17 EDGAR strategies (magic-formula,
piotroski-fscore, shareholder-yield, asset-growth) are annual-statement
strategies, so only annual frames are needed -- no YTD differencing.
Availability: original 10-K filing date from submissions history (r16 fix);
fallback end + 60d. Reuses load_availability / availability from r16
parse_edgar.py (imported via sys.path on the 11-12 run dir).
Tags (us-gaap):
  ebit    OperatingIncomeLoss
  assets  Assets
  equity  StockholdersEquity (fallback ...IncludingPortionAttributableToNoncontrollingInterest)
  ca      AssetsCurrent
  cl      LiabilitiesCurrent
  ppe     PropertyPlantAndEquipmentNet
  ltdebt  LongTermDebt (fallback LongTermDebtAndCapitalLeaseObligations)
  debtcur DebtCurrent
  cash    CashAndCashEquivalentsAtCarryingValue
  cfo     NetCashProvidedByOperatingActivities
          (fallback NetCashProvidedByOperatingActivitiesContinuingOperations)
  gp      GrossProfit
  rev     RevenueFromContractWithCustomerExcludingAssessedTax / Revenues /
          SalesRevenueNet / SalesRevenueGoodsNet / SalesRevenueServicesNet
  ni      NetIncomeLoss
  shares  CommonStockSharesOutstanding
  div     PaymentsOfDividendsCommonStock (fallback PaymentsOfDividends)
Output: annual_r17.pkl {ticker: DataFrame indexed by fiscal year (int),
columns per tag + filed (10-K filing date) + end (fiscal year end date)}.
Known limitation (same as r16): companyfacts surfaces only the most recently
filed version per (tag, frame), so restatements overwrite originals.
"""
import json, os, sys, re, pickle
import pandas as pd, numpy as np

os.chdir("_work/2026-11-13-daily-digging")
# --- inlined from r16 parse_edgar.py (importing it would execute its main code) ---
QRE = re.compile(r"^CY(\d{4})Q([1-4])(I?)$")
ARE = re.compile(r"^CY(\d{4})$")

def load_availability(cik):
    import glob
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
    if end:
        for f in ("10-Q", "10-K"):
            if (f, end) in avail:
                return avail[(f, end)]
    try:
        return (pd.Timestamp(end) + pd.Timedelta(days=fallback_days)).strftime("%Y-%m-%d")
    except Exception:
        return None

TAG_LISTS = {
    "ebit": ["OperatingIncomeLoss"],
    "assets": ["Assets"],
    "equity": ["StockholdersEquity",
               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "ca": ["AssetsCurrent"],
    "cl": ["LiabilitiesCurrent"],
    "ppe": ["PropertyPlantAndEquipmentNet"],
    "ltdebt": ["LongTermDebt", "LongTermDebtAndCapitalLeaseObligations",
               "LongTermDebtNoncurrent"],
    "debtcur": ["DebtCurrent", "LongTermDebtCurrent", "ShortTermBorrowings"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
            "NetCashProvidedByOperatingActivities",
            "NetCashProvidedByOperatingActivitiesContinuingOperations"],
    "gp": ["GrossProfit"],
    "rev": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
            "SalesRevenueNet", "SalesRevenueGoodsNet", "SalesRevenueServicesNet"],
    "ni": ["NetIncomeLoss"],
    "shares": ["CommonStockSharesOutstanding"],
    "shares_wa": ["WeightedAverageNumberOfSharesOutstandingBasic"],
    "div": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment"],
}

def annual_flow(units, avail):
    """Flow tags (income/cash-flow): {fiscal year: (val, avail, end)} from
    10-K entries with frame CY<year> (full fiscal year)."""
    out = {}
    for unit, arr in units.items():
        for e in arr:
            if not e.get("frame") or e.get("form") != "10-K":
                continue
            m = ARE.match(e["frame"])
            if not m:
                continue
            y = int(m.group(1))
            if y not in out:
                av = availability(avail, "10-K", e.get("end", ""), 60)
                out[y] = (float(e["val"]), av, e.get("end", ""))
    return out

def annual_instant(units, avail):
    """Instant tags (balance sheet / shares): {fiscal year: (val, avail, end)}
    from 10-K entries with frame CY<year>Q<q>I (fiscal year-end balance).
    companyfacts has NO CY<year> annual frame for instant tags."""
    out = {}
    for unit, arr in units.items():
        for e in arr:
            if not e.get("frame") or e.get("form") != "10-K":
                continue
            m = QRE.match(e["frame"])
            if not m or not m.group(3):
                continue
            y = int(m.group(1))
            if y not in out:
                av = availability(avail, "10-K", e.get("end", ""), 60)
                out[y] = (float(e["val"]), av, e.get("end", ""))
    return out

FLOW_TAGS = {"ebit", "cfo", "gp", "rev", "ni", "div", "shares_wa", "capex"}

def pick_annual(g, tag_list, avail, col):
    fn = annual_flow if col in FLOW_TAGS else annual_instant
    for tag in tag_list:
        if tag not in g:
            continue
        s = fn(g[tag].get("units", {}), avail)
        if len(s) >= 8:  # need enough years for YoY + rebalance history
            return s
    return {}

cik_map = json.load(open("_work/2026-11-12-daily-digging/edgar_cik_map.json"))
panel = pd.read_pickle("panel_close.pkl")
tickers = sorted(panel.columns)

result, stats = {}, {"ok": 0, "short": 0, "missing": 0}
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
    series = {col: pick_annual(g, tags, avail, col) for col, tags in TAG_LISTS.items()}
    years = sorted(set().union(*[set(s) for s in series.values()])) if any(series.values()) else []
    # keep years where assets (the anchor tag) exists
    years = [y for y in years if y in series["assets"]]
    if len(years) < 8:
        stats["short"] += 1
        continue
    df = pd.DataFrame(index=pd.Index(years, name="fyear"))
    for col, s in series.items():
        df[col] = [s[y][0] if y in s else np.nan for y in years]
    # filed date per year: earliest availability among tags present that year
    filed, end = [], []
    for y in years:
        avs = [s[y][1] for s in series.values() if y in s and s[y][1]]
        ends = [s[y][2] for s in series.values() if y in s and s[y][2]]
        filed.append(min(avs) if avs else None)
        end.append(max(ends) if ends else None)
    df["filed"] = filed
    df["end"] = end
    result[t] = df
    stats["ok"] += 1

with open("annual_r17.pkl", "wb") as f:
    pickle.dump(result, f)
print("tickers with annual series:", len(result), stats)
ns = [len(df) for df in result.values()]
print("years per ticker: min", min(ns), "median", int(np.median(ns)), "max", max(ns))
for col in TAG_LISTS:
    cov = sum(1 for df in result.values() if df[col].notna().sum() >= 8)
    print(f"  {col}: {cov} tickers with >=8 annual values")
