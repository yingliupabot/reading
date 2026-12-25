#!/usr/bin/env node
// 查重：读 Blog 卡片 + 点子库。提交前跑，有重复就退出码非零。新点子不是按现行的门判的、初筛成绩写成字母的、没成绩又没写分组的，也非零。
// 两个 agent（Muse、Claude）都往这两处加东西，这是共用的一道闸，规则见 AGENT.md「查重」。
//
//   node scripts/check-dupes.js                 查仓库里现有文件（本地 checkout）
//   node scripts/check-dupes.js --remote        不用 checkout，直接读线上 main 的 raw 文件
//   node scripts/check-dupes.js --root <目录>   查另一份文件树（比如发布前的暂存版）
//   node scripts/check-dupes.js --url <链接> [--url ...] [--title <标题> ...]
//                                               选料前先问：这条链接/标题在读 Blog、Vault、点子库、lyra 里出现过没有
//   node scripts/check-dupes.js --next-id       点子库下一个可用的 r 编号
//
// 只用 Node 自带模块，没有依赖。

'use strict';
const fs = require('fs');
const path = require('path');

const RAW = 'https://raw.githubusercontent.com/yingliupabot/reading/main/';
const FILES = {
  blog: '读blog/index.html',
  vault: '读blog/vault/vault.json',
  catalog: 'trading-ideas/ideas/catalog.json',
  lyra: 'trading-ideas/ideas/lyra-killed.json',
  page: 'trading-ideas/index.html',
  gate: 'trading-ideas/backtests/common/gate.py',
};

// 同一个链接本来就该被多张卡共用的（节目主页，不是某一期的链接）。新增前先想清楚：
// 能给到单期链接就给单期链接，别往这里加。
const SHARED_LINK_OK = new Set([
  'allfeeds.ai/podcast/bvck7z38vk', // Stock Market Options Trading 节目主页，SMOT 204/205/206 共用
]);

// 这一天起新增的点子，和旧条目同一个来源链接时，notes 里必须点名那个亲戚的 id。
const RELATIVE_RULE_FROM = '2026-12-01';

// 现行的门，和从哪天起新增的点子必须按它判。换门时这两行跟着改，见 AGENT.md「规则改动记录」。
const GATE_VERSION = 'v2026-12-25';
const GATE_RULE_FROM = '2026-12-26';
// 初筛成绩对应的 status 和 verdict，照 AGENT.md「写进 catalog」。写成了研读页的，status 可以是 published。
const GRADES = {
  '初筛高分': ['candidate', 'candidate'],
  '初筛及格': ['candidate', 'candidate'],
  '初筛不及格': ['killed', 'fail'],
  '不打分': ['backlog', 'blocked'],
};
// 没有初筛成绩的分到哪一组，写在 wait.group。前三组在网页的「还没测」表；「不打分」的在「测过」表。
const WAIT_GROUPS = ['能测', '缺东西', '不用测', '不打分'];
// 用户 2026-12-25 定：测过的只有四种结论，一条只归一种；这些老叫法网页上不许再出现。
const OLD_NAMES = /旧门|过门|难定论|候选|暂定|资料型|重新打分|没法打分|不评|待扒|已杀/;

// ---------- 参数 ----------
const args = process.argv.slice(2);
const opt = { remote: false, root: path.resolve(__dirname, '..'), urls: [], titles: [], nextId: false };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--remote') opt.remote = true;
  else if (a === '--root') opt.root = path.resolve(args[++i]);
  else if (a === '--url') opt.urls.push(args[++i]);
  else if (a === '--title') opt.titles.push(args[++i]);
  else if (a === '--next-id') opt.nextId = true;
  else if (a === '-h' || a === '--help') { console.log(fs.readFileSync(__filename, 'utf8').split('\n').slice(1, 14).join('\n')); process.exit(0); }
  else { console.error('不认识的参数：' + a); process.exit(2); }
}

async function load(rel) {
  if (opt.remote) {
    const res = await fetch(RAW + encodeURI(rel) + '?t=' + Date.now(), { cache: 'no-store' });
    if (!res.ok) throw new Error('读不到线上文件 ' + rel + '（HTTP ' + res.status + '）');
    return await res.text();
  }
  return fs.readFileSync(path.join(opt.root, rel), 'utf8');
}

// ---------- 归一化 ----------
function decodeEntities(s) {
  return s.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
}

