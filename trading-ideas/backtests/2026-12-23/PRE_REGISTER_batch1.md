# PRE_REGISTER batch1 KF批 r854-r859（2026-12-23 第20轮，跑前写死）
门 v2026-12-09，gate.evaluate(n_eff=450) win t≥3.69，暂定3.0-3.69，候选2-3，<2 killed；月频70/30分割 int向下；10bps硬门（10bps档tier=killed判killed，宽松读法与近轮一致，读法待用户定）；基准同期SPY；RF Ken French，官方多空 rebate=0 self_financing=False 现金腿0（用户2026-12-16批准统一口径，AGENT文字未同步处notes标明）；借券0.5%/年；成本每腿单边5/10/20bps，换手假设每月两腿全换 turnover 24/年（官方组合年重组者高估成本，保守）；Sharpe rf=0；FF6二次验证。
## r854 KF49行业1月动量多空
来源 Moskowitz-Grinblatt1999行业动量，数据KF 49_Industry_Portfolios VW月度。规则改编声明：月末按上月行业VW收益排序，多最高5行业等权(+20%每腿?每行业+0.2? 总多头1.0)，空最低5等权(-0.2每)，持有下月。注：权重总多1总空1。窗口2006-02→2026-10（首月需上月排序）。亲戚无industry momentum条目。trials原文规格2种，本条1种未比较。缺陷纸面不可直接交易、换手高。
## r855-r859 KF单变量十分位批
选择理由独立于结果：KF Univariate sorts共8个，E/P(r661)CF/P(r662)Beta(r663)已测，余5整批补齐 trials=5(连已测8)。
r855 D/P 多Hi10空Lo10(<=0列不入)；r856 RESVAR 多Lo10空Hi10；r857 VAR 多Lo10空Hi10；r858 AC 多Lo10空Hi10；r859 NI 多Lo10空Hi10。数据KF对应Portfolios_Formed_on_* VW月度首表。窗口2006-01→2026-10约250月。亲戚见HUNT_catAH。缺陷纸面、空腿借券。
救援规则：killed逐条诊断；同批同格/信号负且无成分可救则放弃写明；有真实成分且改法不收敛已杀才抢救一次，抢救预注册另写。
