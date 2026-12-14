"""Build catalog_new.json: 2026-12-14 round. Tested batches 1-6 + backlog."""
import glob, importlib.util, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "prev_build", os.path.join(HERE, "..", "2026-12-12-daily-digging", "build_catalog.py"))
prev = importlib.util.module_from_spec(spec); spec.loader.exec_module(prev)
notes_for, result_block = prev.notes_for, prev.result_block
DATE = "2026-12-14"; CODE = "代码 backtests/2026-12-14/。"
FLAW_FACTOR = "官方因子序列非自建信号；真实换手未知，成本按每月双腿全换假设（10bp/月+借券0.5%/年），多空腿真实借券与冲击未计。"
ABANDON_BATCH = "放弃：换因子/主题即同批另一格，已整批全测；不单独抢救。"

# eid -> (title, source, source_name, url, claim, family, relatives, flaw, rescue, trials, category)
META = {}
def add(eid, *a): META[eid] = a

# batch1 SY + EPU (existing ids)
add("r339-stambaugh-yuan-mgmt","Stambaugh-Yuan MGMT 误定价因子（日频官方序列）","paper","Stambaugh & Yuan RFS 2017 数据",
    "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/M4d.csv",
    "管理类异象复合多空日频持有，官方序列。","mispricing-factors",
    ["r340-stambaugh-yuan-perf","r357-sy-mispricing-combo"],
    "数据停更 2016-12，留出段无 2020/2022 压力段；官方序列不可直接下单，真实借券冲击未计。",
    "抢救 r357（MGMT+PERF 等权合并）已测仍 killed，家族放弃。",3,"A")
add("r340-stambaugh-yuan-perf","Stambaugh-Yuan PERF 误定价因子（日频官方序列）","paper","Stambaugh & Yuan RFS 2017 数据",
    "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/M4d.csv",
    "绩效类异象复合多空日频持有，官方序列。","mispricing-factors",
    ["r339-stambaugh-yuan-mgmt","r357-sy-mispricing-combo"],
    "数据停更 2016-12；官方序列不可直接下单，真实借券冲击未计。",
    "抢救 r357 已测仍 killed（t 1.66），家族放弃。",3,"A")
add("r357-sy-mispricing-combo","Stambaugh-Yuan 误定价合并因子 (MGMT+PERF)/2（r339/r340 抢救）","paper","Stambaugh & Yuan RFS 2017 数据（抢救变体）",
    "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/M4d.csv",
    "MGMT 与 PERF 等权合并日频持有（看过 batch1 结果后的事后组合，试验账本 +1）。","mispricing-factors",
    ["r339-stambaugh-yuan-mgmt","r340-stambaugh-yuan-perf"],
    "事后组合；数据停更 2016-12；官方序列不可直接下单。",
    "放弃：合并后 t 1.66 仍远离候选线，成分信号在 2006-2016 样本不够强。",3,"A")
# batch2 KF US
for num, fac, cn in [(352,"SMB","规模"),(353,"HML","价值"),(354,"RMW","盈利"),(355,"CMA","投资"),(356,"Mom","动量")]:
    add(f"r{num}-kf-us-{fac.lower()}",f"Ken French 美国 {fac} {cn}因子（官方序列，月频多空）","paper",
        "Ken French Data Library 美国因子","https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html",
        f"美国股票 {fac} 多空月频持有，KF 官方发布序列 100% 名义（区域版 r239–r271 已测，美国单因子补齐整批）。",
        "kf-us-factors",["r239-kf-developed-smb","r19-value-hml","r352-kf-us-smb","r353-kf-us-hml","r354-kf-us-rmw","r355-kf-us-cma","r356-kf-us-mom"],
        FLAW_FACTOR+" FF 二次验证对自身成分机械近 0，只照报。",ABANDON_BATCH,38,"A")
