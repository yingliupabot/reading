"""Build catalog_new.json: 2026-12-13 round. 44 tested + backlog additions."""
import json, glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "2026-12-12-daily-digging"))
# reuse notes_for/result_block without running its main
import importlib.util
spec = importlib.util.spec_from_file_location(
    "prev_build", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "2026-12-12-daily-digging", "build_catalog.py"))
prev = importlib.util.module_from_spec(spec); spec.loader.exec_module(prev)
notes_for, result_block = prev.notes_for, prev.result_block
HERE = os.path.dirname(os.path.abspath(__file__))
DATE = "2026-12-13"
CODE = "代码 backtests/2026-12-13/。"
FLAW_FACTOR = "官方因子序列非自建信号；真实换手未知，成本按每月双腿全换假设（10bp/月+借券0.5%/年），多空腿真实借券与冲击未计。"
ABANDON_BATCH = "放弃：换因子/主题即同批另一格，已整批全测；不单独抢救。"

# eid -> (title, source, source_name, url, claim, family, relatives, flaw, rescue, trials)
META = {}
def add(eid, *a): META[eid] = a

# batch1 q5/VME
for eid, fac, cn in [("r289-q5-factors","R_ROE","ROE 盈利"),("r302-q5-r-me","R_ME","ME 规模"),
                     ("r303-q5-r-ia","R_IA","IA 投资"),("r304-q5-r-eg","R_EG","EG 预期增长")]:
    add(eid, f"Hou-Xue-Zhang q5 {cn}因子（官方序列，月频多空）","paper","global-q.org q5 因子",
        "https://global-q.org/factors.html",
        f"q5 {fac} 三重排序多空月频持有，官方序列 100% 名义（r289 backlog 展开，4 因子整批）。",
        "q-factors",["r18-gpa-long","r289-q5-factors","r302-q5-r-me","r303-q5-r-ia","r304-q5-r-eg"],
        FLAW_FACTOR+" 数据止于 2025-12，陈旧约一年。",ABANDON_BATCH,4)
for eid, col, cn in [("r291-aqr-vme-factors","(VAL+MOM)/2","价值+动量等权复合"),
                     ("r305-vme-val","VAL","价值 Everywhere"),("r306-vme-mom","MOM","动量 Everywhere"),
                     ("r307-vme-val-ss","VAL^SS","价值·股票选择"),("r308-vme-mom-ss","MOM^SS","动量·股票选择"),
                     ("r309-vme-val-aa","VAL^AA","价值·资产配置"),("r310-vme-mom-aa","MOM^AA","动量·资产配置")]:
    add(eid, f"AQR VME {cn}因子（官方序列，月频多空）","paper","AQR VME 数据集",
        "https://www.aqr.com/Insights/Datasets/Value-and-Momentum-Everywhere-Factors-Monthly",
        f"Asness-Moskowitz-Pedersen {col} 跨资产多空月频持有，官方序列（r291 backlog 展开，6 复合列+等权复合整批；单资产列未测）。",
        "aqr-vme",["r281-aqr-qmj-us","r282-aqr-qmj-global","r283-aqr-hml-devil-us","r291-aqr-vme-factors"],
        FLAW_FACTOR+" VAL^AA/MOM^AA 只到 2025-01，复合列 2025-02 后只剩股票选择腿。",ABANDON_BATCH,7)
# batch2
add("r285-gld-gdx-johansen-pairs","Chan GLD/GDX Johansen 协整配对（书）","book","Chan《Algorithmic Trading》/QuantRocket 复刻",
    "https://www.quantrocket.com/blog/pairs-trading-still-viable",
    "trailing 252 日 Johansen 对冲比价差，20 日布林带 ±1σ 多空、回均值平仓。",
    "pairs-cointegration",["r15-gatev-pairs","r128-ewa-ewc-pairs"],
    "对冲比逐日变导致权重天天漂移、换手极高；GLD/GDX 协整关系本身不稳定。",
    "放弃：t 远离门且成本结构性高，降频改法收敛到已杀配对家族。",1)
