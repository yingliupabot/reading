"""r21 EDGAR annual parser (FIXED): end-date-year keying instead of SEC `frame`.
Fixes the frame-None gap for non-December fiscal-year filers (see
PRE_REGISTER_addendum_s5.md). Same tag lists / gates / filed logic as
parse_edgar_r19.py; only the year-keying changes:
  flow   : 10-K, fp=FY, group by end-date calendar year, latest filed wins.
  instant: 10-K, fp=FY, group by end-date calendar year, latest end wins
           (tie: latest filed).
Output: annual_r21.pkl {ticker: DataFrame indexed by fiscal year} with dda.
"""
import json, os, sys, re, pickle, glob
import pandas as pd, numpy as np

os.chdir("_work/2026-11-17-daily-digging")


def load_availability(cik):
    out = {}
    paths = [f"edgar_subs/CIK{cik}.json"] + sorted(glob.glob(f"edgar_subs/CIK{cik}-submissions-*.json"))
    for path in paths:
        if not os.path.exists(path):
            continue
        try:
            d = json.load(open(path))
        except Exception:
            continue
        rec = d.get("filings", {}).get("recent", {})
        for form, fd, rd in zip(rec.get("form", []), rec.get("filingDate", []),
                                rec.get("reportDate", [])):
            if form in ("10-Q", "10-K", "10-Q/A", "10-K/A") and rd:
                key = (form if form in ("10-Q", "10-K") else form[:4], rd)
                if key not in out or fd < out[key]:
                    out[key] = fd
    return out


def availability(avail, end, fallback_days=60):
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
    "inv": ["InventoryNet", "InventoryNetOfReserves", "InventoryNetCurrent"],
    "rnd": ["ResearchAndDevelopmentExpense"],
    "dda": ["DepreciationDepletionAndAmortization",
            "DepreciationAmortizationAndAccretionNet",
            "Depreciation"],
}
FLOW_TAGS = {"ebit", "cfo", "gp", "rev", "ni", "div", "shares_wa", "capex", "rnd", "dda"}
MERGED_TAGS = {"rev"}


def _year(end):
    try:
        return pd.Timestamp(end).year
    except Exception:
        return None


def annual_flow(units, avail):
    out = {}
    for unit, arr in units.items():
        for e in arr:
            if e.get("form") != "10-K" or e.get("fp") != "FY":
                continue
            y = _year(e.get("end", ""))
            if y is None:
                continue
            filed = e.get("filed", "")
            if y not in out or filed > out[y][3]:
                av = availability(avail, e.get("end", ""), 60)
                out[y] = (float(e["val"]), av, e.get("end", ""), filed)
    return {y: (v[0], v[1], v[2]) for y, v in out.items()}


def annual_instant(units, avail):
    out = {}
    for unit, arr in units.items():
        for e in arr:
            if e.get("form") != "10-K" or e.get("fp") != "FY":
                continue
            y = _year(e.get("end", ""))
            if y is None:
                continue
            end, filed = e.get("end", ""), e.get("filed", "")
            if y not in out or (end, filed) > (out[y][2], out[y][3]):
                av = availability(avail, end, 60)
                out[y] = (float(e["val"]), av, end, filed)
    return {y: (v[0], v[1], v[2]) for y, v in out.items()}


def pick_annual(g, tag_list, avail, col):
    fn = annual_flow if col in FLOW_TAGS else annual_instant
    for tag in tag_list:
        if tag not in g:
            continue
        s = fn(g[tag].get("units", {}), avail)
        if len(s) >= 8:
            return s
    return {}


def pick_annual_merged(g, tag_list, avail, col):
    fn = annual_flow if col in FLOW_TAGS else annual_instant
    merged = {}
    for tag in tag_list:
        if tag not in g:
            continue
        s = fn(g[tag].get("units", {}), avail)
        for y, v in s.items():
            if y not in merged:
                merged[y] = v
    return merged if len(merged) >= 8 else {}


cik_map = json.load(open("edgar_cik_map.json"))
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
    series = {col: (pick_annual_merged(g, tags, avail, col) if col in MERGED_TAGS
                     else pick_annual(g, tags, avail, col))
              for col, tags in TAG_LISTS.items()}
    years = sorted(set().union(*[set(s) for s in series.values()])) if any(series.values()) else []
    years = [y for y in years if y in series["assets"]]
    if len(years) < 8:
        stats["short"] += 1
        continue
    df = pd.DataFrame(index=pd.Index(years, name="fyear"))
    for col, s in series.items():
        df[col] = [s[y][0] if y in s else np.nan for y in years]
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

with open("annual_r21.pkl", "wb") as f:
    pickle.dump(result, f)
print("tickers with annual series:", len(result), stats)
ns = [len(df) for df in result.values()]
print("years per ticker: min", min(ns), "median", int(np.median(ns)), "max", max(ns))
for col in TAG_LISTS:
    cov = sum(1 for df in result.values() if df[col].notna().sum() >= 8)
    print(f"  {col}: {cov} tickers with >=8 annual values")
for col in ["ni", "ebit", "equity"]:
    by_year = {}
    for df in result.values():
        for y in df.index:
            if pd.notna(df.at[y, col]):
                by_year[y] = by_year.get(y, 0) + 1
    print(col, "coverage by FY:", dict(sorted(by_year.items())))