# batch4 BD
BD = [
 (358,"mama-bear","Mama Bear 9 资产 5 月动量 top-3（Livingston）","blog","Tactfolio / Muscular Portfolios",
  "https://tactfolio.com/strategies/mama-bear-portfolio",
  "9 只基金每月末按 5 月总收益排名持前 3 各 1/3，无绝对动量过滤。","muscular-portfolios",
  ["r7-gtaa-absolute-momentum","r104-adaptive-asset-allocation","r359-papa-bear"],"书版标的为后上市替代源，本版用早期上市名单；SHV 2007-01 起信号窗仍顶格 2006（SHV 缺失月排名按可得资产）。",
  "放弃：t 1.99 离候选线差 0.01 且留出段 t 0.32，改 lookback 是调参、收敛到战术轮动家族。"),
 (359,"papa-bear","Papa Bear 13 资产复合动量 top-3（Livingston）","blog","Tactfolio / Muscular Portfolios",
  "https://tactfolio.com/strategies/papa-bear-portfolio",
  "13 只基金每月末按 1/3/6/12 月收益平均打分持前 3 各 1/3，无现金腿（口径冲突选 Tactfolio 版）。","muscular-portfolios",
  ["r358-mama-bear","r104-adaptive-asset-allocation"],"lookback 口径源间冲突（3/6/12 vs 1/3/6/12），选后者明标。",
  "放弃：留出段 alpha 为负，战术轮动家族同死因。"),
 (360,"faber-sector-rs","Faber 行业相对强度 top-3 + SPY 10 月趋势门","blog","Faber SSRN 1585517 / Tactfolio",
  "https://tactfolio.com/strategies/faber-sector-rotation",
  "9 只行业 SPDR 按 1/3/6/12 月收益平均持前 3；SPY 低于 10 月均线全仓现金。","sector-rotation",
  ["r330-kf49-industry-momentum","r224-industry-etf-52wh"],"原文五期打分含 9 月，本版四期（Tactfolio）；现金腿用 RF。",
  "放弃：t 1.26，行业轮动 alpha 在样本内不显著。"),
 (361,"diversified-dual-momentum","Diversified Dual Momentum 7 sleeve GEM（Newfound）","blog","Tactfolio / Newfound Research",
  "https://tactfolio.com/strategies/diversified-dual-momentum",
  "7 个 sleeve lookback 6–12 月各 1/7：SPY 胜 BIL 时持 SPY/VEU 高者，否则 AGG。","dual-momentum",
  ["p2-dual-momentum-gem","r350-composite-dual-momentum","r111-accelerating-dual-momentum"],"VEU/BIL 2007 年上市，窗口 2008-06 起；sleeve 重置口径按 Tactfolio。",
  "放弃：t 0.18 无信号，GEM 家族已多条 killed。"),
 (362,"quint-switching-filtered","Quint Switching Filtered 5 资产全正门（Glenn 2018）","blog","Allocate Smartly / Tactfolio",
  "https://allocatesmartly.com/quint-switching-filtered-not-as-simple-as-it-appears-to-be/",
  "SPY/QQQ/EFA/EEM/TLT 3 月收益全正才满仓持最高者，否则 100% IEF。","quint-switching",
  ["r8-spy-tlt-relmom-3m","r348-vaa-g4"],"单资产满仓切换，尾部集中。",
  "放弃：留出段 alpha 年化 -5.59% 塌陷，全正门在近段失效。"),
 (363,"three-way-model","Three-Way Model SPY/TLT/GLD 3/10 月均线（Ned Davis）","blog","Faber 博客公开 / PortfolioDB",
  "https://www.portfoliodb.com/portfolios/three-way-model-by-ned-davis",
  "三资产各查 3 月均线>10 月均线，通过者等权，全不通过持现金。","ma-cross-alloc",
  ["r7-gtaa-absolute-momentum","r301-asset-class-ma-distance-rotation"],"现金腿用 RF 代理 BIL。",
  "放弃：t 2.10 但留出段 t 0.22，改均线参数是调参。"),
 (364,"defense-first","Defense First 防守排名决定 SPY 仓位（Carlson 2025）","blog","Allocate Smartly / SSRN 5334772",
  "https://allocatesmartly.com/carlsons-defense-first/",
  "TLT/GLD/DBC/UUP 按 13612 动量排名给 40/30/20/10% 槽位，动量低于 BIL 的槽位改持 SPY。","carlson-defense",
  ["r193-carlson-adaptive-6040","r18-daa","r350-composite-dual-momentum"],"UUP/BIL 2007 年上市窗口 2008-06 起；2025 年发表、规则在全样本上提出，整窗对规则选择偏样本内。",
  "候选不救援不调参；升档只能靠新数据/更长窗口。"),
 (365,"faber-12m-high-switch","Faber 12-Month High Switch 5 槽位开关","blog","Allocate Smartly",
  "https://allocatesmartly.com/meb-fabers-12-month-high-switch/",
  "SPY/EFA/VNQ/GLD/DBC 各 20% 槽位，月末价在 12 月高 5% 以内持有否则转 IEF（DBC 替代 PDBC，改编明标）。","52w-high-switch",
  ["r224-industry-etf-52wh","r7-gtaa-absolute-momentum"],"商品腿替代属改编非原文。",
  "放弃：留出段 alpha 为负，近高开关近段失效。"),
 (366,"eaa-golden-defensive","EAA Golden Defensive 弹性资产配置（Keller & Butler 2014）","paper","Keller & Butler SSRN / TrendXplorer 复现",
  "https://indexswingtrader.blogspot.com/2015/01/a-primer-on-elastic-asset-allocation.html",
  "N=7 ETF，z=sqrt((1-corr)*r13612) 取前 3 按 z 配权，负动量只数份额转 IEF 现金保护。","keller-eaa",
  ["r115-faa-gld","r104-adaptive-asset-allocation","r367-eaa-golden-offensive"],"N=7 ETF 版非 Allocate N=15/38 指数版；r_i 总收益口径。",
  "放弃：留出段 alpha 年化 -6.02%，与进攻版同死因。"),
 (367,"eaa-golden-offensive","EAA Golden Offensive 弹性资产配置（Keller & Butler 2014）","paper","Keller & Butler SSRN / TrendXplorer 复现",
  "https://indexswingtrader.blogspot.com/2015/01/a-primer-on-elastic-asset-allocation.html",
  "同 r366，z=(1-corr)*r^2 更集中。","keller-eaa",
  ["r366-eaa-golden-defensive","r115-faa-gld"],"同 r366 口径说明。",
  "放弃：t 2.11 但留出段 alpha -5.02%，EAA 家族关闭。"),
]
for num, slug, title, source, sname, url, claim, family, relatives, flaw, rescue in BD:
    add(f"r{num}-{slug}", title, source, sname, url, claim, family, relatives, flaw, rescue, 1, "BD")
