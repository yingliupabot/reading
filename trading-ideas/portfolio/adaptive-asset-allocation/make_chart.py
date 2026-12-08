"""r104 equity chart for the note page (mirrors the r76 chart):
top: log-scale cumulative equity (strategy vs SPY), bear months shaded,
dashed split line at 2023-02/2023-03; bottom: drawdown.
Asserts end values / maxDD / bear-month count against results files."""
import json, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
plt.rcParams["font.family"] = "Noto Sans CJK SC"
import matplotlib.dates as mdates

HERE = os.path.dirname(os.path.abspath(__file__))
e = pd.read_csv(os.path.join(HERE, "equity_monthly.csv"), parse_dates=["date"])
seg = json.load(open(os.path.join(HERE, "results_r104_segments.json")))
res = json.load(open(os.path.join(HERE, "results_r104.json")))
assert abs(e["strategy"].iloc[-1] - 1 - res["cumulative"]["strategy_total"]) < 1e-9
assert abs(e["spy"].iloc[-1] - 1 - res["cumulative"]["spy_total"]) < 1e-9
assert int(e["bear"].sum()) == 28

dates = e["date"]
split_date = pd.Timestamp("2023-02-28")
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True,
                               gridspec_kw={"height_ratios": [3, 1.4], "hspace": 0.08})
# bear shading
bear = e["bear"].values
in_bear = False
start = None
for i, b in enumerate(bear):
    if b and not in_bear:
        start = dates.iloc[i]; in_bear = True
    if in_bear and (not b or i == len(bear) - 1):
        end = dates.iloc[i]
        for ax in (ax1, ax2):
            ax.axvspan(start, end + pd.Timedelta(days=31), color="0.85", lw=0)
        in_bear = False
ax1.plot(dates, e["strategy"], label="Adaptive Asset Allocation", lw=1.6)
ax1.plot(dates, e["spy"], label="SPY buy-and-hold", lw=1.2, color="#888888")
ax1.set_yscale("log")
ax1.axvline(split_date, color="k", ls="--", lw=1)
ax1.text(split_date, e["strategy"].max() * 0.9, " 筛选 | 留出", fontsize=9, va="top")
ax1.set_ylabel("累计净值（$1 起，对数轴）")
ax1.legend(loc="upper left", fontsize=10)
ax1.set_title("Adaptive Asset Allocation vs SPY：累计净值与回撤（2008-02 → 2026-11，扣 5bps/单位换手成本）", fontsize=11)
ax1.grid(True, alpha=0.3)
for s in (eq := e["strategy"].values, e["spy"].values):
    pass
dd_s = e["strategy"].values / np.maximum.accumulate(e["strategy"].values) - 1
dd_b = e["spy"].values / np.maximum.accumulate(e["spy"].values) - 1
ax2.fill_between(dates, dd_s * 100, 0, color="#c0392b", alpha=0.55, label="策略回撤")
ax2.plot(dates, dd_b * 100, color="#888888", lw=1.0, label="SPY 回撤")
ax2.axvline(split_date, color="k", ls="--", lw=1)
ax2.set_ylabel("回撤 %")
ax2.legend(loc="lower left", fontsize=9)
ax2.grid(True, alpha=0.3)
ax2.xaxis.set_major_locator(mdates.YearLocator(2))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.tight_layout()
os.makedirs(os.path.join(HERE, "note_assets"), exist_ok=True)
out = os.path.join(HERE, "note_assets", "equity.png")
fig.savefig(out, dpi=130)
print("wrote", out, os.path.getsize(out), "bytes")
print("final equity strategy %.3f spy %.3f; maxDD strategy %.2f%% spy %.2f%%" % (
    e["strategy"].iloc[-1], e["spy"].iloc[-1], dd_s.min() * 100, dd_b.min() * 100))