add("r288-garch-vol-target-spy","GARCH 波动率目标 SPY（hmaquant）","blog","hmaquant 216 Quant Books Ep.12",
    "https://hmaquant.substack.com/p/216-quant-books-episode-12-volatility",
    "月末扩展窗 GARCH(1,1)，仓位=15%/预测波动上限150%，差>10pp 调仓。",
    "vol-target",["r110-vol-target-60-40","r21-trend-vol-target","r332-nasdaq-risk-control-40"],
    "波动择时 alpha 主要来自降 beta，留出段为负；杠杆段融资按 RF 计。",
    "放弃：与波动目标家族已杀条目同机制，改目标波动是调参。",1)
# batch3 JKP
THEMES = ["accruals","debt-issuance","investment","low-leverage","low-risk","momentum",
          "profit-growth","profitability","quality","seasonality","short-term-reversal","size","value"]
JKP_IDS = ["r290-jkp-theme-factors"] + ["r%d-jkp-%s" % (311+i, t) for i, t in enumerate(THEMES[1:])]
for eid, theme in zip(JKP_IDS, THEMES):
    add(eid, f"JKP {theme} 主题因子 USA（官方序列，月频多空）","paper","jkpfactors.com Global Factor Data",
        "https://jkpfactors.com/data",
        f"Jensen-Kelly-Pedersen {theme} 主题（153 特征聚 13 主题）vw_cap 多空月频持有，官方序列（r290 backlog 展开，13 主题整批）。",
        "jkp-factors",["r76-smileslope","r129-shortinterest","r290-jkp-theme-factors"],
        FLAW_FACTOR+" 数据止于 2025-12。",ABANDON_BATCH,153)
add("r323-pastor-stambaugh-liq-v","Pastor-Stambaugh LIQ_V 流动性因子（官方序列）","paper","Pastor & Stambaugh JPE 2003 数据",
    "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/liq_data_1962_2025.txt",
    "按历史流动性 beta 排序十分位 10-1 多空月频持有，官方 LIQ_V 序列。",
    "liquidity-factor",["r4-tga-liquidity-tilt"],FLAW_FACTOR+" 数据止于 2025-12。",
    "放弃：alpha 为负，无信号可救。",1)
for eid, col in [("r324-dhs-fin","FIN"),("r325-dhs-pead","PEAD")]:
    add(eid, f"Daniel-Hirshleifer-Sun {col} 行为因子（官方序列）","paper","DHS RFS 2020 作者数据",
        "https://docs.google.com/spreadsheets/d/1K78rVuWEW6doD7ZdMVQCRJ4z0azM50vP/export?format=xlsx",
        f"DHS {col} 因子月频多空持有，官方序列（FIN 增发 / PEAD 盈余意外）。",
        "dhs-behavioral",["r5-pead-microcap","r134-shareiss5y","r324-dhs-fin","r325-dhs-pead"],
        FLAW_FACTOR+" 数据止于 2024-12。",ABANDON_BATCH,2)
for eid, col, cn in [("r326-century-carry","Carry","Carry"),("r327-century-defensive","Defensive","Defensive"),
                     ("r328-century-multi-style","Multi-style","Multi-style")]:
    add(eid, f"AQR Century 全资产 {cn} 因子（官方序列）","paper","AQR Century of Factor Premia",
        "https://www.aqr.com/Insights/Datasets/Century-of-Factor-Premia-Monthly",
        f"Ilmanen et al. 全资产 {col} 多空复合月频持有，官方序列（文件 40 序列只测预注册 3 条，价值/动量与 r291 重复不测）。",
        "aqr-century",["r291-aqr-vme-factors","r10-fx-carry-g10","r326-century-carry","r327-century-defensive","r328-century-multi-style"],
        FLAW_FACTOR+" 数据止于 2026-02。",ABANDON_BATCH,40)
