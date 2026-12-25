#!/usr/bin/env node
// check-dupes.js 里「新点子是不是按现行的门判的」和「OMS 结果写法对不对」两段的测试。
// 造几份假的点子库，跑真的脚本，看退出码和报的话。跑法：node scripts/test-check-dupes.js
'use strict';
const fs = require('fs'), os = require('os'), path = require('path');
const { spawnSync } = require('child_process');

const BLOG = '<h2>2026-12-24</h2><article class="article-card" data-found-by="muse"><h3><a href="https://example.com/a">一篇测试文章</a></h3></article>';
const base = { id: 'r9001-x', title: '测试点子', updated_by: 'muse', date_added: '2026-12-24', source_url: 'https://example.com/r9001' };
const NEW = 'v2026-12-23', OLD = 'v2026-12-09';
const A = { status: 'candidate', verdict: 'candidate', gate_version: NEW, tier: { grade: 'A' } };

function run(idea) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dupes-'));
  try {
    const put = (rel, text) => { const p = path.join(dir, rel); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, text); };
    put('读blog/index.html', BLOG);
    put('读blog/vault/vault.json', '{}');
    put('trading-ideas/ideas/catalog.json', JSON.stringify({ ideas: [{ ...base, ...idea }] }));
    put('trading-ideas/ideas/lyra-killed.json', '{"ideas":[]}');
    const r = spawnSync(process.execPath, [path.join(__dirname, 'check-dupes.js'), '--root', dir], { encoding: 'utf8' });
    return { code: r.status, out: r.stdout + r.stderr };
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
}

const cases = [
  // [说明, 条目, 退出码, 报的话里要有]
  ['旧门判死的，拦', { status: 'killed', verdict: 'fail', gate_version: OLD }, 1, OLD],
  ['旧门的 win，拦', { status: 'published', verdict: 'win', gate_version: OLD }, 1, OLD],
  ['没写门的版本，拦', { status: 'killed', verdict: 'fail' }, 1, '没写'],
  ['只改了版本号没跑 judge()，拦', { status: 'killed', verdict: 'fail', gate_version: NEW }, 1, '没有档位'],
  ['档位写成旧叫法，拦', { status: 'candidate', verdict: 'candidate', gate_version: NEW, tier: { grade: 'win' } }, 1, '没有档位'],
  ['C 档却写成候选，拦', { status: 'candidate', verdict: 'candidate', gate_version: NEW, tier: { grade: 'C' } }, 1, 'killed / fail'],
  ['A 档结论还写 win，拦', { status: 'published', verdict: 'win', gate_version: NEW, tier: { grade: 'A' } }, 1, 'candidate / candidate'],
  ['有档位没写版本，拦', { status: 'backlog', verdict: null, tier: { grade: 'A' } }, 1, '没写'],
  ['状态是候选但没结论，拦', { status: 'candidate', verdict: null }, 1, '没写'],
  ['C 档写对了，过', { status: 'killed', verdict: 'fail', gate_version: NEW, tier: { grade: 'C' } }, 0, '查重通过'],
  ['B 档写对了，过', { status: 'candidate', verdict: 'candidate', gate_version: NEW, tier: { grade: 'B' } }, 0, '查重通过'],
  ['A 档写成了研读页，过', { status: 'published', verdict: 'candidate', gate_version: NEW, tier: { grade: 'A' } }, 0, '查重通过'],
  ['等数据写对了，过', { status: 'candidate', verdict: 'inconclusive', gate_version: NEW, tier: { grade: '等数据' } }, 0, '查重通过'],
  ['不评写对了，过', { status: 'backlog', verdict: 'blocked', gate_version: NEW, tier: { grade: '不评' } }, 0, '查重通过'],
  ['拿不到数据、没跑 judge() 的 blocked，过', { status: 'backlog', verdict: 'blocked', gate_version: NEW }, 0, '查重通过'],
  ['还没扒的，不查', { status: 'backlog', verdict: null }, 0, '查重通过'],
  ['OMS 没过，写对了，过', { ...A, oms: { pass: false, on: '2026-12-24', next: '2027-12-28' } }, 0, '查重通过'],
  ['OMS 过了，没写再看的日子，过', { ...A, oms: { pass: true, on: '2026-12-24' } }, 0, '查重通过'],
  ['OMS 结果写成一句话，拦', { ...A, oms: '没过' }, 1, 'OMS 结果写法不对'],
  ['OMS 结果的 pass 写成字，拦', { ...A, oms: { pass: 'false', on: '2026-12-24' } }, 1, 'OMS 结果写法不对'],
  ['OMS 结果没写哪天测完，拦', { ...A, oms: { pass: false } }, 1, 'OMS 结果写法不对'],
  ['OMS 结果再看的日子写成了话，拦', { ...A, oms: { pass: false, on: '2026-12-24', next: '明年底' } }, 1, 'OMS 结果写法不对'],
  ['资料型的研读页，不查', { status: 'published', verdict: null }, 0, '查重通过'],
  ['换门以前的旧条目，不查', { date_added: '2026-12-23', status: 'killed', verdict: 'fail', gate_version: OLD }, 0, '查重通过'],
];

let bad = 0;
for (const [name, idea, code, text] of cases) {
  const r = run(idea);
  const ok = r.code === code && r.out.includes(text) && (code === 0 || idea.oms != null || r.out.includes('AGENT.md「规则改动记录」'));
  if (!ok) { bad++; console.log('没过：' + name + '\n  期望退出码 ' + code + ' 且含「' + text + '」，实际 ' + r.code + '\n' + r.out.replace(/^/gm, '    ')); }
}
console.log(bad ? bad + ' 条没过' : 'ALL OK（' + cases.length + ' 条）');
process.exit(bad ? 1 : 0);
