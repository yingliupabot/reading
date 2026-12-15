"""r364 Defense First 研读页的图。只读 monthly_r364.csv / analysis_r364.json / results_r364.json，不重算判定。
用法：python make_charts_r364.py [results_r364.json 路径]
"""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets"); os.makedirs(OUT, exist_ok=True)
for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    if os.path.exists(f): fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": ["Noto Sans CJK JP", "DejaVu Sans"], "font.size": 13, "axes.unicode_minus": False,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e6ea",
                     "grid.linewidth": 0.8, "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
                     "axes.titlesize": 15, "axes.titleweight": "bold", "legend.frameon": False})
d = pd.read_csv(os.path.join(HERE, "monthly_r364.csv")); A = json.load(open(os.path.join(HERE, "analysis_r364.json")))
RES = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "_work/backtests-2026-12-14/results_r364.json"))
x = pd.PeriodIndex(d.month, freq="M").to_timestamp("M"); s, b = d.strat_net_5bps.values, d.spy.values
CS, CB = "#0b6bcb", "#8a8f98"
COL = {"TLT": "#4c78a8", "GLD": "#e0a100", "DBC": "#8c564b", "UUP": "#2ca02c", "SPY": "#d62728"}
NAME = {"TLT": "TLT 长期美债", "GLD": "GLD 黄金", "DBC": "DBC 商品", "UUP": "UUP 美元", "SPY": "SPY 美股"}
split = x[int(len(d) * 0.7)]
def shade(ax):
    bm = d.bear.values.astype(bool); i = 0
    while i < len(bm):
        if bm[i]:
            j = i
            while j + 1 < len(bm) and bm[j + 1]: j += 1
            ax.axvspan(x[i] - pd.Timedelta(days=30), x[j], color="#f3c9c9", alpha=0.45, lw=0); i = j
        i += 1
def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(OUT, name), dpi=170); plt.close(fig); print("saved", name)
x0 = x[0] - pd.offsets.MonthEnd(1)
xe = pd.DatetimeIndex([x0]).append(x); es = np.concatenate([[1], np.cumprod(1 + s)]); eb = np.concatenate([[1], np.cumprod(1 + b)])

# 1 净值（对数轴）
fig, ax = plt.subplots(figsize=(10, 5.6)); shade(ax)
ax.plot(xe, es, color=CS, lw=2.4, label="Defense First（扣 5bps 成本）  期末 %.2f" % es[-1])
ax.plot(xe, eb, color=CB, lw=2.0, label="SPY 买入持有  期末 %.2f" % eb[-1])
ax.axvline(split, color="#444", ls="--", lw=1); ax.text(split, 8.2, " 留出段 →", fontsize=11, color="#444", va="top")
ax.set_yscale("log"); ax.set_yticks([0.6, 1, 2, 3, 5, 8]); ax.set_yticklabels(["0.6", "1", "2", "3", "5", "8"]); ax.set_ylim(0.55, 9)
ax.set_title("累计净值（1 美元变成多少，对数轴）  2008-06 → 2026-11"); ax.legend(loc="upper left")
ax.text(0.995, 0.02, "粉色 = SPY 月末回撤 ≥20% 的 25 个熊市月", transform=ax.transAxes, ha="right", fontsize=10.5, color="#666")
save(fig, "equity.png")

# 2 回撤
fig, ax = plt.subplots(figsize=(10, 4.6)); shade(ax)
ax.fill_between(xe, (eb / np.maximum.accumulate(eb) - 1) * 100, 0, color=CB, alpha=0.35, lw=0)
ax.plot(xe, (eb / np.maximum.accumulate(eb) - 1) * 100, color=CB, lw=1.6, label="SPY")
ax.plot(xe, (es / np.maximum.accumulate(es) - 1) * 100, color=CS, lw=2.2, label="Defense First")
ax.set_ylabel("距前高 %"); ax.set_title("回撤（月末净值，起点也算峰值）"); ax.legend(loc="lower right")
save(fig, "drawdown.png")

