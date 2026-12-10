"""Chart for the r129 ShortInterest note page, modeled on r76's make_chart.py:
cumulative net value (log axis) + drawdown, bear months shaded, split line.
Asserts end equity / max DD / bear months match the catalog result numbers."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

eq = pd.read_csv("equity_monthly_shortinterest.csv", parse_dates=["date"])
cat = json.load(open("catalog_new.json"))
r129 = next(i for i in cat["ideas"] if i["id"] == "r129-shortinterest")
res = r129["result"]
assert abs(eq["strategy_equity"].iloc[-1] - 1 - float(res["strategy"].strip("%")) / 100) < 0.002, eq["strategy_equity"].iloc[-1]
assert abs(eq["spy_equity"].iloc[-1] - 1 - float(res["baseline"].strip("%")) / 100) < 0.002
assert abs(float(res["max_dd"].strip("%")) / 100 - (lambda e: float(np.min(e / np.maximum.accumulate(e) - 1)))(eq["strategy_equity"].values)) < 0.002
assert int(eq["bear"].sum()) == res["segments"]["bear"]["n"] == 25

split_date = pd.Timestamp("2020-01-31")  # split=168 -> first holdout month 2020-02; line at last screen month
dates = eq["date"]
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True,
                               gridspec_kw={"height_ratios": [3, 1], "hspace": 0.08})
# bear shading
in_bear = False
start = None
for i, b in enumerate(eq["bear"].values):
    if b and not in_bear:
        start = dates.iloc[i]; in_bear = True
    if in_bear and (not b or i == len(eq) - 1):
        end = dates.iloc[i]
        ax1.axvspan(start, end, color="gray", alpha=0.18, lw=0)
        ax2.axvspan(start, end, color="gray", alpha=0.18, lw=0)
        in_bear = False
ax1.plot(dates, eq["strategy_equity"], label="ShortInterest (net, 10bp/mo + borrow)", lw=1.6)
ax1.plot(dates, eq["spy_equity"], label="SPY buy-and-hold", lw=1.2, color="gray")
ax1.axvline(split_date, color="black", ls="--", lw=1)
ax1.set_yscale("log")
ax1.set_ylabel("Cumulative net value ($1 →)")
ax1.set_title("ShortInterest L/S vs SPY, 2006-01 to 2025-12 (log scale; shaded = bear months)")
ax1.legend(loc="upper left", fontsize=9)
ax1.grid(True, alpha=0.3)
# drawdown
for col, label, color in (("strategy_equity", "ShortInterest", "C0"), ("spy_equity", "SPY", "gray")):
    e = eq[col].values
    dd = e / np.maximum.accumulate(e) - 1
    ax2.plot(dates, dd * 100, label=label, lw=1.2, color=color)
ax2.axvline(split_date, color="black", ls="--", lw=1)
ax2.set_ylabel("Drawdown (%)")
ax2.set_xlabel("Month")
ax2.legend(loc="lower left", fontsize=9)
ax2.grid(True, alpha=0.3)
ax2.xaxis.set_major_locator(mdates.YearLocator(2))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.tight_layout()
import os
os.makedirs("note_shortinterest/assets", exist_ok=True)
fig.savefig("note_shortinterest/assets/equity.png", dpi=130)
print("wrote note_shortinterest/assets/equity.png")
print("end equity strat/spy:", round(eq["strategy_equity"].iloc[-1], 3), round(eq["spy_equity"].iloc[-1], 3))