// 把链接压成一个“这是哪件东西”的钥匙：同一个仓库、同一篇论文、同一支视频，不管链接怎么写都撞得上。
function linkKey(raw) {
  if (!raw) return null;
  let u = decodeEntities(String(raw)).trim();
  let m;
  if ((m = u.match(/github\.com\/([\w.-]+)\/([\w.-]+)/i))) {
    const repo = m[2].replace(/\.git$/i, '');
    if (!/^(orgs|topics|trending|search|collections|sponsors)$/i.test(m[1])) return 'github:' + (m[1] + '/' + repo).toLowerCase();
  }
  if ((m = u.match(/arxiv\.org\/(?:abs|pdf|html)\/(\d{4}\.\d{4,5})/i))) return 'arxiv:' + m[1];
  if ((m = u.match(/abstract(?:_id)?=(\d{5,})/i)) && /ssrn/i.test(u)) return 'ssrn:' + m[1];
  if ((m = u.match(/(?:youtube\.com\/watch\?(?:.*&)?v=|youtu\.be\/|youtube\.com\/(?:shorts|live)\/)([\w-]{11})/i))) return 'youtube:' + m[1];
  if ((m = u.match(/doi\.org\/(10\.[^\s?#]+)/i))) return 'doi:' + m[1].toLowerCase();
  if ((m = u.match(/tradingview\.com\/script\/([\w]{6,})/i))) return 'tradingview:' + m[1];    // in.、www. 和后面的标题都不算，编号一样就是同一个脚本
  u = u.replace(/^https?:\/\//i, '').replace(/^www\./i, '').replace(/#.*$/, '');
  u = u.replace(/[?&](utm_[^=&]+|ref|source|fbclid|gclid|si)=[^&]*/gi, '').replace(/\?$/, '');
  u = u.replace(/\/+$/, '');
  return 'url:' + u.toLowerCase();
}

function titleKey(t) {
  return decodeEntities(String(t || '')).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
}

function bigrams(s) { const out = new Set(); for (let i = 0; i < s.length - 1; i++) out.add(s.slice(i, i + 2)); return out; }
function similarity(a, b) {
  if (!a || !b) return 0;
  const A = bigrams(a), B = bigrams(b);
  if (!A.size || !B.size) return 0;
  let n = 0; for (const g of A) if (B.has(g)) n++;
  return n / (A.size + B.size - n);
}

// ---------- 解析 ----------
function parseBlog(html) {
  const cards = [];
  const re = /<article\b[^>]*class="[^"]*article-card[^"]*"[^>]*>([\s\S]*?)<\/article>/g;
  let m;
  while ((m = re.exec(html))) {
    const body = m[1];
    const head = body.match(/<h3\b[^>]*>([\s\S]*?)<\/h3>/);
    const linkIn = (head ? head[1] : body).match(/href="(https?:\/\/[^"]+)"/) || body.match(/href="(https?:\/\/[^"]+)"/);
    const title = decodeEntities((head ? head[1] : '').replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
    const by = (m[0].match(/data-found-by="([^"]+)"/) || [])[1] || '?';
    const before = html.slice(0, m.index);
    const dates = before.match(/20\d\d-\d\d-\d\d(?=[^<]*<\/h2>)/g);
    cards.push({ title, link: linkIn ? linkIn[1] : null, key: linkIn ? linkKey(linkIn[1]) : null, by, section: dates ? dates[dates.length - 1] : '?' });
  }
  return cards;
}

function parseVault(json) {
  const v = JSON.parse(json);
  const out = [];
  for (const s of v.skills || []) out.push({ where: 'Vault 技能', title: s.name, link: s.url || s.repo, key: linkKey(s.url || s.repo) });
  for (const l of v.leads || []) out.push({ where: 'Vault 线索', title: l.idea || l.id, link: l.url, key: linkKey(l.url) });
  return out;
}

function parseCatalog(json) { const c = JSON.parse(json); return Array.isArray(c) ? c : c.ideas; }
function parseLyra(json) { const l = JSON.parse(json); return Array.isArray(l) ? l : l.ideas; }

// ---------- 检查 ----------
const errors = [], warns = [], gateErrors = [], omsErrors = [], wordErrors = [], waitErrors = [], ruleErrors = [], dateErrors = [];
const err = (s) => errors.push(s), warn = (s) => warns.push(s);

function checkBlog(cards) {
  const byKey = new Map();
  for (const c of cards) {
    if (!c.key) continue;
    if (!byKey.has(c.key)) byKey.set(c.key, []);
    byKey.get(c.key).push(c);
  }
  for (const [key, list] of byKey) {
    if (list.length < 2) continue;
    if (SHARED_LINK_OK.has(key.replace(/^url:/, ''))) continue;
    err('读 Blog 同一条内容出现 ' + list.length + ' 次（' + key + '）：\n' + list.map((c) => '      [' + c.section + ' · ' + c.by + '] ' + c.title).join('\n'));
  }
  const keyed = cards.map((c) => ({ c, k: titleKey(c.title) })).filter((x) => x.k.length >= 6);
  for (let i = 0; i < keyed.length; i++) for (let j = i + 1; j < keyed.length; j++) {
    const a = keyed[i], b = keyed[j];
    if (a.c.key && a.c.key === b.c.key) continue; // 上面已经报过或已豁免
    if (a.k === b.k) err('读 Blog 两张卡标题相同：\n      [' + a.c.section + '] ' + a.c.title + '\n      [' + b.c.section + '] ' + b.c.title);
    else if (similarity(a.k, b.k) >= 0.8) warn('读 Blog 两张卡标题很像，确认不是同一条：\n      [' + a.c.section + '] ' + a.c.title + '\n      [' + b.c.section + '] ' + b.c.title);
  }
}

function ideaNumber(id) { const m = String(id).match(/^r(\d+)/); return m ? +m[1] : null; }

function checkCatalog(ideas, lyra) {
  const ids = new Map(), titles = new Map();
  for (const it of ideas) {
    if (!it.id) { err('点子库有一条没有 id：' + (it.title || '?')); continue; }
    if (ids.has(it.id)) err('点子库 id 重复：' + it.id);
    ids.set(it.id, it);
    const tk = titleKey(it.title);
    if (tk) { if (titles.has(tk)) err('点子库标题相同：' + titles.get(tk).id + ' 和 ' + it.id + '（' + it.title + '）'); else titles.set(tk, it); }
    if (!it.updated_by) err('点子库 ' + it.id + ' 没写 updated_by');
    // 网页默认按加入日期排，没写或写错的会掉到最后；下面按日期查门的几步也会漏掉它
    if (!/^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/.test(it.date_added)) dateErrors.push(it.id + ' 的 date_added 是「' + (it.date_added || '没写') + '」，要写成 YYYY-MM-DD');
  }
  // 别名撞到别人的 id 或标题
  for (const it of ideas) for (const al of it.aliases || []) {
    const hit = ids.get(al) || titles.get(titleKey(al));
    if (hit && hit.id !== it.id) err('点子库 ' + it.id + ' 的别名「' + al + '」就是另一条 ' + hit.id);
  }
  // 和 lyra 已杀清单撞：同 id 或同标题
  for (const l of lyra) {
    const hit = ids.get(l.id) || titles.get(titleKey(l.title));
    if (hit && !(hit.aliases || []).includes(l.id) && hit.id !== l.id) warn('点子库 ' + hit.id + ' 和 lyra 已杀的 ' + l.id + ' 标题相同，确认是否同一条');
  }
  // 同一来源的亲戚：新条目必须在 notes 里点名
  const bySource = new Map();
  for (const it of ideas) {
    const k = linkKey(it.source_url);
    if (!k) continue;
    if (!bySource.has(k)) bySource.set(k, []);
    bySource.get(k).push(it);
  }
  for (const [k, list] of bySource) {
    if (list.length < 2) continue;
    for (const it of list) {
      if (!(it.date_added >= RELATIVE_RULE_FROM)) continue;
      const older = list.filter((o) => o.id !== it.id && o.date_added <= it.date_added);
      if (!older.length) continue;
      const text = (it.notes || '') + ' ' + JSON.stringify(it.related || []);
      const named = older.some((o) => text.includes(o.id) || (ideaNumber(o.id) !== null && new RegExp('\\br' + ideaNumber(o.id) + '[a-z]?\\b').test(text)));
      if (!named) err('点子库 ' + it.id + ' 和 ' + older.map((o) => o.id).join('、') + ' 同一个来源（' + k + '），notes 里要点名亲戚、写清差在哪');
    }
  }
}

// OMS 的结果写成别的样子，页面会显示错，所以在这里拦。
function checkOms(ideas) {
  const day = (d) => /^\d{4}-\d{2}-\d{2}$/.test(d);
  for (const it of ideas) {
    if (it.oms == null) continue;
    if (typeof it.oms.pass !== 'boolean' || !day(it.oms.on) || (it.oms.next != null && !day(it.oms.next))) {
      omsErrors.push(it.id + ' 的 oms 该写成 {"pass": true 或 false, "on": "YYYY-MM-DD"}，再看的日子写 next，现在是 ' + JSON.stringify(it.oms));
    }
  }
}

// 用户 2026-12-25 定：没有成绩的都要写 wait，写清是能测、缺东西、不用测还是不打分，加上理由。有了成绩就把 wait 删掉，不然网页会把它放错地方。
function checkWait(ideas) {
  for (const it of ideas) {
    const w = it.wait;
    if (it.status === 'in_progress') continue;
    const grade = it.tier && it.tier.grade;
    if ((GRADES[grade] && grade !== '不打分') || it.status === 'killed' || it.verdict === 'fail') {
      if (w != null) waitErrors.push(it.id + ' 已经是 ' + (grade || it.status) + ' 了，把 wait 删掉');
      continue;
    }
    if (!w || !WAIT_GROUPS.includes(w.group)) waitErrors.push(it.id + ' 的 wait.group 是「' + ((w && w.group) || '没写') + '」，只能写 ' + WAIT_GROUPS.join(' / '));
    else if (typeof w.why !== 'string' || !w.why.trim()) waitErrors.push(it.id + ' 的 wait.why 没写：能测的写数据从哪来，缺东西的写缺什么，不用测和不打分的写为什么');
    else if ((grade === '不打分' || it.status !== 'backlog') && w.group !== '不打分') waitErrors.push(it.id + ' 测过了、没有成绩，wait.group 该写「不打分」，现在是「' + w.group + '」');
  }
}

// 新点子是不是按现行的门判的。还没判的（没有成绩、正在测、只是文章）不查。
function checkGate(ideas) {
  for (const it of ideas) {
    if (!(it.date_added >= GATE_RULE_FROM)) continue;
    const judged = it.verdict != null || it.tier != null || !['backlog', 'in_progress', 'published'].includes(it.status);
    if (!judged) continue;
    if (it.gate_version !== GATE_VERSION) {
      gateErrors.push(it.id + ' 的 gate_version 是「' + (it.gate_version || '没写') + '」，现行的门是 ' + GATE_VERSION);
      continue;
    }
    if (it.verdict === 'blocked' && it.tier == null) continue; // 数据拿不到，没法跑 judge()
    const grade = it.tier && it.tier.grade;
    const want = GRADES[grade];
    if (!want) gateErrors.push(it.id + ' 没有初筛成绩：把 judge() 的输出整个放进 tier，grade 只能是 ' + Object.keys(GRADES).join(' / '));
    else if (it.verdict !== want[1] || (it.status !== want[0] && it.status !== 'published')) {
      gateErrors.push(it.id + ' 是「' + grade + '」，status / verdict 该写 ' + want.join(' / ') + '，现在是 ' + it.status + ' / ' + it.verdict);
    }
  }
}

// 用户 2026-12-25 定：初筛成绩不写字母，「等数据」删掉。所有条目的 tier.grade 都查；备注这类文字只查换字以后新增的；网页也查。
const LETTER = /【(?:[ABC]|等数据)】|(?<![A-Za-z])[ABC] ?档/;
function checkWords(ideas, page) {
  for (const it of ideas) {
    if (it.tier && it.tier.grade != null && !GRADES[it.tier.grade]) wordErrors.push(it.id + ' 的 tier.grade 是「' + it.tier.grade + '」，只能写 ' + Object.keys(GRADES).join(' / '));
    if (!(it.date_added >= GATE_RULE_FROM)) continue;
    for (const f of ['notes', 'kill_reason', 'ready_to_trade', 'key_flaw']) {
      const m = LETTER.exec(String(it[f] || ''));
      if (m) wordErrors.push(it.id + ' 的 ' + f + ' 里写了「' + m[0] + '」，换成上面那几个字');
    }
  }
  // 每日简报那张卡片是脚本生成的，页面显示时自己换字；代码里只看引号中的字，注释和认老备注用的正则不算
  let digest = false, code = false;
  page.split('\n').forEach((line, i) => {
    if (line.includes('DAILY-DIGEST-CARD:START')) digest = true;
    if (line.includes('DAILY-DIGEST-CARD:END')) digest = false;
    if (/^<script>\s*$/.test(line)) code = true;
    const shown = code ? (line.replace(/^\s*\/\/.*/, '').match(/"[^"]*"|'[^']*'/g) || []).join('\n') : line.replace(/<!--.*?-->|\/\*.*?\*\//g, '');
    const m = LETTER.exec(line) || (!digest && !line.includes('OLD_WORDS =') && OLD_NAMES.exec(shown));
    if (m) wordErrors.push(FILES.page + ' 第 ' + (i + 1) + ' 行写了「' + m[0] + '」');
  });
}

// 用户 2026-12-25 定：初筛标准直接摆在网页「测过」表格上方，不用点开；发表不到一年不加线。网页上的数字要和 gate.py 的常数一样。
function checkRules(page, gate) {
  const at = page.search(/<section[^>]*id="rules"/), end = at < 0 ? -1 : page.indexOf('</section>', at);
  if (end < 0) { ruleErrors.push('网页上没有「初筛标准」那一块（<section id="rules">），补回「测过」表格上方'); return; }
  const before = page.slice(0, at), count = (re) => (before.match(re) || []).length;
  if (count(/<details/g) > count(/<\/details>/g)) ruleErrors.push('「初筛标准」收进了 <details>，要点开才看得到，挪出来');
  const text = page.slice(at, end).replace(/<[^>]+>/g, '');
  const num = (name) => { const m = new RegExp('^' + name + ' = ([\\d.]+)', 'm').exec(gate); if (!m) throw new Error('gate.py 里找不到 ' + name); return +m[1]; };
  const years = (f) => { const m = new RegExp('^MIN_YEARS = .*"' + f + '": (\\d+)', 'm').exec(gate); if (!m) throw new Error('gate.py 的 MIN_YEARS 里找不到 ' + f); return m[1]; };
  for (const want of ['全段 t ≥ ' + num('T_OMS'), '全段 t ≥ ' + num('T_SITE'), '发表后 t ≥ ' + num('POST_T_MIN'), '不打分', '交易不到 ' + num('MIN_TRADES') + ' 笔',
    '日内不到 ' + years('日内') + ' 年', '周频不到 ' + years('周频') + ' 年', '月频不到 ' + years('月频') + ' 年', '发表不到一年是好事'])
    if (!text.includes(want)) ruleErrors.push('「初筛标准」里没有「' + want + '」，和 gate.py 对不上');
}

function nextId(ideas) {
  let max = 0;
  for (const it of ideas) { const n = ideaNumber(it.id); if (n !== null && n > max) max = n; }
  return 'r' + (max + 1);
}

// ---------- 选料前查询 ----------
function lookup(cards, vault, ideas, lyra) {
  let found = 0;
  const say = (q, where, what) => { found++; console.log('  命中 ' + where + '：' + what); };
  for (const u of opt.urls) {
    const k = linkKey(u);
    console.log('\n查链接 ' + u + '  →  ' + k);
    const before = found;
    for (const c of cards) if (c.key === k) say(u, '读 Blog [' + c.section + ' · ' + c.by + ']', c.title);
    for (const v of vault) if (v.key === k) say(u, v.where, v.title);
    for (const it of ideas) {
      const hay = [it.source_url, it.note_url, it.source, it.notes].filter(Boolean).join(' ');
      const urls = hay.match(/https?:\/\/[^\s"'）)\]]+/g) || [];
      if (urls.some((x) => linkKey(x) === k)) say(u, '点子库 ' + it.id + '（' + it.status + '）', it.title);
    }
    if (found === before) console.log('  没出现过');
  }
  for (const t of opt.titles) {
    const k = titleKey(t);
    console.log('\n查标题 ' + t);
    const before = found;
    const near = (x) => { const xk = titleKey(x); return xk && (xk === k || xk.includes(k) || k.includes(xk) || similarity(xk, k) >= 0.6); };
    for (const c of cards) if (near(c.title)) say(t, '读 Blog [' + c.section + ' · ' + c.by + ']', c.title);
    for (const v of vault) if (near(v.title)) say(t, v.where, v.title);
    for (const it of ideas) if (near(it.title) || (it.aliases || []).some(near) || near(it.id)) say(t, '点子库 ' + it.id + '（' + it.status + '）', it.title);
    for (const l of lyra) if (near(l.title) || near(l.id)) say(t, 'lyra 已杀 ' + l.id, l.title);
    if (found === before) console.log('  没出现过');
  }
  return found;
}

// ---------- 主流程 ----------
(async () => {
  const [blogHtml, vaultJson, catalogJson, lyraJson, page, gate] = await Promise.all([FILES.blog, FILES.vault, FILES.catalog, FILES.lyra, FILES.page, FILES.gate].map(load));
  const cards = parseBlog(blogHtml);
  const vault = parseVault(vaultJson);
  const ideas = parseCatalog(catalogJson);
  const lyra = parseLyra(lyraJson);
  if (!cards.length) { console.error('读 Blog 一张卡都没解析出来，页面结构变了？先修这个脚本。'); process.exit(2); }

  if (opt.nextId) { console.log(nextId(ideas)); return; }

  if (opt.urls.length || opt.titles.length) {
    const n = lookup(cards, vault, ideas, lyra);
    console.log('\n' + (n ? '有 ' + n + ' 处命中，别当新内容发。' : '都没出现过。'));
    process.exit(n ? 1 : 0);
  }

  checkBlog(cards);
  checkCatalog(ideas, lyra);
  checkGate(ideas);
  checkOms(ideas);
  checkWait(ideas);
  checkWords(ideas, page);
  checkRules(page, gate);

  const by = {}; for (const c of cards) by[c.by] = (by[c.by] || 0) + 1;
  console.log('读 Blog ' + cards.length + ' 张卡（' + Object.entries(by).map(([k, v]) => k + ' ' + v).join('，') + '）；Vault ' + vault.length + ' 条；点子库 ' + ideas.length + ' 条；lyra ' + lyra.length + ' 条。' + (opt.remote ? '（线上 main）' : ''));
  console.log('点子库下一个可用编号：' + nextId(ideas));
  for (const w of warns) console.log('\n提醒：' + w);
  for (const e of errors) console.log('\n重复：' + e);
  for (const e of gateErrors) console.log('\n没按现行的门判：' + e);
  if (gateErrors.length) console.log('\n门在 2026-12-25 换过。读 AGENT.md「规则改动记录」和「分层门」，用 gate.py 的 judge() 重判上面这几条再提交。自己存过 gate.py 副本的，先换成仓库里最新的。\n只更新读 Blog 的，上面这几条不是你加的就不用管，照常提交，在简报里写一句。');
  for (const e of omsErrors) console.log('\nOMS 结果写法不对：' + e);
  for (const e of wordErrors) console.log('\n初筛成绩写法不对：' + e);
  for (const e of waitErrors) console.log('\n没写分组：' + e);
  if (waitErrors.length) console.log('\n分组怎么写，见 trading-ideas/ideas/README.md 的 wait 一行。');
  for (const e of dateErrors) console.log('\n加入日期不对：' + e);
  if (dateErrors.length) console.log('\n网页默认按加入日期排，写错的会掉到最后。见 AGENT.md「规则改动记录」。');
  for (const e of ruleErrors) console.log('\n网页上的初筛标准不对：' + e);
  if (ruleErrors.length) console.log('\n标准以 AGENT.md「规则改动记录」和 gate.py 为准，两边一起改。');
  const bad = [];
  if (errors.length) bad.push(errors.length + ' 处重复');
  if (gateErrors.length) bad.push(gateErrors.length + ' 条没按现行的门判');
  if (omsErrors.length) bad.push(omsErrors.length + ' 条 OMS 结果写法不对');
  if (wordErrors.length) bad.push(wordErrors.length + ' 处初筛成绩写法不对');
  if (waitErrors.length) bad.push(waitErrors.length + ' 条没写清分组');
  if (dateErrors.length) bad.push(dateErrors.length + ' 条加入日期不对');
  if (ruleErrors.length) bad.push(ruleErrors.length + ' 处网页上的初筛标准不对');
  console.log('\n' + (bad.length ? '查重没过：' + bad.join('，') : '查重通过') + (warns.length ? '，' + warns.length + ' 条提醒' : '') + '。');
  process.exit(bad.length ? 1 : 0);
})().catch((e) => { console.error(String(e && e.message || e)); process.exit(2); });
