"""批1：美债月末最后 3 个交易日（Hartley & Schwarz 2019）。规则见 PRE_REGISTER_batch1.md。"""
import numpy as np, pandas as pd
import lib, gate


def month_end_weights(t, k=3):
    c, _, raw = lib.etf([t]); idx = c.index
    # 收益日 = 每月最后 k 个交易日。次日收盘成交：第 i 天的权重吃第 i+2 天的收益 → 权重写在收益日前两天。
    # 最后一个月没走完（2026-12-23），用纽交所日历：12 月还有 24、28、29、30、31 日，所以 12-23 不在最后 3 天。
    m = pd.Series(idx.to_period("M"), idx); rank = m.groupby(m.values).cumcount(ascending=False)
    hit = ((rank < k) & (m != idx[-1].to_period("M"))).values
    w = np.zeros(len(idx)); w[:-2] = hit[2:]
    return pd.DataFrame({t: w}, index=idx), float(raw.loc["2006":, t].median())


if __name__ == "__main__":
  for name, t in (("r942-hartley-schwarz-tlt-last3", "TLT"), ("r943-hartley-schwarz-ief-last3", "IEF")):
    w, med = month_end_weights(t); cost = gate.ib_cost_bps(med, lib.spread(t))
    lib.judge_etf(name, w, "2019-08-31", "月频", cost_bps=[cost], extra={"median_raw_price": med})