# batch5
add("r370-kf-us-st-rev","Ken French 美国 ST_Rev 短期反转因子（官方序列，月频多空）","paper","Ken French Data Library",
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html",
    "上月输家减赢家多空月频持有，官方序列。","kf-us-factors",
    ["r320-jkp-short-term-reversal","r386-jkp-developed-short-term-reversal"],FLAW_FACTOR,ABANDON_BATCH,40,"A")
add("r371-kf-us-lt-rev","Ken French 美国 LT_Rev 长期反转因子（官方序列，月频多空）","paper","Ken French Data Library",
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html",
    "过去 13–60 月输家减赢家多空月频持有，官方序列。","kf-us-factors",
    ["r370-kf-us-st-rev"],FLAW_FACTOR,ABANDON_BATCH,40,"A")
for num, region in [(372,"USA"),(373,"Global"),(374,"Europe"),(375,"Japan")]:
    add(f"r{num}-aqr-bab-{region.lower()}",f"AQR BAB {region} 官方因子（月频多空）","paper","AQR BAB 数据集",
        "https://www.aqr.com/Insights/Datasets/Betting-Against-Beta-Equity-Factors-Monthly",
        f"{region} 低 beta 加杠杆/高 beta 去杠杆 beta 中性多空，官方序列（4 聚合整批，20 国列不测）。",
        "aqr-bab",["r183-sp500-betting-against-beta","r10-bab-splv-sphb","r372-aqr-bab-usa","r373-aqr-bab-global","r374-aqr-bab-europe","r375-aqr-bab-japan"],
        FLAW_FACTOR+" 文件每月重构全历史，有修订。",ABANDON_BATCH,4,"A")
THEMES = ["accruals","debt_issuance","investment","low_leverage","low_risk","momentum",
          "profit_growth","profitability","quality","seasonality","short_term_reversal","size","value"]
for base, region, cn in [(376,"developed","发达"),(389,"emerging","新兴")]:
    for i, theme in enumerate(THEMES):
        eid = f"r{base+i}-jkp-{region}-{theme.replace('_','-')}"
        add(eid, f"JKP {cn} {theme} 主题因子（官方序列，月频多空）","paper","jkpfactors.com Global Factor Data",
            "https://jkpfactors.com/data",
            f"Jensen-Kelly-Pedersen {region} {theme} 主题 vw_cap 多空月频持有（13 主题整批，USA 版 r290/r311–r322 已测）。",
            "jkp-factors",["r290-jkp-theme-factors","r381-jkp-developed-momentum"],
            FLAW_FACTOR+" 数据止于 2025-12，国家数随时间变。",ABANDON_BATCH,153,"A")
