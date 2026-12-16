import json, copy
cat=json.load(open('catalog_live.json'))
by={x['id']:x for x in cat['ideas']}
def res(name):
    d=json.load(open(f'results_{name}.json')); return d
def result_obj(d):
    f,h=d['full'],d['holdout']
    seg={}
    for k in ('screen','holdout','full','bear','non_bear'):
        v=d['segments'].get(k)
        if isinstance(v,dict) and 'sharpe' in v:
            seg[k]={'n':v['n'],'sharpe':round(v['sharpe'],3),'spy_sharpe':round(v['spy_sharpe'],3),'gate':round(v['spy_sharpe'],3)}
    seg['gate_version']='v2026-12-09'; seg['vs_spy']=True
    cs=d.get('cost_sensitivity') or {}
    return {
     'sample':d['window']['start']+'->'+d['window']['end'],
     'sharpe':round(d['segments']['full']['sharpe'],3),
     'baseline_sharpe':round(d['segments']['full']['spy_sharpe'],3),
     'strategy':'%+.2f%%'%(d['cumulative']['strategy_total']*100),
     'baseline':'%+.2f%%'%(d['cumulative']['spy_total']*100),
     'excess_pp':round((d['cumulative']['strategy_total']-d['cumulative']['spy_total'])*100,2),
     'max_dd':'%.2f%%'%(d['max_drawdown']['strategy']*100),
     'trades':d.get('legs'),
     'segments':seg,
     'alpha_t':round(f['t_gate'],2),'alpha_ols':round(f['t_ols'],2),'alpha_nw':round(f['t_nw'],2),
     'alpha_ann':round(f['alpha_annual']*100,2),'beta':round(f['beta'],3),
     'holdout_t':round(h['t_gate'],2),'holdout_alpha_ann':round(h['alpha_annual']*100,2),
     'holdout_sharpe':round(d['segments']['holdout']['sharpe'],3) if 'holdout' in d['segments'] else None,
     'dsr':None,'spa_p':None,'pbo':None,
     'ff_alpha_ann':round(d['ff']['ff_alpha_ann']*100,2) if d.get('ff') else None,
     'ff_alpha_t':round(d['ff']['ff_alpha_t'],2) if d.get('ff') else None,
     'factor_tilt':d['ff'].get('factor_tilt') if d.get('ff') else None,
     'cost_stress_tier':cs.get('10',{}).get('tier'),
     'turnover_per_year':round(d.get('turnover_per_year',0),2),
     'cost_drag_bps_per_year':round(d.get('cost_drag_bps_per_year',0),1),
     'gate_tier':d['tier'],'label':d.get('label'),
     'cash_convention':d.get('cash_convention'),
    }
def notes_text(name,d,extra,death,rescue):
    f,h=d['full'],d['holdout']; cs=d.get('cost_sensitivity') or {}
    seg=d['segments']
    def sh(k): return seg[k]['sharpe'] if k in seg else float('nan')
    def ss(k): return seg[k]['spy_sharpe'] if k in seg else float('nan')
    return (f"2026-12-16 全猎场第十三轮（muse；规则跑前写进 PRE_REGISTER，见 backtests/2026-12-16/；现行门 v2026-12-09，gate.py evaluate(n_eff=450)，win 门槛 3.69）。{extra}\n"
    f"窗口 {d['window']['start']}→{d['window']['end']}（{d['window']['n_periods']} 期，分割点 {d['window']['split_date']}）。全窗口 alpha 年化 {f['alpha_annual']*100:+.2f}%、beta {f['beta']:.2f}、t_ols {f['t_ols']:.2f} / t_nw {f['t_nw']:.2f}，t={f['t_gate']:.2f}（门 3.69）；留出段 alpha 年化 {h['alpha_annual']*100:+.2f}%、t {h['t_gate']:.2f}、Sharpe {sh('holdout'):.2f}；10bps t {cs.get('10',{}).get('t_gate',float('nan')):.2f}。标签「{d.get('label')}」。\n"
    f"分段 Sharpe（rf=0）：筛选 {sh('screen'):.2f} 对 SPY {ss('screen'):.2f}；留出 {sh('holdout'):.2f} 对 {ss('holdout'):.2f}；熊市 {sh('bear'):.2f} 对 {ss('bear'):.2f}；全窗 {sh('full'):.2f} 对 {ss('full'):.2f}。累计（累计口径）{d['cumulative']['strategy_total']*100:+.1f}% 对 SPY {d['cumulative']['spy_total']*100:+.1f}%，年化 {d['annualized']['strategy']*100:+.2f}%/年 对 {d['annualized']['spy']*100:+.2f}%/年，最大回撤 {d['max_drawdown']['strategy']*100:.1f}% 对 SPY {d['max_drawdown']['spy']*100:.1f}%。腿次 {d.get('legs')}，换手 {d.get('turnover_per_year',0):.2f}/年，成本拖累约 {d.get('cost_drag_bps_per_year',0):.0f}bps/年。现金口径：{d.get('cash_convention')}。\n"
    f"死因：{death}\n抢救：{rescue}\n代码：trading-ideas/backtests/2026-12-16/（results_{name}.json）。")

