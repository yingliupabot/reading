"""2026-12-15 13:11 PT 现金利息口径更正：r493 (quant-100 096) 按散户口径重跑。

旧口径（backtests/2026-12-15/backtest_batch1.py 的 finish()）：
    CASH = max(0, 1 - 净敞口) = max(0, 1 - sum(w))        # 做空回款也按国库券利率计息
新口径（2026-12-15 用户批准）：
    CASH = max(0, 1 - 多头敞口) = max(0, 1 - sum(max(w,0)))  # 做空回款 rebate = 0
借券费下限 0.5%/年不变；纯多头策略两种口径完全相同。

主流程不变：复用 backtests/2026-12-15/ 的规则、common_bt.strat_daily、gate.evaluate
（n_eff=450，5/10/20bps，月度 70/30）。只替换 finish()。
用法：python3 rerun_q096_cash_long.py           # 需要 ../2026-12-15/_work/ 里的数据缓存
这是看过结果之后的口径更正，不是新的预注册试验；规则、参数、窗口、分割点一律不动。
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROUND = os.path.join(os.path.dirname(HERE), "2026-12-15")
sys.path.insert(0, ROUND)
os.chdir(ROUND)
import numpy as np, pandas as pd
import common_bt, backtest_batch1 as b1, backtest_batch3 as b3


def finish_net(w):      # 旧口径，原样照抄，供对照
    w = w.copy(); s = w.drop(columns=["CASH"]).sum(axis=1)
    w["CASH"] = (1 - s).clip(lower=0); return w


def finish_long(w):     # 新口径
    w = w.copy(); s = w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"] = (1 - s).clip(lower=0); return w


def write_here(name, out, meta):
    out = dict(out); out["meta"] = meta
    with open(os.path.join(HERE, name), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, default=str); f.write("\n")
    print("wrote", name)


def run(name, finish, tag):
    b1.finish = finish; b3.finish = finish
    captured = {}
    def cap_write(fname, out, meta):
        meta = dict(meta); meta["cash_convention"] = tag
        captured["out"] = out
        write_here(fname.replace(".json", "_cash_%s.json" % tag), out, meta)
    b1.write_results = cap_write
    out = b1.run_one(name)
    freq, fn = b1.RULES[name]; w, dec = fn()
    w = w.loc[pd.DatetimeIndex(dec)]; w = w[w.index >= "2005-12-01"]
    risky = w.drop(columns=["CASH"])
    inv = risky.abs().sum(axis=1) > 1e-9; w = w.loc[inv.idxmax():]; risky = w.drop(columns=["CASH"])
    expo = {"avg_gross": float(risky.abs().sum(axis=1).mean()),
            "avg_net": float(risky.sum(axis=1).mean()),
            "avg_long": float(risky.clip(lower=0).sum(axis=1).mean()),
            "avg_short": float((-risky.clip(upper=0)).sum(axis=1).mean()),
            "avg_cash_weight": float(w["CASH"].mean())}
    return out, expo


if __name__ == "__main__":
    summary = {}
    for name in ("q096", "q099"):          # q099 = 纯多头对照，两口径必须逐位相同
        for tag, fin in (("net", finish_net), ("long", finish_long)):
            out, expo = run(name, fin, tag)
            f, h = out["full"], out["holdout"]
            summary["%s_%s" % (name, tag)] = {
                "tier": out["tier"], "reason": out["reason"], "label": out.get("label"),
                "alpha_ann": f["alpha_annual"], "t_ols": f["t_ols"], "t_nw": f["t_nw"], "t_gate": f["t_gate"],
                "beta": f["beta"], "corr": f.get("corr"),
                "holdout_alpha_ann": h["alpha_annual"], "holdout_t": h["t_gate"],
                "holdout_sharpe": out["segments"]["holdout"]["sharpe"],
                "cost_sensitivity": out.get("cost_sensitivity"),
                "cum": out["cumulative"], "ann": out["annualized"], "maxdd": out["max_drawdown"],
                "sharpe_full": out["segments"]["full"]["sharpe"], "exposure": expo}
    same = all(abs(summary["q099_net"][k] - summary["q099_long"][k]) < 1e-12
               for k in ("alpha_ann", "t_ols", "t_nw", "holdout_t", "sharpe_full"))
    summary["long_only_control_identical"] = bool(same)
    with open(os.path.join(HERE, "summary_cash_convention.json"), "w") as f:
        json.dump(summary, f, indent=1, ensure_ascii=False, default=str); f.write("\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False, default=str))