# batch6 complete + blocked exploratory
add("r411-gw-dfr","Goyal-Welch dfr 违约收益价差中位数门择时 SPY","paper","Goyal-Welch-Zafirov 数据",
    "https://docs.google.com/spreadsheets/d/1qwpl2R_DNujpU5YUkk8lacP1tTeMb9iJ/export?format=csv",
    "dfr=corpr-ltr 高于 expanding 中位数持 SPY 否则现金，月频滞后 1 月（13 变量整批中唯一切换≥100）。",
    "goyal-welch",["r11-cape-alloc","r15-fed-model"],"现版 vintage 修订前视；变量间高度相关。",
    "放弃：t 0.28 无信号，改中位数窗是调参。",13,"A")

# batch7 C/E
add("r429-spx-daily-risk-control-10","S&P 500 Daily Risk Control 10% 双 EWMA 波动目标","industry","S&P DJI Daily Risk Control 方法论",
    "https://www.us.hsbc.com/content/dam/hsbc/us/docs/pdf/Standard%20and%20Poors%20500%20Daily%20Risk%20Control%2010%20Excess%20Return%20Index%20SPXT10UE%20CD%20Index%20Supplement.pdf",
    "每日敞口=min(150%,10%/max(EWMA0.94,EWMA0.97 年化波动))，SPY 代理 SPXT，融资按 RF。","vol-control",
    ["r331-sp500-dynamic-veqtor","r332-nasdaq-risk-control-40","r337-nasdaq-risk-control-20cap"],
    "波动控制家族第 4 条；SPY 代理指数、融资口径近似。","放弃：留出段 alpha 为负，波动目标家族同死因，改目标波动是调参。",4,"C")
for num, slug, title, claim in [
 (430,"connors-rsi4-spy","Connors RSI(4) 25/55 SPY","SPY>SMA200 且 RSI(4)<25 买入，RSI(4)>55 卖出，空仓现金。"),
 (431,"connors-r3-spy","Connors R3 SPY","SPY>SMA200、RSI(2) 连降 3 天且 3 天前<60、今日<10 买入，RSI(2)>70 卖出。"),
 (432,"connors-3day-highlow-spy","Connors 3-Day High/Low SPY","SPY>SMA200 且<SMA5、连 3 天 lower lows/highs 买入，站上 SMA5 卖出。")]:
    add(f"r{num}-{slug}",title,"book","Connors & Alvarez《High Probability ETF Trading》",
        "https://stockfetcher.com/forums/Filter-Exchange/HIGH-PROBABILITY-ETF-TRADING-BY-LARRY-CONNORS-GET-YOUR-FILTERS-HERE/93830",
        claim,"connors-mean-reversion",["sweep-rsi2-connors","r272-connors-double-7s-spy","r430-connors-rsi4-spy","r431-connors-r3-spy","r432-connors-3day-highlow-spy"],
        "同书六系统整批中的三条（%b 交易数<100、其余与已杀 RSI2 收敛未测）；收盘成交假设。",
        "放弃：留出段 t 均<1，改阈值收敛到已杀 Connors 家族。",6,"E")
add("r433-carver-ewmac-basket","Carver EWMAC 六速度 ETF 篮子（改编）","book","Carver《Systematic Trading》",
    "https://pythonparatrading.com/en/python-trading-course/level-3/diversified-futures-systems-carver/",
    "8 只 ETF 六速度 EWMAC forecast 等权，权重=(F/10)*(15%/波动)/8 cap 50%（篮子与仓位公式为本库改编）。","carver-ewmac",
    ["r89-keel-carver-acceleration-crypto","r90-keel-ma-crossover-trailing-stop"],
    "原版多期货市场，ETF 篮子改编；scalar 用书值。","放弃：t 0.09 无信号，改篮子/速度是调参。",1,"E")
add("r434-clenow-breakout-basket","Clenow 突破系统 ETF 篮子多空（改编）","book","Clenow《Following the Trend》",
    "https://closelook.net/library/following-the-trend/",
    "EMA50/100 趋势门 + 50 日新高/新低突破入场，3×ATR(20) trailing stop 出场，ATR 风险等权（篮子改编）。","clenow-breakout",
    ["r16-clenow","sweep-donchian"],"原版多期货，ETF 篮子改编；空头借券只扣下限。",
    "放弃：留出段 alpha 为负，突破家族同死因。",1,"E")
add("r435-chan-gap-fade-spy","Chan 开盘跳空反转 SPY 日内","book","Chan《Algorithmic Trading》第 6 章",
    "https://booksummaryai.com/country/en/algorithmic-trading-winning-strategies-and-their-rationale?id=287",
    "|gap|>20 日 gap 标准差时反向开盘入场、收盘平，不过夜。","gap-fade",
    ["r87-sp500-gap-intraday-reversal","r25-gap-go-daily"],
    "与 r87 差在单标的 SPY+标准差阈值（r87 个股截面 ±1%）；Yahoo open 价与开盘竞价成交假设是最大口径风险，成本进出各 5bps。",
    "放弃：t -15.87，毛信号即大幅为负（跳空后日内延续而非反转），无可救成分。",1,"E")