# updates to backlog
updates=[
 ('r368-elm-eey-valuation','r368','FRED 恢复解锁实测。亲戚 r15-fed-model、r369-elm-eey-momentum。','全窗口 t 0.45，离候选线 2 差 1.55；留出段 alpha -4.63%/年 t -2.63。估值择时低 beta、alpha 近零，留出段反噬。','放弃：alpha 近零且留出为负，改参数即拟合；r369 动量版规则未抠全仍 backlog。'),
 ('r437-fed-net-liquidity-spy','r437','FRED 恢复解锁实测（WALCL/WTREGEN 滞后7日、RRP滞后1日）。亲戚 r4-tga-liquidity-tilt、r4-nfci-financial-conditions。','全窗口 t 0.46，离 2 差 1.54；净流动性均线择时无 alpha，熊市段 Sharpe -0.65 差于 SPY -0.44。','放弃：信号与价格同期、领先性不足，变体收敛到已杀流动性家族。'),
]
for eid,name,extra,death,rescue in updates:
    x=by[eid]; d=res(name)
    x['status']='killed'; x['verdict']='fail'; x['result']=result_obj(d)
    x['notes']=notes_text(name,d,extra,death,rescue)
    x['updated_by']='muse'; x['date_updated']='2026-12-16'
    x['ready_to_trade']='🔴 不建议：未过门（killed）'; x['trade_role']='只当组合零件'

