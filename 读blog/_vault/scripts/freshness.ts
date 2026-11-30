/**
 * 扫一遍所有 git 来源的技能和待提炼的仓库,记下上游最后一次提交的日期。
 *
 *   npm run freshness
 *
 * 写进 freshness.json,不提交(每周的定时任务会一起提交)。一年没提交的,网页上灰掉。
 */
import { writeFile } from 'node:fs/promises'

import { readCatalog } from '../lib/catalog.js'
import { isStale, lastCommitDate, readFreshness, repoKey } from '../lib/freshness.js'
import { readLeads } from '../lib/leads.js'
import { FRESHNESS_FILE, LEADS_FILE, SKILLS_ROOT } from './paths.js'

const skills = (await readCatalog(SKILLS_ROOT)).filter((s) => s.source?.type === 'git')
const leads = await readLeads(LEADS_FILE)
const repos = new Set([
  ...skills.map((s) => repoKey(s.source!.location)),
  // 论文、视频、播客没有仓库可查
  ...Object.entries(leads)
    .filter(([, lead]) => lead.type === 'repo')
    .map(([repo]) => `https://github.com/${repo}`),
])

const freshness = await readFreshness(FRESHNESS_FILE)
const today = new Date().toISOString().slice(0, 10)
const stale: string[] = []
const failed: string[] = []

for (const repo of repos) {
  try {
    freshness[repo] = { lastCommit: await lastCommitDate(repo), checkedAt: today }
    if (isStale(freshness[repo].lastCommit)) stale.push(`${repo}(${freshness[repo].lastCommit})`)
  } catch (error) {
    // 偶发的网络错误保留上次的记录;仓库真没了由 check-updates 记成「上游已消失」
    failed.push(`${repo}: ${error instanceof Error ? error.message.split('\n')[0] : String(error)}`)
  }
}

const entries = Object.entries(freshness)
  .filter(([repo]) => repos.has(repo))
  .sort(([a], [b]) => a.localeCompare(b))
await writeFile(FRESHNESS_FILE, `${JSON.stringify(Object.fromEntries(entries), null, 2)}\n`, 'utf8')

console.log(`查了 ${repos.size} 个仓库`)
console.log(`  久未维护(一年没提交):${stale.length ? stale.join('、') : '无'}`)
if (failed.length) {
  console.log('  查不到(下次再试):')
  for (const f of failed) console.log(`    ${f}`)
  process.exitCode = 1
}