add("r329-aqr-tsmom","AQR TSMOM 全资产时序动量因子（官方序列）","paper","AQR TSMOM Factors Monthly",
    "https://www.aqr.com/Insights/Datasets/Time-Series-Momentum-Factors-Monthly",
    "12 月时序动量持有 1 月，跨股指/货币/固收/商品期货波动缩放多空复合，官方序列。",
    "tsmom",["p5-tsmom-etf","r18-commodity-tsmom"],FLAW_FACTOR,
    "放弃：ETF 版亲戚已杀两条，期货官方版留出段亦塌，家族关闭。",1)
add("r330-kf49-industry-momentum","Ken French 49 行业 6 月动量多空（自建）","paper","Moskowitz & Grinblatt JF 1999 / KF 49 Industry",
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/49_Industry_Portfolios_CSV.zip",
    "月末按过去 6 月收益对 49 行业排序，多前 10 空后 10 等权，持有 1 月。",
    "industry-momentum",["r224-industry-etf-52wh","r229-monetary-sector-rotation"],
    "行业组合非可直接交易标的；空头腿借券只扣下限。",
    "放弃：改回望期是调参，行业动量在 2006 后样本 alpha 不显著。",1)
# batch4
add("r331-sp500-dynamic-veqtor","S&P 500 Dynamic VEQTOR 动态波动配置（指数方法论）","industry","S&P DJI VEQTOR Methodology 2011",
    "https://www.sec.gov/Archives/edgar/data/312070/000119312510205592/dfwp.htm",
    "RV22 分档 × VIX 趋势查表定波动腿权重（VIXY 代理），余仓 SPY，5 日跌≥2% 全现金。",
    "veqtor",["r2-vix-premium","r273-vix9d-vix-contango-spy"],
    "VIXY 2011 年才上市无 2008 段；波动腿长期负 carry 拖累。",
    "放弃：alpha 为负，查表参数是发行方拟合的。",1)
add("r332-nasdaq-risk-control-40","Nasdaq-100 Risk Control 40 波动控制（指数方法论）","industry","Nasdaq Risk Control 40 Methodology 2024",
    "https://indexes.nasdaq.com/docs/Nasdaq-100%20Risk%20Control%2040%20Indexes%20Methodology.pdf",
    "EWMA 双半衰期波动取 min，敞口=40%/波动夹[0,400%]、单日变化≤20pp，QQQ 腿。",
    "vol-control",["r110-vol-target-60-40","r288-garch-vol-target-spy","r337-nasdaq-risk-control-20cap"],
    "400% 杠杆段融资与 whipsaw 成本高；留出段 alpha 塌。",
    "抢救 r337（上限 200%）已测仍 killed，家族放弃。",2)
add("r333-raschke-80-20-spy","Raschke 80-20 SPY 日线反打（书）","book","Connors & Raschke《Street Smarts》",
    "https://therighttrader.com/learn/trading-strategies/eighty-twenty-setup",
    "setup 日开收盘在区间相反 20% 端+区间放大，次日假穿极值反打、当日收盘平。",
    "raschke",["r23-turtle-soup","r14-holy-grail"],
    "日线 OHLC 近似日内路径，入场价假设乐观；信号 alpha 为负。",
    "放弃：毛信号即负，无可救成分。",1)
add("r334-williams-smash-day-spy","Williams Smash Day SPY（书）","book","Williams《Long-Term Secrets to Short-Term Trading》",
    "https://trade-reign.com/larry-williams-smash-day",
    "收盘穿前日区间，次日反穿 setup 极值入场、当日收盘平（出场为预注册改编）。",
    "williams",["r15-oops-spy","r20-turnaround-tuesday"],
    "出场原文未写死，改编版；换手高。",
    "放弃：t 远离门，改出场是事后挑。",1)