# 3 逐年
Y = A["yearly"]; yy = np.arange(len(Y)); fig, ax = plt.subplots(figsize=(10, 5.2))
ax.bar(yy - 0.2, [r["strat"] * 100 for r in Y], 0.4, color=CS, label="Defense First")
ax.bar(yy + 0.2, [r["spy"] * 100 for r in Y], 0.4, color=CB, label="SPY")
ax.set_xticks(yy); ax.set_xticklabels([r["year"][2:] + ("*" if r["n"] < 12 else "") for r in Y]); ax.axhline(0, color="#333", lw=0.8)
ax.set_ylabel("当年累计收益 %"); ax.set_title("逐年收益（* 2008 只有 6–12 月，2026 只到 11 月）"); ax.legend(loc="upper left"); ax.grid(axis="x", visible=False)
save(fig, "yearly.png")

# 4 持仓堆叠
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 7.4), gridspec_kw={"height_ratios": [3, 1.5]}, sharex=True)
order = ["SPY", "TLT", "GLD", "DBC", "UUP"]
a1.stackplot(x, [d["w_" + c].values * 100 for c in order], colors=[COL[c] for c in order], labels=[NAME[c] for c in order], step="mid", lw=0)
a1.set_ylim(0, 100); a1.set_ylabel("权重 %"); a1.set_title("每月持仓构成（SPY 在最下面，红色）"); a1.grid(False)
a1.legend(loc="upper center", ncol=5, fontsize=10.5, bbox_to_anchor=(0.5, -0.02), handlelength=1.2, columnspacing=1.0)
a2.fill_between(x, d.w_SPY.values * 100, step="mid", color=COL["SPY"], alpha=0.85, lw=0)
a2.set_ylim(0, 105); a2.set_yticks([0, 30, 60, 100]); a2.set_ylabel("SPY 权重 %"); a2.set_title("单看 SPY 仓位（平均 %.0f%%）" % (d.w_SPY.mean() * 100), fontsize=13)
save(fig, "weights.png")

# 5 持有月数占比
H = A["holdings"]; fig, ax = plt.subplots(figsize=(10, 4.8)); yy = np.arange(len(order))
ax.barh(yy + 0.2, [H[c]["pct_months_held"] * 100 for c in order], 0.4, color=[COL[c] for c in order], label="被持有的月份占比")
ax.barh(yy - 0.2, [H[c]["avg_weight"] * 100 for c in order], 0.4, color=[COL[c] for c in order], alpha=0.45, label="平均权重")
for i, c in enumerate(order):
    ax.text(H[c]["pct_months_held"] * 100 + 1, i + 0.2, "%.0f%% 的月份（%d/222）" % (H[c]["pct_months_held"] * 100, H[c]["months_held"]), va="center", fontsize=11.5)
    ax.text(H[c]["avg_weight"] * 100 + 1, i - 0.2, "平均权重 %.1f%%" % (H[c]["avg_weight"] * 100), va="center", fontsize=11.5, color="#555")
ax.set_yticks(yy); ax.set_yticklabels([NAME[c] for c in order]); ax.invert_yaxis(); ax.set_xlim(0, 135); ax.set_xticks([0, 25, 50, 75, 100])
ax.set_title("各资产：多少个月被持有（深色）、平均占多少仓位（浅色）"); ax.grid(axis="y", visible=False)
save(fig, "holding_share.png")

# 6 压力时段放大
fig, axs = plt.subplots(1, 3, figsize=(10, 4.4))
for ax, (nm, e) in zip(axs, A["episodes"].items()):
    m = ((d.month >= e["from"]) & (d.month <= e["to"])).values; xs = x[m]
    xs = pd.DatetimeIndex([xs[0] - pd.offsets.MonthEnd(1)]).append(xs)
    ax.plot(xs, np.concatenate([[1], np.cumprod(1 + s[m])]), color=CS, lw=2.4, marker="o", ms=3.5)
    ax.plot(xs, np.concatenate([[1], np.cumprod(1 + b[m])]), color=CB, lw=2.0, marker="o", ms=3.5)
    ax.axhline(1, color="#333", lw=0.7); ax.set_title(nm.split(" ")[1].split("（")[0] + "\n" + e["from"] + " → " + e["to"], fontsize=12.5)
    ax.text(0.04, 0.05, "策略 %+.1f%%\nSPY %+.1f%%" % (e["strat_cum"] * 100, e["spy_cum"] * 100), transform=ax.transAxes, fontsize=11.5, va="bottom")
    ax.tick_params(axis="x", labelrotation=35, labelsize=9.5); ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(interval=3 if e["n"] > 6 else 1))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%y-%m"))
