"""Append batch6 (r341-r343, r23 update, r344-r346 backlog) to catalog_new.json."""
import json, os, importlib.util
spec=importlib.util.spec_from_file_location("prev","../2026-12-12-daily-digging/build_catalog.py")
prev=importlib.util.module_from_spec(spec); spec.loader.exec_module(prev)
notes_for,result_block=prev.notes_for,prev.result_block
cat=json.load(open("catalog_new.json")); ideas=cat["ideas"]; by_id={x["id"]:x for x in ideas}
META={
"r341-sector-etf-yesterday-winner-short":("昨日最强行业 ETF 次日做空（HN Show HN）","community","Hacker News Show HN 行业反转","https://news.ycombinator.com/item?id=27414677","9 只原始 SPDR 昨日收益最高者次日开盘做空、收盘平。","sector-reversal-1d",["r18-sector-daily-reversal","r174-a-share-1d-momentum-rotation","r330-kf49-industry-momentum"],"与已杀 r18-sector-daily-reversal 同源同规则，差在：本条 9 只原始 SPDR+开盘做空收盘平（原文日内版），r18 是 11 只+收盘到收盘版；猎手查重漏检，主流程查重脚本抓出后保留为变体复测，结论一致 killed。每天两边进出成本拖累约 25%/年量级。","放弃：毛信号扣成本后深度为负，降频收敛到已杀行业反转。"),
"r342-btc-active-address-momentum":("BTC 活跃地址动量周频多/现金（链上）","other","Blockchain.com n-unique-addresses","https://api.blockchain.info/charts/n-unique-addresses","28 日均活跃地址相对 28 日前上升满仓 BTC，否则现金，周一调仓。","btc-onchain",["r4-hash-ribbons-regime","p11-btc-mvrv"],"自构造信号无论文锚点；BTC 价格 Yahoo 自 2014-09 起；切换腿 99 <100 按规则 blocked，数字探索性。","放弃：留出段 alpha 为负且交易数不够门。"),
"r343-nyc-sunshine-spy":("纽约晨间云量择时 SPY（Hirshleifer & Shumway）","paper","Hirshleifer & Shumway JF 2003 / Open-Meteo","http://www.tylergshumway.org/Hirshleifer-GoodDaySunshine-2003.pdf","06-09 ET 云量去季节化低于中位数当日多 SPY 开盘到收盘，否则现金。","sunshine-effect",["r97-spy-lunar-new-moon","r74-fng-timing"],"再分析云量非实时观测；每天进出成本吃掉微薄效应，原文自承扣成本增益微薄。","放弃：alpha 深度为负，情绪类信号无可救成分。"),
"r23-cot-commercials":("COT 商业持仓指数择时（S&P 500 期货）","blog","CFTC COT legacy 商业持仓 52 周指数","https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm","商业净持仓 52 周 COT Index ≥80 做多 SPY、≤20 现金、中间维持，周五发布后执行。","cot-commercials",["r4-nfci-financial-conditions"],"切换仅 42 次/26 腿 <100 按规则 blocked，数字探索性；CFTC Socrata 口子 2026-12-13 打通（1521 周）。","放弃：交易数门与留出段双不过，改阈值是调参。"),
}
for eid,(title,source,sname,surl,claim,family,relatives,flaw,rescue) in META.items():
    o=json.load(open("results_%s.json"%eid.split("-")[0]))
    trades=o["meta"].get("trades_legs") or 0
    blocked = eid in ("r342-btc-active-address-momentum","r23-cot-commercials")
    meta=(f"2026-12-13 实测（muse，全猎场第十轮 D/G/H 批，预注册 PRE_REGISTER_batch6）。"
          f"亲戚：{'、'.join(relatives)}。窗口 {o['window']['start']}→{o['window']['end']}，"
          f"{o['window']['n_periods']} 期，分割点 {o['window']['split_date']}，{trades} 腿。"
          f"{'交易数 <100，按规则判 blocked，以下为探索性数字，不算合规。' if blocked else ''}"
          f"缺陷：{flaw} 抢救/放弃：{rescue} 代码 backtests/2026-12-13/。")
    entry={"id":eid,"title":title,"kind":"strategy","source":source,"source_name":sname,
     "source_url":surl,"aliases":[],"date_added":by_id[eid]["date_added"] if eid in by_id else "2026-12-13",
     "updated_by":"muse","status":"backlog" if blocked else "killed",
     "verdict":"blocked" if blocked else "fail","claim":claim,"baseline":"SPY buy-hold",
     "result":result_block(o,trades),"priority":None,"tags":[family],"note_url":None,
     "notes":notes_for(eid,o,meta),"ready_to_trade":None,"trade_role":None,"key_flaw":flaw,
     "gate_version":"v2026-12-09","family":family,"relatives":relatives,"trials":1,
     "deployment":None,"date_updated":"2026-12-13"}
    if eid in by_id: ideas[ideas.index(by_id[eid])]=entry
    else: ideas.append(entry)
BACKLOG=[
 ("r344-epu-timing-spy","EPU 政策不确定性择时 SPY","paper","Baker-Bloom-Davis EPU","https://www.policyuncertainty.com/","EPU 分位决定 SPY 仓位（方向文献冲突，预注册先定死一版）。","epu-timing",["r4-nfci-financial-conditions","r25-ism-pmi-rotation"],"backlog——FRED/policyuncertainty 探针未完成；符号方向冲突（Helseth 高 EPU 预测上涨 vs 防御版）；月频调仓交易数可能 <100，先数再测。"),
 ("r345-8k-auditor-resignation-short","8-K Item 4.01 审计师辞职做空漂移","paper","Griffin & Lont / Babul 2015","https://arno.uvt.nl/show.cgi?fid=138254","审计师辞职 8-K 次日做空持有 30 日。","event-drift",["r5-loughran-mcdonald-filing-tone","r215-cpavlov-insider-opportunistic"],"backlog——EDGAR 全文探针未完成；CIK 时点映射、退市股价格、小盘借券费三大工程门。"),
 ("r346-federal-contract-award-long","联邦合同大额授标后做多","blog","Rome Markets 预注册研究 2026-12-06","https://www.rome.markets/research/r-award/","新授标 ≥市值 1% 次日做多持有 10 日。","event-drift",["r345-8k-auditor-resignation-short"],"backlog——USAspending 探针未完成；子公司→母公司映射无公开写死表，窗口可能 <10 年。"),
]
for eid,title,source,sname,surl,claim,family,relatives,note in BACKLOG:
    ideas.append({"id":eid,"title":title,"kind":"strategy","source":source,"source_name":sname,
     "source_url":surl,"aliases":[],"date_added":"2026-12-13","updated_by":"muse",
     "status":"backlog","verdict":None,"claim":claim,"baseline":"SPY buy-hold","result":None,
     "priority":None,"tags":[family],"note_url":None,
     "notes":f"2026-12-13 新点子（muse，全猎场第十轮 D/G/H）。状态：{note} 亲戚：{'、'.join(relatives)}。",
     "ready_to_trade":None,"trade_role":None,"key_flaw":None,"gate_version":"v2026-12-09",
     "family":family,"relatives":relatives,"trials":None,"deployment":None,"date_updated":"2026-12-13"})
cat["updated"]="2026-12-13"
json.dump(cat,open("catalog_new2.json","w"),indent=1,ensure_ascii=False)
open("catalog_new2.json","a").write("\n")
print("total",len(ideas))
