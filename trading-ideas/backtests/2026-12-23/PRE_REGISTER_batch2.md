# PRE_REGISTER batch2 ETF月频 r860-r863（2026-12-23，跑前写死）
门同batch1。纯多头现金CASH=max(0,1-多头权重)，现金吃RF；成本5/10/20bps单边按权重变化；月末信号次月持有（harness月末权重次日生效）；窗口各自数据共同起点至2026-11完整月（12月未完不入月频）；分割70/30。
r860 Varadi VIX Adaptive Momentum Top1：池SPY/VXF/EFA/AGG，BIL现金替代不入排名。月末VIX 40日SMA≤18用10月动量，>18且20日SMA<32用3月，>18且20日≥32用1月；动量=trailing总收益不跳月；Top1满仓，最强动量<0持现金(CASH)。VXF/BIL上市后共同窗约2007-06起，月数与换仓腿次先数，<180月或腿次<100降探索性blocked。trials≥4只测Top1。来源alphaarchitect.com两文（HUNT_catBD）。
r861 Systematic Investor Timing Luck：池DBC/EEM/EWJ/GLD/ICF/IEF/IEV/RWX/TLT/VTI，30日动量P_{t-1}/P_{t-31}-1（月末决策日t用t-1价），季度Top3等权，三偏移子组合各占1/3、分别在季内第1/2/3月末调仓，总权重平均。共同窗2006-10起。trials=12只测30日AVG。来源systematicinvestor.github.io/Timing-Luck。
r862 Dorsey Wright地域轮动：池PDP/PIZ/PIE，月末6月总收益排名持前2等权。共同窗2008-02起（PIZ/PIE 2008-01上市需6月回望后首信号，实际首持有月以代码为准并报月数）。改编声明：6月回望非原指数规则。trials≥6。
r863 S&P因子ETF轮动：池SDY/VIG/SPHQ/SPLV，月末12-1月收益（t-1月末对t-13月末）排名持前2等权。共同窗SPLV 2011-05起+12月回望，月数精确数，<180降探索性。trials≥8。
救援同batch1。