axs[0].plot([], [], color=CS, lw=2.4, label="Defense First"); axs[0].plot([], [], color=CB, lw=2, label="SPY"); axs[0].legend(loc="upper right", fontsize=10.5)
fig.suptitle("三段压力时期放大（期初净值 = 1，月末点）", fontsize=14.5, fontweight="bold")
save(fig, "episodes.png")

# 7 滚动 36 个月
R = A["rolling36"]; xr = pd.PeriodIndex(R["end_months"], freq="M").to_timestamp("M")
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
ra = np.array(R["alpha_annual"]) * 100
a1.plot(xr, ra, color=CS, lw=2.2); a1.fill_between(xr, ra, 0, where=ra < 0, color="#d62728", alpha=0.3, lw=0); a1.axhline(0, color="#333", lw=0.8)
a1.axvline(split, color="#444", ls="--", lw=1); a1.set_ylabel("年化 alpha %"); a1.set_title("滚动 36 个月 alpha（对 SPY 回归，年化）")
a2.plot(xr, R["sharpe"], color=CS, lw=2.2, label="Defense First"); a2.plot(xr, R["spy_sharpe"], color=CB, lw=1.9, label="SPY")
a2.axhline(0, color="#333", lw=0.8); a2.axvline(split, color="#444", ls="--", lw=1); a2.set_title("滚动 36 个月 Sharpe（rf=0）"); a2.legend(loc="upper left", ncol=2)
save(fig, "rolling36.png")

# 8 成本敏感性
C = A["cost_sensitivity"]; bp = [0, 5, 10, 20, 30, 50]; fig, ax = plt.subplots(figsize=(10, 4.8))
ax.plot(bp, [C[str(q)]["t_gate"] for q in bp], color=CS, lw=2.4, marker="o", label="全窗口 alpha t（OLS 与 NW 取小）")
ax.plot(bp, [C[str(q)]["holdout_t"] for q in bp], color="#e0a100", lw=2.2, marker="s", label="留出段 alpha t")
for yv, lab, cc in ((RES["win_threshold"], "win 门 %.2f" % RES["win_threshold"], "#2ca02c"), (3.0, "暂定 3.0", "#888"), (2.0, "候选 2.0", "#d62728"), (1.0, "留出段门 1.0", "#e0a100")):
    ax.axhline(yv, color=cc, ls="--", lw=1.1); ax.text(51.5, yv + 0.04, lab, va="bottom", fontsize=10.5, color=cc)
for q in (5, 10, 20): ax.annotate("%.2f" % C[str(q)]["t_gate"], (q, C[str(q)]["t_gate"]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=11)
ax.set_xlim(-2, 60); ax.set_ylim(0.5, 4); ax.set_xticks(bp); ax.set_xlabel("单边成本 bps（5/10/20 是主回测的三档；0/30/50 本页另算）"); ax.set_title("成本加到多少，t 值掉到哪")
ax.legend(loc="lower left", fontsize=11)
save(fig, "cost.png")

# 9 2022 年逐月：各资产贡献
m22 = d[d.month.str[:4] == "2022"].reset_index(drop=True); fig, ax = plt.subplots(figsize=(10, 6.0)); xx = np.arange(12)
pos = np.zeros(12); neg = np.zeros(12)
for c in ["SPY", "TLT", "GLD", "DBC", "UUP"]:
    v = (m22["w_" + c] * m22["ret_" + c]).values * 100
    ax.bar(xx, np.where(v > 0, v, 0), 0.62, bottom=pos, color=COL[c], label=NAME[c]); pos += np.where(v > 0, v, 0)
    ax.bar(xx, np.where(v < 0, v, 0), 0.62, bottom=neg, color=COL[c]); neg += np.where(v < 0, v, 0)
ax.plot(xx, m22.spy.values * 100, color="#111", lw=0, marker="D", ms=6, label="SPY 当月收益（对照）")
ax.axhline(0, color="#333", lw=0.8); ax.set_xticks(xx); ax.set_xticklabels(["%d月" % (i + 1) for i in range(12)]); ax.set_ylabel("对组合当月收益的贡献 %")
ax.set_title("2022 年：每个月的收益来自哪个资产（权重 × 当月收益，成本前）"); ax.legend(ncol=3, fontsize=10.5, loc="upper center", bbox_to_anchor=(0.5, -0.09)); ax.grid(axis="x", visible=False)
save(fig, "y2022.png")