add("r335-williams-vol-breakout-spy","Williams 波动突破 SPY（书）","book","Williams《Long-Term Secrets to Short-Term Trading》",
    "https://conf-zone.com/en/strategy/volatility-breakout",
    "开盘+0.5×昨日区间止损买入，次日开盘平（k=0.5 通行惯例非原文参数）。",
    "williams",["r13-noise-area-nq","r20-dual-thrust"],
    "触发极频、成本拖累巨大；k 为惯例值。",
    "放弃：成本结构性死亡，降频收敛到已杀突破家族。",1)
add("r336-cooper-expansion-breakout","Cooper Expansion Breakout 四 ETF 篮子（书）","book","Cooper《Hit and Run Trading》",
    "https://cooperhitandruntrading.com/wp-content/uploads/2023/12/jeff-cooper-hit-and-run-success-guide.pdf",
    "42 日收盘新高+9 日最大区间扩张，次日穿高+0.15 入场，第 2 日收盘平/中点止损，SPY/QQQ/IWM/DIA 各 25%。",
    "cooper-breakout",["sweep-donchian","r16-nr7"],
    "原书选股改 ETF 篮子；单 SPY 触发 <100。",
    "放弃：alpha 为负，篮子改编无信号。",1)
add("r286-rsrs-csi500-timing","RSRS 择时中证500（光大证券）","paper","光大证券 RSRS 系列研报",
    "https://www.quantide.cn/en/posts/papers/rsrs%E6%8B%A9%E6%97%B6%E6%8C%87%E6%A0%87/",
    "18 日高低回归斜率 600 日 z，±0.7 滞回开关持中证500/现金。",
    "cn-index-timing",["r71-cn-size-ls","r338-rsrs-csi500-weekly"],
    "价格指数不含分红；基准 SPY 跨币种未对冲；留出段 alpha≈0。",
    "抢救 r338（周频检查）已测仍 killed，家族放弃。",2)
add("r287-cn-28-rotation","二八轮动沪深300/中证500 周频","github","GitHub asmcos/quantrader 二八例子",
    "https://github.com/asmcos/quantrader",
    "每周持有过去 20 交易日涨幅高者（沪深300/中证500）。",
    "cn-index-timing",["r71-cn-size-ls","r9-iwm-spy-relmom"],
    "价格指数不含分红；跨币种基准；切换频繁。",
    "放弃：大小盘相对动量在样本内 alpha 不显著，改回望是调参。",1)
add("r337-nasdaq-risk-control-20cap","Nasdaq Risk Control 40·200% 上限版（r332 抢救）","industry","Nasdaq Risk Control 40 Methodology 2024（抢救变体）",
    "https://indexes.nasdaq.com/docs/Nasdaq-100%20Risk%20Control%2040%20Indexes%20Methodology.pdf",
    "同 r332，敞口上限 400%→200%。","vol-control",["r332-nasdaq-risk-control-40"],
    "留出段 alpha 仍塌；杠杆波动控制本质是 beta 时变。",
    "放弃：抢救版仍死留出段，家族关闭。",2)
add("r338-rsrs-csi500-weekly","RSRS 择时中证500·周频检查版（r286 抢救）","paper","光大证券 RSRS（抢救变体）",
    "https://www.quantide.cn/en/posts/papers/rsrs%E6%8B%A9%E6%97%B6%E6%8C%87%E6%A0%87/",
    "同 r286，z 只在周五检查。","cn-index-timing",["r286-rsrs-csi500-timing"],
    "价格指数不含分红；留出段 alpha≈0。",
    "放弃：抢救版仍死留出段，家族关闭。",2)