BLOCKED_META = {
 402:("r402-ebp-timing-spy","EBP 超额债券溢价择时 SPY（Gilchrist-Zakrajšek）","paper","Fed FEDS Notes EBP",
      "https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv",
      "上月 EBP≤0 持 SPY 否则现金，月频。","macro-switch",["r4-nfci-financial-conditions"],
      "全历史每月修订，现版有修订前视。"),
 403:("r403-cp-forward-factor-ief","Cochrane-Piazzesi 远期利率因子择时 IEF","paper","Cochrane & Piazzesi 2005 / Fed GSW 曲线",
      "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv",
      "CP 原文权重（收益率百分单位）>0 持 IEF 否则现金，月频滞后 1 月。","macro-switch",
      ["r17-faber-tactical-yield","r18-move-duration"],"GSW 平滑曲线与原文 Fama-Bliss 口径不同；CP 2006 后几乎恒正。"),
 404:("r404-hkm-icr-timing-spy","He-Kelly-Manela 中介资本比率择时 SPY","paper","He, Kelly & Manela 数据",
      "https://zhiguohe.net/wp-content/uploads/2025/07/He_Kelly_Manela_Factors_monthly_250627.csv",
      "ICR 3 月变化>0 持 SPY 否则现金，月频滞后 1 月。","macro-switch",["r4-nfci-financial-conditions","r402-ebp-timing-spy"],
      "数据止 2025-05。"),
 405:("r405-ads-timing-spy","ADS 商业条件指数择时 SPY（费城联储）","paper","Philadelphia Fed ADS",
      "https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ads",
      "月末 ADS>0 持 SPY 否则现金。","macro-switch",["r25-ism-pmi-rotation","r4-nfci-financial-conditions"],
      "most-current vintage 修订前视。"),
}
GW = [(406,"log_dp","log 股息价格比"),(407,"log_ep","log 盈余价格比"),(408,"bm","账面市值比"),
      (409,"dfy","违约价差 BAA-AAA"),(410,"tms","期限价差 lty-tbl"),(412,"svar","股票方差"),
      (413,"tbl","国库券利率"),(414,"lty","长期收益率"),(415,"ntis","净发行"),(416,"infl","通胀"),
      (417,"log_de","log 股息盈余比"),(418,"Rfree","无风险利率")]
for num, name, cn in GW:
    BLOCKED_META[num] = (f"r{num}-gw-{name.replace('_','-')}", f"Goyal-Welch {name}（{cn}）中位数门择时 SPY",
        "paper","Goyal-Welch-Zafirov 数据",
        "https://docs.google.com/spreadsheets/d/1qwpl2R_DNujpU5YUkk8lacP1tTeMb9iJ/export?format=csv",
        "上月值与 expanding 中位数（1871 起）比较，理论方向预注册，持 SPY/现金（13 变量整批）。",
        "goyal-welch",["r11-cape-alloc","r411-gw-dfr"],"现版 vintage；expanding 中位数使估值变量现代期几乎不触发。")

