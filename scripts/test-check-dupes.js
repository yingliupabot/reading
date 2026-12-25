#!/usr/bin/env node
// check-dupes.js 里「新点子是不是按现行的门判的」「OMS 结果写法对不对」「初筛成绩有没有写成字母」「没成绩的有没有写分组」「网页上的初筛标准和 gate.py 对不对得上」五段，和「网页上有没有老叫法」的测试。
// 造几份假的点子库，跑真的脚本，看退出码和报的话。跑法：node scripts/test-check-dupes.js
'use strict';
const fs = require('fs'), os = require('os'), path = require('path');
const { spawnSync } = require('child_process');

const BLOG = '<h2>2026-12-24</h2><article class="article-card" data-found-by="muse"><h3><a href="https://example.com/a">一篇测试文章</a></h3></article>';
const base = { id: 'r9001-x', title: '测试点子', updated_by: 'muse', date_added: '2026-12-26', source_url: 'https://example.com/r9001' };
const NEW = 'v2026-12-25', OLD = 'v2026-12-09';
const HIGH = { status: 'candidate', verdict: 'candidate', gate_version: NEW, tier: { grade: '初筛高分' } };
const FAIL = { status: 'killed', verdict: 'fail', gate_version: NEW, tier: { grade: '初筛不及格' } };

const GATE = fs.readFileSync(path.join(__dirname, '../trading-ideas/backtests/common/gate.py'), 'utf8');
const RULES = (fs.readFileSync(path.join(__dirname, '../trading-ideas/index.html'), 'utf8').match(/<section[^>]*id="rules"[\s\S]*?<\/section>/) || [''])[0];

function run(idea, page) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dupes-'));
  try {
    const put = (rel, text) => { const p = path.join(dir, rel); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, text); };
    put('读blog/index.html', BLOG);
    put('读blog/vault/vault.json', '{}');
    put('trading-ideas/ideas/catalog.json', JSON.stringify({ ideas: [{ ...base, ...idea, twin: undefined }, ...(idea.twin ? [{ ...base, ...idea, ...idea.twin, twin: undefined }] : [])] }));
    put('trading-ideas/ideas/lyra-killed.json', '{"ideas":[]}');
    put('trading-ideas/index.html', page || RULES);
    put('trading-ideas/backtests/common/gate.py', GATE);
    const r = spawnSync(process.execPath, [path.join(__dirname, 'check-dupes.js'), '--root', dir], { encoding: 'utf8' });
    return { code: r.status, out: r.stdout + r.stderr };
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
}