BACKLOG = [
 ("r339-stambaugh-yuan-mgmt","Stambaugh-Yuan MGMT 误定价因子（日频官方序列）","paper","Stambaugh & Yuan RFS 2017 数据",
  "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/M4d.csv",
  "管理类异象复合多空日频持有，官方序列。","mispricing-factors",["r340-stambaugh-yuan-perf"],
  "backlog——数据停更 2016-12，留出段只能 2014-2016、无 2020/2022 压力段；日频窗口 2006-2016 约 11 年够下限，排队后测。"),
 ("r340-stambaugh-yuan-perf","Stambaugh-Yuan PERF 误定价因子（日频官方序列）","paper","Stambaugh & Yuan RFS 2017 数据",
  "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/M4d.csv",
  "绩效类异象复合多空日频持有，官方序列。","mispricing-factors",["r339-stambaugh-yuan-mgmt"],
  "backlog——同 r339，数据停更 2016-12。"),
]

def main():
    cat = json.load(open(os.path.join(HERE, "catalog.json")))
    ideas = cat["ideas"]; by_id = {x["id"]: x for x in ideas}
    results = {}
    for f in glob.glob(os.path.join(HERE, "results_r*.json")):
        o = json.load(open(f)); results[o["meta"]["id"]] = o
    missing = [e for e in results if e not in META]
    assert not missing, missing
    for eid, o in sorted(results.items()):
        title, source, sname, surl, claim, family, relatives, flaw, rescue, trials = META[eid]
        trades = o["meta"].get("trades_legs") or 0
        meta_note = (f"{DATE} 实测（muse，全猎场第十轮；预注册见 backtests/2026-12-13/ 的 PRE_REGISTER_batch*）。"
                     f"亲戚：{'、'.join(relatives)}。窗口 {o['window']['start']}→{o['window']['end']}，"
                     f"{o['window']['n_periods']} 期，分割点 {o['window']['split_date']}，{trades} 腿。"
                     f"缺陷：{flaw} 抢救/放弃：{rescue} {CODE}")
        if eid == "r304-q5-r-eg":
            meta_note += " 独立复核 recheck_r304.py（手写 OLS/NW，不 import gate.py）：alpha 年化 +4.26%、t 2.29，与主回测一致。"
        entry = {"id": eid, "title": title, "kind": "strategy", "source": source,
                 "source_name": sname, "source_url": surl, "aliases": [],
                 "date_added": by_id[eid]["date_added"] if eid in by_id else DATE,
                 "updated_by": "muse",
                 "status": o["tier"] if o["tier"] != "killed" else "killed",
                 "verdict": o["tier"] if o["tier"] != "killed" else "fail",
                 "claim": claim, "baseline": "SPY buy-hold",
                 "result": result_block(o, trades), "priority": None,
                 "tags": [family], "note_url": None,
                 "notes": notes_for(eid, o, meta_note),
                 "ready_to_trade": None, "trade_role": None, "key_flaw": flaw,
                 "gate_version": "v2026-12-09", "family": family,
                 "relatives": relatives, "trials": trials,
                 "deployment": None, "date_updated": DATE}
        if eid in by_id:
            idx = ideas.index(by_id[eid]); ideas[idx] = entry
        else:
            ideas.append(entry)
    for eid, title, source, sname, surl, claim, family, relatives, note in BACKLOG:
        if eid in by_id: continue
        ideas.append({"id": eid, "title": title, "kind": "strategy", "source": source,
                      "source_name": sname, "source_url": surl, "aliases": [],
                      "date_added": DATE, "updated_by": "muse", "status": "backlog",
                      "verdict": None, "claim": claim, "baseline": "SPY buy-hold",
                      "result": None, "priority": None, "tags": [family], "note_url": None,
                      "notes": f"{DATE} 新点子（muse，全猎场第十轮）。状态：{note} 亲戚：{'、'.join(relatives)}。",
                      "ready_to_trade": None, "trade_role": None, "key_flaw": None,
                      "gate_version": "v2026-12-09", "family": family,
                      "relatives": relatives, "trials": 2, "deployment": None,
                      "date_updated": DATE})
    cat["updated"] = DATE
    with open(os.path.join(HERE, "catalog_new.json"), "w") as f:
        json.dump(cat, f, indent=1, ensure_ascii=False); f.write("\n")
    print("total", len(ideas), "tested", len(results))

if __name__ == "__main__":
    main()
