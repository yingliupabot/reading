"""Connors RSI-2 拉长窗口重测（2026-10-31 日报重筛项 a）。

规则（与 sweeps/candidates/rsi2-connors/generate_signals.py 完全一致）：
  entry: Wilder RSI(2) < 10 且 收盘价 > SMA(200) -> 多头
  exit : 收盘价 > SMA(5) -> 平仓；其余保持上一状态；预热期信号 0。
执行：信号日收盘执行、下一交易日生效（held = pos.shift(1)），与原 sweep 一致。
成本：单边 5bps。held 变化当日（进入首日 / 退出首日）各扣 0.0005，
  每笔往返合计 10bps；日收益 = held*bh_ret - 0.0005*|dheld|（变化日）。
Sharpe：rf=0，日收益 mean/std * sqrt(252)，与原口径一致。

动手前定死的规则（不许事后挑段）：
  窗口：SPY 全历史 1993-01-29 -> 2026-10-30（yfinance auto_adjust 收盘价，
    含分红再投资；原 2020-2026 文件为未调整口径附近值，相关系数 ~1.0，
    故长窗口数字与原文件口径不逐点可比，此处以 auto_adjust 为准）。
  筛选/留出分割：按交易日序号切前 80% / 后 20%，cut = int(0.8*n)，
    筛选段 = 前 cut 日，留出段 = 其余日。分割点由代码算出、事前固定。
  熊市段：当日 SPY 收盘价较此前（含当日）最高收盘价回撤 >= 20% 的交易日，
    合并计算该子集的日收益 Sharpe（熊市段 Sharpe 不低于同期 SPY 熊市段 Sharpe）。
  过关：筛选段与留出段各自同时满足 相对门（策略 >= 同期 SPY + 0.5）
    与绝对门（策略 > 0.6），且熊市段策略 Sharpe >= SPY 熊市段 Sharpe。
    全窗口数字只报告、不作过关依据。
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "SPY_long.csv"
COST = 0.0005
TRADING_DAYS = 252


def wilder_rsi(close: pd.Series, n: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = pd.Series(np.nan, index=close.index)
    avg_loss = pd.Series(np.nan, index=close.index)
    avg_gain.iloc[n] = gain.iloc[1:n + 1].mean()
    avg_loss.iloc[n] = loss.iloc[1:n + 1].mean()
    for i in range(n + 1, len(close)):
        avg_gain.iloc[i] = (avg_gain.iloc[i - 1] * (n - 1) + gain.iloc[i]) / n
        avg_loss.iloc[i] = (avg_loss.iloc[i - 1] * (n - 1) + loss.iloc[i]) / n
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def sharpe(r: pd.Series) -> float:
    s = r.std()
    return float(r.mean() / s * np.sqrt(TRADING_DAYS)) if s > 0 else 0.0


def seg_stats(name, strat, bh, bear_mask):
    out = {
        "n_days": int(len(strat)),
        "strategy_ret_%": round(100 * float((1 + strat).prod() - 1), 2),
        "spy_ret_%": round(100 * float((1 + bh).prod() - 1), 2),
        "sharpe_strategy": round(sharpe(strat), 3),
        "sharpe_spy": round(sharpe(bh), 3),
        "effective_gate": round(max(0.6, sharpe(bh) + 0.5), 3),
        "pass_relative": bool(sharpe(strat) >= sharpe(bh) + 0.5),
        "pass_absolute": bool(sharpe(strat) > 0.6),
    }
    out["pass_both"] = bool(out["pass_relative"] and out["pass_absolute"])
    # bear / non-bear within this segment
    b = bear_mask
    out["bear_days"] = int(b.sum())
    out["bear_sharpe_strategy"] = round(sharpe(strat[b]), 3) if b.sum() > 1 else None
    out["bear_sharpe_spy"] = round(sharpe(bh[b]), 3) if b.sum() > 1 else None
    out["bear_pass"] = bool(sharpe(strat[b]) >= sharpe(bh[b])) if b.sum() > 1 else False
    nb = ~b
    out["nonbear_sharpe_strategy"] = round(sharpe(strat[nb]), 3)
    out["nonbear_sharpe_spy"] = round(sharpe(bh[nb]), 3)
    return out


def main():
    df = pd.read_csv(DATA, parse_dates=["Date"]).set_index("Date").sort_index()
    close = df["Close"]
    rsi2 = wilder_rsi(close, 2)
    sma200 = close.rolling(200).mean()
    sma5 = close.rolling(5).mean()
    state = np.zeros(len(df), dtype=int)
    for i in range(len(df)):
        if i > 0:
            state[i] = state[i - 1]
        if pd.notna(rsi2.iloc[i]) and pd.notna(sma200.iloc[i]) and pd.notna(sma5.iloc[i]):
            if rsi2.iloc[i] < 10 and close.iloc[i] > sma200.iloc[i]:
                state[i] = 1
            elif close.iloc[i] > sma5.iloc[i]:
                state[i] = 0
    pos = pd.Series(state, index=df.index)
    bh_ret = close.pct_change().fillna(0)
    held = pos.shift(1).fillna(0).astype(int)
    dheld = held.diff().fillna(0).abs()
    strat_ret = held * bh_ret - COST * dheld
    strat_ret_nocost = held * bh_ret

    # max drawdown (costed equity)
    strat_eq = (1 + strat_ret).cumprod()
    bh_eq = (1 + bh_ret).cumprod()
    max_dd = float(((strat_eq - strat_eq.cummax()) / strat_eq.cummax()).min())
    bh_dd = float(((bh_eq - bh_eq.cummax()) / bh_eq.cummax()).min())

    # trades: held segments
    h = held.to_numpy()
    n_trades = int(((np.diff(np.r_[0, h]) == 1)).sum())

    # bear mask: drawdown from running peak >= 20%
    peak = close.cummax()
    dd = close / peak - 1
    bear = dd <= -0.20

    n = len(df)
    cut = int(0.8 * n)
    sel = slice(0, cut)
    hold = slice(cut, None)

    result = {
        "window": f"{df.index[0].date()} -> {df.index[-1].date()}",
        "n_days": int(n),
        "split": {
            "cut_index": int(cut),
            "selection": f"{df.index[0].date()} -> {df.index[cut-1].date()}",
            "holdout": f"{df.index[cut].date()} -> {df.index[-1].date()}",
        },
        "n_trades_full": n_trades,
        "max_dd_strategy_%": round(100 * max_dd, 2),
        "max_dd_spy_%": round(100 * bh_dd, 2),
        "full": seg_stats("full", strat_ret, bh_ret, bear),
        "selection": seg_stats("selection", strat_ret.iloc[sel], bh_ret.iloc[sel], bear.iloc[sel]),
        "holdout": seg_stats("holdout", strat_ret.iloc[hold], bh_ret.iloc[hold], bear.iloc[hold]),
        "full_nocost_sharpe_strategy": round(sharpe(strat_ret_nocost), 3),
        "bear_days_full": int(bear.sum()),
        "bear_episodes_note": "bear days are days with SPY drawdown from running peak >=20%, merged",
    }
    # also: entries per segment (approx by held transitions within segment)
    for label, sl in [("selection", sel), ("holdout", hold)]:
        hh = held.iloc[sl].to_numpy()
        result[label]["n_trades_in_segment"] = int(((np.diff(np.r_[0, hh]) == 1)).sum())
    print(json.dumps(result, indent=2, ensure_ascii=False))
    (HERE / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    # save series for audit
    pd.DataFrame({"close": close, "pos": pos, "held": held,
                  "strat_ret": strat_ret, "bh_ret": bh_ret,
                  "bear": bear}).to_csv(HERE / "series.csv")


if __name__ == "__main__":
    main()
