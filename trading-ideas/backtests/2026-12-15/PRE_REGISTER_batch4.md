# PRE_REGISTER batch4 — 2026-12-15 backlog 解锁 + 抢救
门/成本/切分同前。
- r419 ACM：上月 ACMTP10>0 月末持 IEF 否则现金，月频。数据 NY Fed ACMTermPremium.xls（xlrd 解析，模型重估修订历史为缺陷）。切换<100 则 blocked。
- r420 GPR：上月 GPR≤expanding 中位数（至少60月历史）持 SPY 否则现金，月频。数据 matteoiacoviello GPR xls。
- q069b 抢救（q069 TLT 月末5日 t2.98 死留出段 t0.67，诊断：月末再平衡买债效应留出段衰减）：扩窗为月末5日+次月头3日持 TLT，其余现金。trials=101。
- q099b 抢救（q099 GTAA t2.54 死留出段，诊断：高波动期回撤）：原权重×min(1,0.12/组合126日波动)，月频。trials=101。
- q045b 抢救（q045 vol regime 周频 t2.20 死留出段，诊断：周频切换换手13.9/年成本+whipsaw）：改月末检查 vol20<vol120 持 SPY 否则 TLT。trials=101。
其余 killed 放弃抢救理由见 catalog notes（无信号/留出段塌且改法收敛已杀家族/成本结构性）。
