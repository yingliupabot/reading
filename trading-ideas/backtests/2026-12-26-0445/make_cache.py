"""2026-12-26（claude，0445 PT）标普 500 历史名单的日线面板和行业表，存成 _work/panel.pkl、_work/sectors.csv。用法：python3 make_cache.py _work"""
import io, os, subprocess, sys
import pandas as pd
W = sys.argv[1]
SEC = {"Financials", "Information Technology", "Consumer Discretionary", "Industrials", "Health Care", "Energy", "Consumer Staples", "Materials", "Real Estate",
       "Utilities", "Communication Services", "Telecommunication Services", "Telecommunications Services"}
mem = pd.read_parquet(os.path.join(W, "data/sp/membership_intervals.parquet"))
keep = set(mem[mem.end.isna() | (mem.end > "2004-06-01")].ticker) | {"SPY"}
cols = ["open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits"]
p = pd.read_parquet(os.path.join(W, "data/sp/prices.parquet"), columns=["date", "ticker"] + cols, filters=[("date", ">=", pd.Timestamp("2003-06-01"))])
p = p[p.ticker.isin(keep)]
days = p[(p.ticker == "SPY") & p.adj_close.notna()].date.sort_values().values
pd.to_pickle({k: p.pivot(index="date", columns="ticker", values=k).reindex(days).sort_index() for k in cols}, os.path.join(W, "panel.pkl"))
g = lambda *a: subprocess.run(["git", "-C", os.path.join(W, "s-and-p-500-companies")] + list(a), capture_output=True, text=True).stdout
rows = []
for l in g("log", "--reverse", "--format=%h %ad", "--date=short", "--", "data/constituents.csv").split("\n"):
    if not l:
        continue
    h, d = l.split()
    try:
        x = pd.read_csv(io.StringIO(g("show", h + ":data/constituents.csv")))
    except Exception:
        continue
    sy = [c for c in x.columns if "ymbol" in c or "icker" in c]
    for c in x.columns:
        if sy and x[c].astype(str).str.strip().isin(SEC).mean() > 0.9:
            rows.append(pd.DataFrame({"date": d, "sym": x[sy[0]].astype(str).str.replace(".", "-", regex=False), "sector": x[c].astype(str).str.strip()})); break
z = pd.concat(rows).drop_duplicates(["sym", "sector"]); z.to_csv(os.path.join(W, "sectors.csv"), index=False)
print(len(days), str(days[0])[:10], str(days[-1])[:10], "行业：", z.sym.nunique(), "只，", z.date.min(), "起")
