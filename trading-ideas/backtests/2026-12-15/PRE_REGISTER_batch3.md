# PRE_REGISTER batch3 — 2026-12-15 quant-100 余行 25 条
门/成本/切分/trials=100 同 batch1。规则原文见 _work/quant100_SPEC.md 对应行：
q005 q006 q016 q018 q019 q020 q049 q055 q071 q072 q073 q074 q077 q078 q079 q080
q082 q083 q084 q086 q088 q094 q096 q097 q100（q100 复合 002/021/039/095，权重矩阵等权平均后 vol target）。
excess(n)=ret(n)-bill(n)，bill 用 Ken French RF 复利。gross cap: Σ|w|>1 时等比缩放。