BACKLOG = [
 ("r368-elm-eey-valuation","Elm Excess Earnings Yield Dynamic 估值版（White & Haghani）","blog","Elm Wealth / Allocate Smartly",
  "https://elmwealth.com/earnings-yield-dynamic-allocation/",
  "SPY 仓位=(1/CAPE-DFII10)/(2*0.182) 截断 0–100%，余仓 TIP，月度。","elm-eey",["r15-fed-model","r369-elm-eey-momentum"],
  "backlog/blocked——DFII10 的 FRED fredgraph 本轮超时拉不到（CAPE 已取得），数据通了再测；连续权重交易数口径须预注册写明。"),
 ("r369-elm-eey-momentum","Elm Excess Earnings Yield 估值+动量版","blog","Elm Wealth / Allocate Smartly",
  "https://elmwealth.com/earnings-yield-dynamic-allocation/",
  "同 r368 加 ±2% 动量调整。","elm-eey",["r368-elm-eey-valuation"],
  "backlog——动量调整精确公式原文未抠全，规则写不死前不测；且同 r368 数据门。"),
 ("r419-acm-term-premium-ief","ACM 10 年期限溢价择时 IEF（Adrian-Crump-Moench）","paper","NY Fed ACM",
  "https://www.newyorkfed.org/research/data_indicators/term-premia-tabs",
  "上月 ACMTP10>0 持 IEF 否则现金。","macro-switch",["r403-cp-forward-factor-ief"],
  "backlog——xls BIFF 本机无 xlrd 未解析，解析口子通了再测；模型每月重估修订历史。"),
 ("r420-gpr-timing-spy","GPR 地缘政治风险择时 SPY（Caldara-Iacoviello）","paper","Caldara & Iacoviello GPR",
  "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls",
  "上月 GPR≤expanding 中位数持 SPY 否则现金。","macro-switch",["r344-epu-timing-spy"],
  "backlog——xls BIFF 未解析，同 r419。"),
 ("r421-ch3-smb","CH-3 中国剔壳 SMB 因子（Liu-Stambaugh-Yuan）","paper","getfactormodels CH-3",
  "https://pypi.org/project/getfactormodels/",
  "月频持有 CH-3 SMB 多空序列。","ch3-factors",["r71-cn-size-ls","r422-ch3-vmg"],
  "backlog——直连源 URL 在包内未抽出、探针未通；A 股空头腿可借性/涨跌停缺陷。"),
 ("r422-ch3-vmg","CH-3 中国 EP 价值 VMG 因子（Liu-Stambaugh-Yuan）","paper","getfactormodels CH-3",
  "https://pypi.org/project/getfactormodels/",
  "月频持有 CH-3 VMG 多空序列。","ch3-factors",["r421-ch3-smb"],
  "backlog——同 r421。"),
 ("r423-volmanaged-mom-bear-switch","波动管理动量 + 24 月熊市开关（Mthembu SSRN 7763939）","paper","SSRN 7763939",
  "https://www.ml-quant.com/papers/ssrn/7763939/",
  "KF Mom 敞口=min(2,12%/126 日波动)，市场 24 月收益<0 归零。","volmanaged-momentum",
  ["r2-volmanaged-momentum","r356-kf-us-mom"],
  "backlog——SSRN 全文未拿到，敞口公式/市场口径未核对，核对不上不猜；作者 58 变体挑 1。"),
 ("r424-momentum-based-balancing","Momentum Based Balancing top-4（Virag 2014）","blog","PortfolioWiser / NAAIM Wagner",
  "https://www.portfoliowiser.com/strategies/momentum-based-balancing",
  "7 资产 12 月收益排名持前 4 各 25%，负收益转 SHY。","tactical-rotation",["r358-mama-bear"],
  "backlog——7 资产确切名单公开源不一致，universe 写死前不测。"),
 ("r425-pragmatic-asset-allocation","Pragmatic Asset Allocation 季度 tranche（Vojtko & Javorská）","blog","Allocate Smartly / Quantpedia",
  "https://allocatesmartly.com/pragmatic-asset-allocation-from-vojtko-and-javorska-of-quantpedia/",
  "曲线倒挂总开关 + 4 tranche 12 月动量选股/债。","tactical-rotation",["r18-daa"],
  "backlog——实际换仓估计 80–160 次临界 <100，先数再测。"),
 ("r426-novell-tactical-bond","Novell Tactical Bond 债券篮子 6 月动量 top-3","blog","Allocate Smartly / Tactfolio",
  "https://allocatesmartly.com/paul-novells-tactical-bond-strategy/",
  "债券 ETF 篮子 6 月收益持前 3，正且胜 BIL 否则现金。","bond-rotation",["r17-faber-tactical-yield"],
  "backlog——原版含 BNDX 窗口 <15 年，IGOV 替代属改编待定。"),
 ("r427-caa-defensive","Classical Asset Allocation Defensive 目标波动 5%（Keller et al.）","paper","SSRN 2606884 / TuringTrader",
  "https://www.turingtrader.com/portfolios/keller-classical-asset-allocation/",
  "13612 动量作预期收益 + CLA 有效前沿取 5% 目标波动组合，月度。","keller-caa",["r104-adaptive-asset-allocation","r428-caa-offensive"],
  "backlog——universe 与权重上限公开源不一致，确认原文参数后测。"),
 ("r428-caa-offensive","Classical Asset Allocation Offensive 目标波动 10%（Keller et al.）","paper","SSRN 2606884 / PortfolioWiser",
  "https://www.portfoliowiser.com/strategies/classical-asset-allocation-offensive",
  "同 r427 目标波动 10%。","keller-caa",["r427-caa-defensive"],
  "backlog——同 r427。"),
 ("r436-graham-index-cn","格雷厄姆指数股债动态仓位 沪深300/国债ETF","paper","吴紫璇 Finance 金融 2026",
  "https://pdf.hanspub.org/fin_1141354.pdf",
  "G=(1/PE-TTM)/10年国债收益率，股票仓位=clip(G-1,0,1)，差>3% 调仓。","cn-allocation",["r15-fed-model","r286-rsrs-csi500-timing"],
  "backlog——akshare 沪深300 PE 与国债收益率接口本轮未探通，探通并数调仓次数后测。"),
 ("r437-fed-net-liquidity-spy","Fed 净流动性 30/90 日均线择时 SPY","blog","tradecalculate 净流动性规则",
  "https://www.tradecalculate.com/blog/beyond-interest-rates-how-net-liquidity",
  "净流动性=WALCL-TGA-RRP，30 日均线上行且>90 日均线 risk-on 持 SPY 否则现金。","net-liquidity",
  ["r4-tga-liquidity-tilt","r4-nfci-financial-conditions"],
  "backlog——FRED 今日超时 WALCL 未拉齐，数据齐并数切换后测。"),
]

