"""2026-12-18：跑 r679c 和等权诊断。用法：python3 run_r679c.py"""
import warnings; warnings.filterwarnings("ignore")
import xs_engine as xe, common_run as cr
from backtest_batch1 import Ctx
from backtest_batch2 import run_low
C, mem = xe.load_panel(); reb = cr.rebalance_positions(C.index)
for k, o in run_low(Ctx(C, mem), reb).items():
    f = o["full"]; h = o["holdout"]
    print(k, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
          "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "HO sharpe", round(o["segments"]["holdout"]["sharpe"], 2), "tier", o["tier"])
