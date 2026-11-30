/**
 * 重新生成 读blog/vault/vault.json —— Knowledge Vault 页面读的数据。
 *
 *   npm run page
 *
 * 改了归档(skills/、library.json、leads.json、freshness.json、upstream.json)之后跑一次,
 * 生成的 vault.json 和改动一起提交。页面本身是 ../vault/index.html,直接改那个文件。
 * 导出规则(字段白名单、许可、和点子库去重)见 lib/public-export.ts。
 *
 * 写之前查一道泄漏:跑的人的 git 身份、本机用户名和机器名(数据和页面都查);
 * 自己写的备注里的邮箱和本机路径。查出问题就不写。
 * 内容没变就沿用上一份的 generatedAt,不会只因为时间戳多一个提交。
 */
import { execFileSync } from 'node:child_process'
import { readFile, writeFile } from 'node:fs/promises'
import { hostname, userInfo } from 'node:os'
import { join } from 'node:path'

import { readCatalog } from '../lib/catalog.js'
import { readFreshness } from '../lib/freshness.js'
import { readLeads } from '../lib/leads.js'
import { readLibrary } from '../lib/library.js'
import { buildPublicVault, findLeaks, keepTimestampIfUnchanged, personalMarkers, type ArchivedSkill, type PublicVault } from '../lib/public-export.js'
import { readUpstreamFile } from '../lib/upstream.js'
import { fail, FRESHNESS_FILE, LEADS_FILE, LIBRARY_FILE, PAGE_DIR, READING_ROOT, SKILLS_ROOT, UPSTREAM_FILE } from './paths.js'

/** 点子库的论文目录:已经在里面的论文,页面直接读它,vault.json 只记 id */
const catalogFile = join(READING_ROOT, 'trading-ideas', 'ideas', 'catalog.json')
const catalogIds = ((JSON.parse(await readFile(catalogFile, 'utf8')) as { ideas?: { id: string }[] }).ideas ?? []).map((i) => i.id)

async function readFirst(dir: string, names: string[]): Promise<string | null> {
  for (const name of names) {
    try {
      return await readFile(join(dir, name), 'utf8')
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== 'ENOENT') throw error
    }
  }
  return null
}

const skills: ArchivedSkill[] = []
for (const entry of await readCatalog(SKILLS_ROOT)) {
  const dir = join(SKILLS_ROOT, entry.name)
  skills.push({
    name: entry.name,
    description: entry.description,
    source: entry.source,
    raw: await readFile(join(dir, 'SKILL.md'), 'utf8'),
    licenseText: await readFirst(dir, ['LICENSE', 'LICENSE.md', 'LICENSE.txt']),
    notice: await readFirst(dir, ['NOTICE', 'NOTICE.md', 'NOTICE.txt']),
  })
}

const outFile = join(PAGE_DIR, 'vault.json')
let previous: PublicVault | null = null
try {
  previous = JSON.parse(await readFile(outFile, 'utf8')) as PublicVault
} catch {
  // 第一次生成,或者上一份坏了:都当没有
}

const built = buildPublicVault({
  skills,
  library: await readLibrary(LIBRARY_FILE),
  leads: await readLeads(LEADS_FILE),
  freshness: await readFreshness(FRESHNESS_FILE),
  upstream: await readUpstreamFile(UPSTREAM_FILE),
  catalogIds,
  domains: null,
  generatedAt: new Date().toISOString(),
})
const vault = keepTimestampIfUnchanged(previous, built.vault)

const gitConfig = (key: string) => {
  try {
    return execFileSync('git', ['config', key], { cwd: READING_ROOT, encoding: 'utf8' }).trim()
  } catch {
    return ''
  }
}
const markers = personalMarkers({ email: gitConfig('user.email'), name: gitConfig('user.name'), username: userInfo().username, hostname: hostname() })
const page = await readFile(join(PAGE_DIR, 'index.html'), 'utf8')
const problems = [
  ...findLeaks(vault, markers),
  ...markers.filter((m) => m.pattern.test(page)).map((m) => `vault/index.html 命中「${m.label}」`),
]
if (problems.length) fail(`页面数据里有不该公开的东西,没有写 vault.json:\n  ${problems.join('\n  ')}`)

await writeFile(outFile, `${JSON.stringify(vault, null, 2)}\n`, 'utf8')

const count = (type: string) => vault.leads.filter((l) => l.type === type).length
console.log(vault === built.vault ? `✓ 已写 ${outFile}` : `✓ 内容没变,${outFile} 保持原样`)
console.log(
  `  ${vault.domains.length} 个领域:技能 ${vault.skills.length} · 仓库 ${count('repo')} · 视频 ${count('video')} · 播客 ${count('podcast')} · ` +
    `论文 ${count('paper')}(另 ${vault.catalogPapers.length} 篇在点子库里,不另存)`,
)
for (const s of built.skipped) console.log(`  跳过 ${s.name}:${s.reason}`)