new=[
 # id,title,claim,source,source_name,url,tags,family,relatives,trials,extra,death,rescue,key_flaw
 ('r592-aqr-momentum-index-large-cap','AQR 动量指数（美大/中盘）纯多头官方序列','top33% 12-1动量市值加权季度重构，月度官方收益序列，2006-01→2026-11','paper','AQR Momentum Indices Monthly','https://www.aqr.com/Insights/Datasets/Momentum-Indices-Monthly',['momentum','index'],'aqr-momentum-index',['r356-kf-us-mom','r593-aqr-momentum-index-small-cap','r594-aqr-momentum-index-international'],3,'A类候选 AB-3a。亲戚 r356（KF Mom 多空因子）、r593/r594 同批。成本拖累假设换手4/年。','全窗口 t -0.68，alpha -0.88%/年；纯多头动量 beta≈1、无对 SPY alpha。','放弃：同家族三条全负 alpha，改对冲版即已测动量多空家族。','指数不可直接投资、费用未含；成本为假设拖累。'),
 ('r593-aqr-momentum-index-small-cap','AQR 动量指数（美小盘）纯多头官方序列','top33% 12-1动量市值加权季度重构，月度官方序列','paper','AQR Momentum Indices Monthly','https://www.aqr.com/Insights/Datasets/Momentum-Indices-Monthly',['momentum','index','small-cap'],'aqr-momentum-index',['r592-aqr-momentum-index-large-cap','r594-aqr-momentum-index-international'],3,'A类 AB-3b，亲戚 r592/r594。','t -0.71，alpha -1.70%/年，beta 1.17。','放弃：同 r592。','同 r592。'),
 ('r594-aqr-momentum-index-international','AQR 动量指数（国际）纯多头官方序列','top33% 12-1动量市值加权季度重构，月度官方序列','paper','AQR Momentum Indices Monthly','https://www.aqr.com/Insights/Datasets/Momentum-Indices-Monthly',['momentum','index','international'],'aqr-momentum-index',['r592-aqr-momentum-index-large-cap','r593-aqr-momentum-index-small-cap'],3,'A类 AB-3c，亲戚 r592/r593。','t -1.28，alpha -2.57%/年。','放弃：同 r592。','同 r592。'),
 ('r595-qs-six-etf-channel-breakout','QS 六ETF 50/40日通道突破最多3槽','SPY/TLT/GLD/EEM/EFA/DBC收盘破50日高入场1/3、破40日低退出，最多3槽','blog','Quantified Strategies 2026-12-15','https://quantifiedstrategies.substack.com/p/backtested-breakout-trading-strategies',['breakout','etf'],'qs-channel',['sweep-donchian','r336-cooper-expansion-breakout','r434-clenow-breakout-basket','r595b-qs-channel-spy-core-rescue'],7,'B类 AB-2，同文7策略选1。亲戚 sweep-donchian/r336/r434。独立复核 recheck_r595 alpha+3.67%/年 NW t1.73 对上。','t 1.61 离候选线2差0.39，且留出段 alpha -3.42%/年 t -0.84 双死；防御性低beta在牛市留出段拖累。','已抢救 r595b（50% SPY核心），仍 killed，通道家族关闭。','作者从7策略点名赢家；同日抢槽排序为补裁定。'),
 ('r595b-qs-channel-spy-core-rescue','QS通道抢救：50% SPY核心+50%通道袖','r595 通道袖减半加 SPY 常持核心','blog','Quantified Strategies（抢救变体）','https://quantifiedstrategies.substack.com/p/backtested-breakout-trading-strategies',['breakout','rescue'],'qs-channel',['r595-qs-six-etf-channel-breakout'],7,'r595 一次抢救，针对低beta牛市拖累。','t 1.61 同原版（alpha缩放），留出 alpha -1.71%/年 t -0.84 仍死。','放弃：核心只缩放 alpha 不改 t，机制在留出段无边。','同 r595。'),
 ('r596-quantpedia-vixm-rsi-overlay','Quantpedia VIXM RSI上穿1日做多波动 overlay（探索性）','SPY100%+RSI(6)上穿80当日叠加VIXM100%持有1日','blog','Quantpedia 2026-12-16','https://quantpedia.com/timing-volatility-with-rsi-a-potential-crisis-hedge-for-equities/',['volatility','rsi'],'vixm-rsi',['r2-vxth-tailhedge','r20-rsi2-short-vix'],24,'A/B类 AB-1，24配置作者点名80/6；信号60次<100 blocked探索性。亲戚 r2-vxth/r20-rsi2。','blocked：信号60<100；探索性 t 0.02。','不救：降阈值即网格拟合。','VIXM腿权重原文未给，按字面100%裁定；信号太少。'),
 ('r597-initial-claims-trend-timing','初请失业金趋势择时 SPY（探索性）','ICSA 4周均值26周变化<=0持SPY否则现金，月末检查','paper','FRED ICSA 劳动力领先指标符号规则','https://fred.stlouisfed.org/series/ICSA',['macro','timing'],'macro-timing',['r23-sahm-switch','r347-lethargic-asset-allocation'],1,'FRED恢复新测。亲戚 r23-sahm/r347。腿次49<100 blocked探索性。','blocked：腿次49<100；探索性 t 0.40，留出 alpha -3.33%/年。','放弃：切换太少且留出为负。','修订后数据；月检切换稀疏。'),
 ('r598-building-permits-yoy-timing','建筑许可同比择时 SPY/SHY（探索性）','PERMIT同比>0持SPY否则SHY，月末滞后1月','paper','FRED PERMIT','https://fred.stlouisfed.org/series/PERMIT',['macro','housing'],'macro-timing',['r591-spy-housing-starts-timing'],1,'亲戚 r591 HOUST（已killed，许可领先开工）。腿次91<100 blocked探索性。','blocked：腿次91<100；探索性 t 1.10，留出 alpha -2.03%/年。','放弃：与 r591 同家族同死法。','修订后数据。'),
 ('r599-michigan-sentiment-contrarian','密歇根信心逆向择时 SPY/SHY（探索性）','UMCSENT同比<0持SPY否则SHY，月末滞后1月','paper','FRED UMCSENT','https://fred.stlouisfed.org/series/UMCSENT',['macro','sentiment'],'macro-timing',['r597-initial-claims-trend-timing'],1,'腿次93<100 blocked探索性。','blocked：腿次93<100；探索性 t -2.21 方向为负。','放弃：逆向方向本身为负。','修订后数据。'),
 ('r600-pkw-buyback-hedged','PKW 回购指数多/空SPY月调对冲版','多100% PKW空100% SPY月末再平衡','paper','Nasdaq US BuyBack Achievers','https://indexes.nasdaq.com/docs/1845-Q18%20DRB%20Research%20Paper_0824.pdf',['buyback','hedged'],'factor-etf-hedged',['r17-shareholder-yield','r601-sdy-dividend-aristocrats-hedged','r602-splv-low-vol-hedged','r603-prf-rafi-hedged','r604-pdp-dorsey-rs-hedged'],5,'C类 C1。亲戚 r17-shareholder-yield 及同批 r601-r604。','t -1.70，alpha -2.58%/年；回购篮子对冲后为负。','放弃：beta中性版收敛到已杀因子家族。','ETF费用已含价格；借券费下限假设。'),
 ('r601-sdy-dividend-aristocrats-hedged','SDY 股息贵族多/空SPY月调对冲版','多100% SDY空100% SPY月末再平衡','paper','S&P High Yield Dividend Aristocrats','https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-dividend-etf-sdy',['dividend','hedged'],'factor-etf-hedged',['r23-div-aristocrats','r586-sp500-dividend-yield-ls','r600-pkw-buyback-hedged'],5,'C类 C2，股息家族代表（DVY/VIG/SCHD/HDV排后backlog）。亲戚 r23/r586。','t -1.17，alpha -2.23%/年。','放弃：股息对冲 alpha 为负，同家族其余只记backlog不测。','同 r600。'),
 ('r602-splv-low-vol-hedged','SPLV 低波多/空SPY月调对冲版','多100% SPLV空100% SPY月末再平衡，2011-07起','paper','S&P 500 Low Volatility','https://www.sec.gov/Archives/edgar/data/83246/000114420413005374/v333678_fwp.pdf',['low-vol','hedged'],'factor-etf-hedged',['r10-bab-splv-sphb','r96-sp500-low-volatility-decile','r600-pkw-buyback-hedged'],5,'C类 C5。亲戚 r10-bab/r96。窗口15.4年月频刚过下限、无2008熊市。','t -0.47，留出 alpha -6.94%/年 t -1.91。','放弃：美元中性低波即空beta，牛市必亏。','窗口无完整熊市。'),
 ('r603-prf-rafi-hedged','PRF RAFI基本面加权多/空SPY月调对冲版','多100% PRF空100% SPY月末再平衡','paper','FTSE RAFI US 1000','https://research.ftserussell.com/products/downloads/ftse_rafi_indexes_methodology_overview.pdf',['rafi','value','hedged'],'factor-etf-hedged',['r19-fundamental-index','r600-pkw-buyback-hedged'],5,'C类 C6。亲戚 r19-fundamental-index。','t -2.41，alpha -2.82%/年。','放弃：基本面加权对冲 alpha 显著为负。','同 r600。'),
 ('r604-pdp-dorsey-rs-hedged','PDP Dorsey相对强度多/空SPY月调对冲版','多100% PDP空100% SPY月末再平衡','paper','Dorsey Wright Technical Leaders','https://indexes.nasdaq.com/docs/methodology_DorseyWrightTechnicalIndexes.pdf',['relative-strength','hedged'],'factor-etf-hedged',['r69-sector-rs-rotation','r600-pkw-buyback-hedged'],5,'C类 C7。亲戚 r69。RS公式专有、ETF可交易。','t -1.92，留出 alpha -10.15%/年 t -2.62。','放弃：RS指数对冲后留出塌陷。','RS公式专有。'),
 ('r605-pring-kst-spy','Pring KST动量振荡 SPY多/现金','KST(10,15,20,30)>信号线SMA9持SPY否则现金','book','Pring KST 1992','https://tradingdefined.com/know-sure-thing',['technical','momentum'],'oscillator-timing',['sweep-macd-strategy','sweep-trix','r606-ehlers-laguerre-rsi-spy'],1,'E类 E-1。亲戚 sweep-macd/sweep-trix。','t -0.13，alpha -0.26%/年；振荡交叉无边、成本吃掉。','放弃：与MACD/TRIX已杀家族收敛。','只测机械交叉版，背离主观部分未纳入。'),
 ('r606-ehlers-laguerre-rsi-spy','Ehlers Laguerre RSI SPY多/现金','LaRSI上穿0.2买、下穿0.8卖，gamma0.5收盘输入','book','Ehlers Cybernetic Analysis 2004','https://chartlabs.io/guides/laguerre-rsi-laguerre-filter',['technical','rsi'],'oscillator-timing',['sweep-fisher','r605-pring-kst-spy'],1,'E类 E-2。亲戚 sweep-fisher/RSI家族。外部日内测试为负已注。','t -1.32，alpha -2.60%/年。','放弃：状态机滞后、牛市空仓拖累。','原版(H+L)/2输入，本版收盘。'),
 ('r607-kf-factor-timing-tstat','KF五因子12月t统计量符号择时','SMB/HML/RMW/CMA/Mom过去12月t>0持有1/5否则现金，月调','paper','QuantModelBench baseline arXiv:2612.22068','https://arxiv.org/abs/2612.22068',['factor-timing'],'factor-timing',['r352-kf-us-smb','r356-kf-us-mom'],1,'G类 G-1，读Blog卡baseline机械展开改编版。亲戚 r352-r356无条件因子批。现金口径待统一重算。','t 1.39 离2差0.61；留出 alpha+3.30%/年 t1.44 过留出但全窗不够。','不救：换窗口即拟合；等新数据自然延长。','论文因子集/t定义未给全，改编规格；纸面因子不可直接交易。'),
 ('r608-spy-bear-regime-short','SPY熊市反弹做空系统（探索性）','250日线下2%+5日线上+RSI3上穿70做空，破5日线或升破250日线退出','community','TradingView thetrading','https://in.tradingview.com/script/bA9UFcgj-SPY-Bear-Regime-Short-System/',['short','bear'],'bear-short',['sweep-rsi2-connors'],1,'D类 D1，入场64次<100 blocked探索性。','blocked：入场64<100；探索性 t 2.37 但留出 alpha -0.94%/年。','不救：放宽条件即拟合。','信号稀疏；保证金占用未建模。'),
 ('r609-eia-gasoline-inventory-uga','EIA汽油库存季节偏离→UGA多空','库存5年同周z<-0.5多UGA、z>0.5空UGA，周信号','paper','EIA WGTSTUS1（r4规格改编）','https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WGTSTUS1&f=W',['eia','gasoline'],'eia-inventory',['r4-crude-inventory-surprise','r293-eia-natgas-storage-ung'],3,'H类 H-1改编版。亲戚 r4原油（killed）/r293天然气backlog。','t -2.42，alpha -16.76%/年，累计-98.2%（累计口径）；UGA衰减+信号反向。','放弃：与r4同死法，EIA库存家族关闭（天然气r293数据门另计）。','UGA换月衰减极大；改编无文献背书。'),
]
resmap={'r592':'r592','r593':'r593','r594':'r594','r595':'r595','r595b':'r595b','r596':'r596','r597':'r597','r598':'r598','r599':'r599','r600':'r600','r601':'r601','r602':'r602','r603':'r603','r604':'r604','r605':'r605','r606':'r606','r607':'r607','r608':'r608','r609':'r609'}
for (eid,title,claim,source,sname,url,tags,family,rel,trials,extra,death,rescue,flaw) in new:
    key=eid.split('-')[0]; d=res(key)
    blocked=d['tier']=='blocked'
    x={'id':eid,'title':title,'kind':'strategy','source':source,'source_name':sname,'source_url':url,
       'aliases':[],'date_added':'2026-12-16','updated_by':'muse','status':'backlog' if blocked else 'killed',
       'verdict':'blocked' if blocked else 'fail','claim':claim,'baseline':'SPY buy-hold',
       'result':result_obj(d),'priority':None,'tags':tags,'note_url':None,
       'notes':notes_text(key,d,extra,death,rescue),
       'ready_to_trade':'🔴 不建议：未过门','trade_role':'只当组合零件','key_flaw':flaw,
       'gate_version':'v2026-12-09','family':family,'relatives':rel,'trials':trials,
       'deployment':None,'date_updated':'2026-12-16'}
    cat['ideas'].append(x)

