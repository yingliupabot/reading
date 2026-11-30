"""r19 EDGAR annual parser: extend r18 parse (same code, same point-in-time
rules) with two extra tags needed by r19 candidates:
  inv  InventoryNet (instant)
  rnd  ResearchAndDevelopmentExpense (flow)
Output: annual_r19.pkl {ticker: DataFrame indexed by fiscal year}.
Reuses r18 parse_edgar_r18.py functions via import of that module's file
(copy of the functions, since the original executes its main code on import).
"""
import json, os, sys, re, pickle, glob
import pandas as pd, numpy as np

os.chdir("_work/2026-11-15-daily-digging")

QRE = re.compile(r"^CY(\d{4})Q([1-4])(I?)$")
ARE = re.compile(r"^CY(\d{4})$")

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
    "inv": ["InventoryNet", "InventoryNetOfReserves", "InventoryNetCurrent"],
    "rnd": ["ResearchAndDevelopmentExpense"],
}

def annual_flow(units, avail):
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
    # r19 FIX (found by the independent recheck of r19-distress-oscore):
    # the old code took the FIRST 'I'-framed 10-K entry per year, which can
    # be a Q1/Q2/Q3 balance (e.g. NI ShortTermBorrowings CY2011Q1I, end
    # 2011-03-31; MAS Cash CY2012Q1I, end 2012-03-31). That both (a) used a
    # quarterly balance as the annual value and (b) poisoned the year's filed
    # date with the 10-Q filing date (2011-05-30), so latest_fy picked FY2011
    # at the June 2011 rebalance -- 8 months before the 10-K was filed
    # (lookahead). Fixed rule: per year, take the entry with the LATEST end
    # date (the fiscal year-end balance: Q4 for Dec-FY, Q2 for Jun-FY, ...).
    out = {}
    for unit, arr in units.items():
        for e in arr:
            if not e.get("frame") or e.get("form") != "10-K":
                continue
            m = QRE.match(e["frame"])
            if not m or not m.group(3):
                continue
            y = int(m.group(1))
            end = e.get("end", "")
            if y not in out or end > out[y][2]:
                av = availability(avail, "10-K", end, 60)
                out[y] = (float(e["val"]), av, end)
    return out

FLOW_TAGS = {"ebit", "cfo", "gp", "rev", "ni", "div", "shares_wa", "capex", "rnd"}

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
    """Merge fallback tags per year (priority order): the first-listed tag
    (RevenueFromContractWithCustomerExcludingAssessedTax) only exists
    post-ASC-606 (~2018); taking it alone discards FY2008-2015 revenue.
    r19 fix: per year, take the first tag that has a value that year."""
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

MERGED_TAGS = {"rev"}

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

with open("annual_r19.pkl", "wb") as f:
    pickle.dump(result, f)
print("tickers with annual series:", len(result), stats)
ns = [len(df) for df in result.values()]
print("years per ticker: min", min(ns), "median", int(np.median(ns)), "max", max(ns))
for col in TAG_LISTS:
    cov = sum(1 for df in result.values() if df[col].notna().sum() >= 8)
    print(f"  {col}: {cov} tickers with >=8 annual values")
# coverage of the two new tags by fiscal year (for first-rebalance decision)
for col in ["inv", "rnd"]:
    by_year = {}
    for df in result.values():
        for y in df.index:
            if pd.notna(df.at[y, col]):
                by_year[y] = by_year.get(y, 0) + 1
    print(col, "coverage by FY:", dict(sorted(by_year.items())))
