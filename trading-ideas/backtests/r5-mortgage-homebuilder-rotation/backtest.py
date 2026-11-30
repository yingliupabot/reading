"""r5-mortgage-homebuilder-rotation 回测（动手前定死的主规格）。

主规格：
  信号（周度）：30 年期抵押贷款利率（FRED MORTGAGE30US，周度，1971 起全量可拉）
    过去 12 周变化 > +0.25pp -> 下周持 SPY（低配 XHB）；否则下周持 XHB（超配）。
  执行：周五收盘信号、下周持有；周收益 = 持仓 ETF 周收益。
  成本：每次切换扣 10bps（卖出一边 + 买入一边，各 5bps），切换周收益中扣除。
  Sharpe：rf=0，周收益 mean/std * sqrt(52)。
  窗口：XHB 上市起 2006-02 -> 2026-10（约 20 年，周频，含 2008/2020/2022 熊市）。
  分割：按周序号切前 80% 筛选段 / 后 20% 留出段，事前固定。
  熊市段：周度 SPY 收盘价较此前最高收盘价回撤 >= 20% 的周，合并计算。
  过关：筛选段与留出段各自同时满足 相对门（策略 >= 同期 SPY + 0.5）
    与绝对门（>0.6），且熊市段策略 Sharpe >= SPY 熊市段 Sharpe；
    同时报告 vs XHB buy-hold（catalog 原 claim 基准）。
"""
import json
import numpy as np
import pandas as pd
import yfinance as yf
from pathlib import Path

HERE = Path(__file__).parent
mort = pd.read_csv(HERE / "MORTGAGE30US.csv", parse_dates=["observation_date"]).set_index("observation_date").sort_index()["MORTGAGE30US"]
px = yf.download(["XHB", "SPY"], start="2006-01-01", end="2026-11-01", auto_adjust=True, progress=False)["Close"].dropna()
px.to_csv(HERE / "prices_daily.csv")
wk_px = px.resample("W-FRI").last().dropna()
wk_mort = mort.resample("W-FRI").last().dropna()
df = pd.DataFrame({"mort": wk_mort}).join(wk_px, how="inner").dropna()
df["rXHB"] = df["XHB"].pct_change()
df["rSPY"] = df["SPY"].pct_change()
df["mort_chg_12w"] = df["mort"] - df["mort"].shift(12)
# signal at week t: 1 = hold XHB next week, 0 = hold SPY next week
df["pos_next"] = np.where(df["mort_chg_12w"] > 0.25, 0, 1)
df["held"] = df["pos_next"].shift(1)  # held during week t = signal at t-1
df = df.dropna(subset=["held", "rXHB", "rSPY"])
df["held"] = df["held"].astype(int)
df["switch"] = df["held"].diff().fillna(0).abs()
df["strat_ret"] = df["held"] * df["rXHB"] + (1 - df["held"]) * df["rSPY"] - 0.0010 * df["switch"]
df["strat_ret_nocost"] = df["held"] * df["rXHB"] + (1 - df["held"]) * df["rSPY"]


def sharpe(r):
    return float(r.mean() / r.std() * np.sqrt(52)) if r.std() > 0 else 0.0


def stats_for(name, sub):
    peak = sub["SPY"].cummax()
    bear = (sub["SPY"] / peak - 1) <= -0.20
    # bear mask must use full-history peak, not segment peak: recomputed by caller for full; here segment peak is an approximation noted in output
    out = {
        "n_weeks": int(len(sub)),
        "strategy_ret_%": round(100 * float((1 + sub["strat_ret"]).prod() - 1), 2),
        "xhb_ret_%": round(100 * float((1 + sub["rXHB"]).prod() - 1), 2),
        "spy_ret_%": round(100 * float((1 + sub["rSPY"]).prod() - 1), 2),
        "sharpe_strategy": round(sharpe(sub["strat_ret"]), 3),
        "sharpe_xhb": round(sharpe(sub["rXHB"]), 3),
        "sharpe_spy": round(sharpe(sub["rSPY"]), 3),
        "effective_gate_spy": round(max(0.6, sharpe(sub["rSPY"]) + 0.5), 3),
        "pass_vs_spy": bool(sharpe(sub["strat_ret"]) >= sharpe(sub["rSPY"]) + 0.5 and sharpe(sub["strat_ret"]) > 0.6),
        "pass_vs_xhb": bool(sharpe(sub["strat_ret"]) >= sharpe(sub["rXHB"]) + 0.5 and sharpe(sub["strat_ret"]) > 0.6),
        "n_switches": int(sub["switch"].sum()),
        "pct_weeks_in_xhb": round(100 * float(sub["held"].mean()), 1),
    }
    return out


# full-history bear mask (running peak over full window)
full_peak = df["SPY"].cummax()
full_bear = (df["SPY"] / full_peak - 1) <= -0.20

def bear_stats(sub, mask):
    return {
        "bear_weeks": int(mask.sum()),
        "bear_sharpe_strategy": round(sharpe(sub.loc[mask, "strat_ret"]), 3) if mask.sum() > 1 else None,
        "bear_sharpe_spy": round(sharpe(sub.loc[mask, "rSPY"]), 3) if mask.sum() > 1 else None,
        "bear_sharpe_xhb": round(sharpe(sub.loc[mask, "rXHB"]), 3) if mask.sum() > 1 else None,
        "bear_pass_vs_spy": bool(sharpe(sub.loc[mask, "strat_ret"]) >= sharpe(sub.loc[mask, "rSPY"])) if mask.sum() > 1 else False,
    }

n = len(df)
cut = int(0.8 * n)
sel, hold = df.iloc[:cut], df.iloc[cut:]
res = {
    "window": f"{df.index[0].date()} -> {df.index[-1].date()}",
    "split": {"selection": f"{sel.index[0].date()} -> {sel.index[-1].date()}",
              "holdout": f"{hold.index[0].date()} -> {hold.index[-1].date()}", "cut_index": int(cut)},
    "full": stats_for("full", df),
    "selection": stats_for("selection", sel),
    "holdout": stats_for("holdout", hold),
    "full_bear": bear_stats(df, full_bear),
    "selection_bear": bear_stats(sel, full_bear.iloc[:cut]),
    "holdout_bear": bear_stats(hold, full_bear.iloc[cut:]),
    "max_dd_strategy_%": round(100 * float((((1 + df["strat_ret"]).cumprod() / (1 + df["strat_ret"]).cumprod().cummax()) - 1).min()), 2),
    "max_dd_xhb_%": round(100 * float((((1 + df["rXHB"]).cumprod() / (1 + df["rXHB"]).cumprod().cummax()) - 1).min()), 2),
    "max_dd_spy_%": round(100 * float((((1 + df["rSPY"]).cumprod() / (1 + df["rSPY"]).cumprod().cummax()) - 1).min()), 2),
    "nocost_sharpe_strategy_full": round(sharpe(df["strat_ret_nocost"]), 3),
}
print(json.dumps(res, indent=2, ensure_ascii=False))
(HERE / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
df.to_csv(HERE / "weekly.csv")