backlog=[
 ('r610-dvy-select-dividend-hedged','DVY精选股息多/空SPY对冲版（排后）','多100% DVY空100% SPY月调','paper','Dow Jones U.S. Select Dividend','https://www.marketbeat.com/stocks/NASDAQ/DVY/',['dividend','hedged'],'factor-etf-hedged',['r601-sdy-dividend-aristocrats-hedged'],'C类C3，股息家族代表r601已killed alpha为负，同家族排后不测，等新机制。'),
 ('r611-vig-dividend-growers-hedged','VIG股息增长多/空SPY对冲版（排后）','多100% VIG空100% SPY月调','paper','S&P U.S. Dividend Growers','https://www.tradingview.com/symbols/AMEX-VIG/profile/',['dividend','hedged'],'factor-etf-hedged',['r601-sdy-dividend-aristocrats-hedged'],'C类C4，同r610排后；2021指数切换须声明。'),
 ('r612-schd-dividend100-hedged','SCHD股息100多/空SPY对冲版（排后）','多100% SCHD空100% SPY月调','paper','Dow Jones U.S. Dividend 100','https://stockanalysis.com/etf/schd/',['dividend','hedged'],'factor-etf-hedged',['r601-sdy-dividend-aristocrats-hedged'],'C类C8，同r610排后。'),
 ('r613-hdv-dividend-yield-focus-hedged','HDV股息率焦点多/空SPY对冲版（排后）','多100% HDV空100% SPY月调','paper','Morningstar Dividend Yield Focus','https://www.tradingview.com/symbols/AMEX-HDV/profile/',['dividend','hedged'],'factor-etf-hedged',['r601-sdy-dividend-aristocrats-hedged'],'C类C9，专有筛选，同r610排后。'),
 ('r614-ms-map-trend-qis','Morgan Stanley MAP Trend QIS指数（条件）','20ETF日度风险预算x趋势信号x5%波动目标','paper','MS MAP Trend SEC 424B2 annex','https://www.sec.gov/Archives/edgar/data/895421/000183988222004429/ms4283_424b2-02345.htm',['qis','trend'],'qis',['r504-gs-momentum-builder-qis'],'C类C10条件候选：EMA衰减/波动回望近似参数须预注册冻结后测。亲戚r504。'),
 ('r615-jpm-etf-efficiente5-qis','JPMorgan ETF Efficiente 5 QIS（条件）','12ETF月度6月动量优化波动<=5%','paper','JPM ETF Efficiente 5','https://www.sec.gov/Archives/edgar/data/19617/000095010312000065/crt_dp28011-fwp.pdf',['qis','optimization'],'qis',['r504-gs-momentum-builder-qis','r614-ms-map-trend-qis'],'C类C11条件候选：集中度限制抠全+tie-breaking冻结后测。'),
 ('r616-pacer-cash-cows-fcf-ev','Pacer Cash Cows FCF/EV（条件）','Russell1000 FCF/EV前100 FCF加权季重构','paper','Solactive Pacer US Cash Cows 100','https://www.paceretfs.com/products/COWZ',['fcf','value'],'cash-cows',['r21-quant-value'],'C类C16：前瞻共识筛选无免费历史口子，改编版须明标或等数据。'),
 ('r617-btc-cme-weekend-gap-fade','BTC CME周末缺口回补fade（机制已取消）','周末缺口>=1%反向开仓目标周五收盘','blog','ripbacktest CME gap test','https://ripbacktest.com/posts/bitcoin-cme-gap-fill/',['btc','gap'],'btc-gap',['r581-btc-monday-effect'],'H类H-2红旗：CME 2026-05-29起24/7机制取消、外部同规格测试为负，结构性不测，记backlog/blocked。'),
]
for (eid,title,claim,source,sname,url,tags,family,rel,note) in backlog:
    cat['ideas'].append({'id':eid,'title':title,'kind':'strategy','source':source,'source_name':sname,'source_url':url,
      'aliases':[],'date_added':'2026-12-16','updated_by':'muse','status':'backlog','verdict':'blocked',
      'claim':claim,'baseline':'SPY buy-hold','result':None,'priority':None,'tags':tags,'note_url':None,
      'notes':'2026-12-16 全猎场第十三轮新点子（muse）。状态：backlog——'+note,
      'ready_to_trade':None,'trade_role':None,'key_flaw':note,'gate_version':'v2026-12-09',
      'family':family,'relatives':rel,'trials':1,'deployment':None,'date_updated':'2026-12-16'})

cat['updated']='2026-12-16'
with open('catalog_new.json','w') as f:
    json.dump(cat,f,ensure_ascii=False,indent=1); f.write('\n')
print(len(cat['ideas']))