const cases = [
  // [说明, 条目, 退出码, 报的话里要有]
  ['旧门判死的，拦', { status: 'killed', verdict: 'fail', gate_version: OLD }, 1, OLD],
  ['旧门的 win，拦', { status: 'published', verdict: 'win', gate_version: OLD }, 1, OLD],
  ['没写门的版本，拦', { status: 'killed', verdict: 'fail' }, 1, '没写'],
  ['只改了版本号没跑 judge()，拦', { status: 'killed', verdict: 'fail', gate_version: NEW }, 1, '没有初筛成绩'],
  ['成绩写成旧叫法，拦', { status: 'candidate', verdict: 'candidate', gate_version: NEW, tier: { grade: 'win' } }, 1, '没有初筛成绩'],
  ['不及格却写成候选，拦', { ...FAIL, status: 'candidate', verdict: 'candidate' }, 1, 'killed / fail'],
  ['高分结论还写 win，拦', { ...HIGH, status: 'published', verdict: 'win' }, 1, 'candidate / candidate'],
  ['有成绩没写版本，拦', { status: 'backlog', verdict: null, wait: { group: '不打分', why: '交易太少：34 笔' }, tier: { grade: '初筛高分' } }, 1, '没写'],
  ['状态是候选但没结论，拦', { status: 'candidate', verdict: null }, 1, '没写'],
  ['没写加入日期，拦', { ...FAIL, date_added: undefined }, 1, '的 date_added 是「没写」'],
  ['加入日期写成别的样子，拦', { ...FAIL, date_added: '12/26/2026' }, 1, '的 date_added 是「12/26/2026」'],
  ['不及格写对了，过', FAIL, 0, '查重通过'],
  ['及格写对了，过', { ...HIGH, tier: { grade: '初筛及格' } }, 0, '查重通过'],
  ['高分写成了研读页，过', { ...HIGH, status: 'published' }, 0, '查重通过'],
  ['成绩写成字母，拦', { ...HIGH, tier: { grade: 'B' } }, 1, '的 tier.grade 是「B」'],
  ['旧条目的成绩写成字母，也拦', { ...HIGH, date_added: '2026-12-01', tier: { grade: 'A' } }, 1, '的 tier.grade 是「A」'],
  ['还写「等数据」，拦', { ...HIGH, verdict: 'inconclusive', tier: { grade: '等数据' } }, 1, '的 tier.grade 是「等数据」'],
  ['备注里写字母，拦', { ...HIGH, notes: '【B】2026-12-26 全段 t 2.5' }, 1, '的 notes 里写了「【B】」'],
  ['交易建议里写字母，拦', { ...FAIL, ready_to_trade: '🔴 不建议：C 档未过分层门' }, 1, '的 ready_to_trade 里写了「C 档」'],
  ['数据拿不到的备注里写「等数据」三个字，过', { status: 'backlog', verdict: 'blocked', gate_version: NEW, wait: { group: '缺东西', why: '缺数据：木材期货' }, notes: '免费口子未通。等数据。' }, 0, '查重通过'],
  ['网页里写字母，拦', HIGH, 1, '第 2 行写了「A 档」', '<p>\n<b>A 档</b></p>'],
  ['不打分写对了，过', { status: 'backlog', verdict: 'blocked', gate_version: NEW, wait: { group: '不打分', why: '交易太少：34 笔' }, tier: { grade: '不打分' } }, 0, '查重通过'],
  ['还用老叫法「不评」，拦', { status: 'backlog', verdict: 'blocked', gate_version: NEW, wait: { group: '不打分', why: '交易太少：34 笔' }, tier: { grade: '不评' } }, 1, 'grade 只能是'],
  ['分组还用老叫法「没法打分」，拦', { status: 'backlog', verdict: 'blocked', gate_version: NEW, wait: { group: '没法打分', why: '交易太少：34 笔' }, tier: { grade: '不打分' } }, 1, '的 wait.group 是「没法打分」'],
  ['拿不到数据、没跑 judge() 的 blocked，过', { status: 'backlog', verdict: 'blocked', gate_version: NEW, wait: { group: '缺东西', why: '缺数据：木材期货' } }, 0, '查重通过'],
  ['还没测、写了分组的，过', { status: 'backlog', verdict: null, wait: { group: '能测', why: '数据：SPY 日线', first: true } }, 0, '查重通过'],
  ['没成绩又没写分组，拦', { status: 'backlog', verdict: null }, 1, '的 wait.group 是「没写」'],
  ['旧条目没写分组，也拦', { date_added: '2026-12-01', status: 'backlog', verdict: 'blocked' }, 1, '的 wait.group 是「没写」'],
  ['分组写成别的词，拦', { status: 'backlog', verdict: null, wait: { group: '待扒', why: '以后再说' } }, 1, '的 wait.group 是「待扒」'],
  ['分组没写理由，拦', { status: 'backlog', verdict: null, wait: { group: '缺东西', why: ' ' } }, 1, 'wait.why 没写'],
  ['测过不打分的写成能测，拦', { status: 'backlog', verdict: 'blocked', gate_version: NEW, tier: { grade: '不打分' }, wait: { group: '能测', why: '数据：SPY 日线' } }, 1, '该写「不打分」'],
  ['老条目不在范围，写了不打分和理由，过', { date_added: '2026-12-01', status: 'candidate', verdict: 'candidate', wait: { group: '不打分', why: '不在范围：加密币' } }, 0, '查重通过'],
  ['老条目不在范围，什么都没写，拦', { date_added: '2026-12-01', status: 'candidate', verdict: 'candidate' }, 1, '的 wait.group 是「没写」'],
  ['发了研读页、没有成绩的写成能测，拦', { status: 'published', verdict: null, wait: { group: '能测', why: '数据：SPY 日线' } }, 1, '该写「不打分」'],
  ['网页正文里有老叫法，拦', FAIL, 1, '行写了「旧门」', RULES + '\n<option>旧门：未过门</option>'],
  ['网页代码的字里有老叫法，拦', FAIL, 1, '行写了「没法打分」', RULES + '\n<script>\n  var x = { a: "没法打分" };\n</script>'],
  ['老叫法只在代码注释和认备注的正则里，过', FAIL, 0, '查重通过', RULES + '\n<script>\n  // 旧门那时候的写法\n  var re = /过门|候选/;\n</script>'],
  ['每日简报卡片是脚本生成的，不查，过', FAIL, 0, '查重通过', RULES + '\n<!-- DAILY-DIGEST-CARD:START -->\n<p>待扒 3 条</p>\n<!-- DAILY-DIGEST-CARD:END -->'],
  ['有了成绩还留着分组，拦', { ...FAIL, wait: { group: '能测', why: '数据：SPY 日线' } }, 1, '把 wait 删掉'],
  ['正在测的留着分组，过', { status: 'in_progress', verdict: null, wait: { group: '能测', why: '数据：SPY 日线' } }, 0, '查重通过'],
  ['OMS 没过，写对了，过', { ...HIGH, oms: { pass: false, on: '2026-12-24', next: '2027-12-28' } }, 0, '查重通过'],
  ['OMS 过了，没写再看的日子，过', { ...HIGH, oms: { pass: true, on: '2026-12-24' } }, 0, '查重通过'],
  ['OMS 结果写成一句话，拦', { ...HIGH, oms: '没过' }, 1, 'OMS 结果写法不对'],
  ['OMS 结果的 pass 写成字，拦', { ...HIGH, oms: { pass: 'false', on: '2026-12-24' } }, 1, 'OMS 结果写法不对'],
  ['OMS 结果没写哪天测完，拦', { ...HIGH, oms: { pass: false } }, 1, 'OMS 结果写法不对'],
  ['OMS 结果再看的日子写成了话，拦', { ...HIGH, oms: { pass: false, on: '2026-12-24', next: '明年底' } }, 1, 'OMS 结果写法不对'],
  ['网页上没有初筛标准，拦', FAIL, 1, '没有「初筛标准」', '<p>初筛高分</p>'],
  ['初筛标准收进要点开的地方，拦', FAIL, 1, '要点开才看得到', '<details>' + RULES + '</details>'],
  ['网页上的线和 gate.py 对不上，拦', FAIL, 1, '全段 t ≥ 2', RULES.replace('全段 t ≥ 2', '全段 t ≥ 1.5')],
  ['新发表的不加线这句被删，拦', FAIL, 1, '发表不到一年是好事', RULES.replace('发表不到一年是好事', '')],
  ['只是文章的研读页，写了不打分，过', { status: 'published', verdict: null, wait: { group: '不打分', why: '只是文章，没有能测的规则' } }, 0, '查重通过'],
  ['只是文章的研读页，没写，拦', { status: 'published', verdict: null }, 1, '的 wait.group 是「没写」'],
  ['同一个 TradingView 脚本换个国家域名又收一次，没点名，拦（写成两条）', { ...FAIL, source_url: 'https://www.tradingview.com/script/bA9UFcgj-SPY-Bear', twin: { id: 'r9002-y', title: '另一个标题', date_added: '2026-12-27', source_url: 'https://in.tradingview.com/script/bA9UFcgj-x/' } }, 1, '同一个来源（tradingview:bA9UFcgj）'],
  ['两个不同的 TradingView 脚本，过', { ...FAIL, source_url: 'https://www.tradingview.com/script/bA9UFcgj-SPY-Bear', twin: { id: 'r9002-y', title: '另一个标题', date_added: '2026-12-27', source_url: 'https://www.tradingview.com/script/DV1Y6awM-SPY-Bear' } }, 0, '查重通过'],
  ['换门以前的旧条目，不查', { date_added: '2026-12-23', status: 'killed', verdict: 'fail', gate_version: OLD }, 0, '查重通过'],
];

let bad = 0;
for (const [name, idea, code, text, page] of cases) {
  const r = run(idea, page);
  const ok = r.code === code && r.out.includes(text) && (code === 0 || idea.oms != null || idea.twin || /写成字母|写字母|等数据|老叫法/.test(name) || r.out.includes('AGENT.md「规则改动记录」') || r.out.includes('ideas/README.md 的 wait'));
  if (!ok) { bad++; console.log('没过：' + name + '\n  期望退出码 ' + code + ' 且含「' + text + '」，实际 ' + r.code + '\n' + r.out.replace(/^/gm, '    ')); }
}
console.log(bad ? bad + ' 条没过' : 'ALL OK（' + cases.length + ' 条）');
process.exit(bad ? 1 : 0);