def entry(eid, meta, o, status, verdict, notes, trades):
    title, source, sname, url, claim, family, relatives, flaw = meta[:8]
    trials = meta[8] if len(meta) > 8 else 1
    return {"id": eid, "title": title, "kind": "strategy", "source": source,
            "source_name": sname, "source_url": url, "aliases": [],
            "date_added": DATE, "updated_by": "muse", "status": status,
            "verdict": verdict, "claim": claim, "baseline": "SPY buy-hold",
            "result": result_block(o, trades) if o else None, "priority": None,
            "tags": [family], "note_url": None, "notes": notes,
            "ready_to_trade": None, "trade_role": None, "key_flaw": flaw,
            "gate_version": "v2026-12-09", "family": family, "relatives": relatives,
            "trials": trials, "deployment": None, "date_updated": DATE}

def main():
    cat = json.load(open(os.path.join(HERE, "catalog.json")))
    ideas = cat["ideas"]; by_id = {x["id"]: x for x in ideas}
    results = {}
    for f in glob.glob(os.path.join(HERE, "results_r*.json")):
        o = json.load(open(f)); results[o["meta"]["id"]] = o
    # tested complete (META) + blocked exploratory (BLOCKED_META) + r344 update
    for eid, meta in META.items():
        num = eid.split("-")[0]
        o = results[num]
        trades = o["meta"].get("trades_legs") or 0
        cat_letter = meta[10] if len(meta) > 10 else ""
        meta_note = (f"{DATE} 实测（muse，全猎场第十一轮，类别 {cat_letter}；预注册见 backtests/2026-12-14/ 的 PRE_REGISTER_batch*）。"
                     f"亲戚：{'、'.join(meta[6])}。窗口 {o['window']['start']}→{o['window']['end']}，"
                     f"{o['window']['n_periods']} 期，分割点 {o['window']['split_date']}，{trades} 腿。"
                     f"缺陷：{meta[7]} {meta[8]} {CODE}")
        if eid.startswith(("r352-","r353-","r354-","r355-","r356-","r370-","r371-")):
            meta_note += " 同源亲戚：r199-emerging-wml、r239-kf-developed-smb 起的区域因子批（同 KF 数据图书馆、不同地区/因子），本条是美国单因子。"
        if eid == "r411-gw-dfr":
            meta_note += " 同源亲戚：r406-gw-log-dp 起的 Goyal-Welch 13 变量整批（同数据源、不同预测变量）。"
        if eid == "r356-kf-us-mom":
            meta_note += " 独立复核 recheck_r356.py（手写 OLS/NW，不 import gate.py）：t_ols 0.76/t_nw 0.91、留出段 alpha 年化 +1.09%，与主回测一致。"
        if eid == "r364-defense-first":
            meta_note += " 候选（t 离 3 差 0.18）：不算 win、不写研读笔记页、不给交易建议；规则 2025 年发表、整窗偏样本内是主要保留。"
        if eid == "r381-jkp-developed-momentum":
            meta_note += " 候选（t 离 3 差 0.11）：不算 win、不写研读笔记页、不给交易建议；153 特征整批中的一格，多重检验保留。"
        status = o["tier"] if o["tier"] != "killed" else "killed"
        _notes = notes_for(eid, o, meta_note)
        if o["tier"] == "candidate": _notes = "【候选】" + _notes
        if o["tier"] == "provisional": _notes = "【暂定】" + _notes
        verdict = o["tier"] if o["tier"] != "killed" else "fail"
        e = entry(eid, meta, o, status, verdict, _notes, trades)
        e["trials"] = meta[9] if len(meta) > 9 else 1
        if o["tier"] == "candidate":
            e["ready_to_trade"] = "低（候选，未过门，不给交易建议）"
        if eid in by_id:
            e["date_added"] = by_id[eid]["date_added"]
            ideas[ideas.index(by_id[eid])] = e
        else:
            ideas.append(e)
    # blocked exploratory with results
    for num, meta in BLOCKED_META.items():
        eid = meta[0]
        if f"r{num}" in results:
            o = results[f"r{num}"]; trades = o["meta"].get("trades_legs") or 0
            meta_note = (f"{DATE} 探索性回测（muse，全猎场第十一轮，类别 A；exploratory，不合规、不记 win、不计测试量）。"
                         f"切换 {trades} 次 <100，按规则判 blocked。亲戚：{'、'.join(meta[7])}。"
                         f"窗口 {o['window']['start']}→{o['window']['end']}，{o['window']['n_periods']} 期。"
                         f"缺陷：{meta[8]} 放弃救援：改阈值/中位数窗是调参。{CODE}")
            if "-gw-" in eid:
                meta_note += " 同源亲戚：r406-gw-log-dp、r411-gw-dfr（Goyal-Welch 13 变量整批，同数据源不同变量）。"
            notes = notes_for(eid, o, meta_note)
            e = entry(eid, meta[1:], o, "backlog", "blocked", notes, trades)
            e["trials"] = 13 if "gw-" in eid else 1
        else:
            sk = {}
            p = os.path.join(HERE, f"skipped_r{num}.json")
            if os.path.exists(p): sk = json.load(open(p))
            notes = (f"{DATE} 探索性探针（muse，全猎场第十一轮，类别 A）：切换 {sk.get('switches',0)} 次 <100 且信号退化"
                     f"（{sk.get('degenerate','全程恒定仓位')}），gate 拒绝出判定，判 blocked。"
                     f"亲戚：{'、'.join(meta[7])}、r411-gw-dfr（同源整批）。缺陷：{meta[8]} 放弃救援：改中位数窗是调参。{CODE}")
            e = entry(eid, meta[1:], None, "backlog", "blocked", notes, sk.get("switches", 0))
            e["trials"] = 13
        ideas.append(e)
    # r344 update (existing backlog -> blocked exploratory)
    o = results["r344"]; x = by_id["r344-epu-timing-spy"]
    meta_note = (f"{DATE} 探索性回测（muse，全猎场第十一轮，类别 H；exploratory，不合规、不记 win、不计测试量）。"
                 f"EPU 月度新闻指数滞后 1 月与 60 月滚动中位数比较，高于中位数持 SPY 否则现金（风险溢价方向预注册定死）；"
                 f"切换 46 次 <100 判 blocked。窗口 {o['window']['start']}→{o['window']['end']}，251 期。"
                 f"缺陷：方向文献冲突；日频 EPU 免费口子未通。放弃救援：反向版切换数同样 <100。{CODE}")
    x["status"] = "backlog"; x["verdict"] = "blocked"
    x["result"] = result_block(o, 46)
    x["notes"] = notes_for("r344-epu-timing-spy", o, meta_note)
    x["updated_by"] = "muse"; x["date_updated"] = DATE; x["gate_version"] = "v2026-12-09"
    # backlog additions
    for eid, title, source, sname, url, claim, family, relatives, note in BACKLOG:
        if eid in by_id: continue
        ideas.append({"id": eid, "title": title, "kind": "strategy", "source": source,
                      "source_name": sname, "source_url": url, "aliases": [],
                      "date_added": DATE, "updated_by": "muse", "status": "backlog",
                      "verdict": None, "claim": claim, "baseline": "SPY buy-hold",
                      "result": None, "priority": None, "tags": [family], "note_url": None,
                      "notes": f"{DATE} 新点子（muse，全猎场第十一轮）。状态：{note} 亲戚：{'、'.join(relatives)}。",
                      "ready_to_trade": None, "trade_role": None, "key_flaw": None,
                      "gate_version": "v2026-12-09", "family": family,
                      "relatives": relatives, "trials": 1, "deployment": None,
                      "date_updated": DATE})
    cat["updated"] = DATE
    with open(os.path.join(HERE, "catalog_new.json"), "w") as f:
        json.dump(cat, f, indent=1, ensure_ascii=False); f.write("\n")
    from collections import Counter
    print("total", len(ideas), Counter((x.get("status"), x.get("verdict")) for x in ideas))

if __name__ == "__main__":
    main()
