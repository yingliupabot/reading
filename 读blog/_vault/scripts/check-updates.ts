/**
 * 检查所有 git 来源的技能:上游改了就重新导入,上游没了就记进 upstream.json。
 *
 *   npm run check-updates
 *
 * 不提交任何东西 —— 改动留在工作区,用 git diff 看,满意再提交(每周的定时任务会开成 PR)。
 * 重新导入会保留 runs/,library.json 里的标签备注也不受影响。
 */
import { writeFile } from 'node:fs/promises'

import { readCatalog } from '../lib/catalog.js'
import { importGitSkill } from '../lib/skills/import.js'
import { checkUpstream, readUpstreamFile } from '../lib/upstream.js'
import { SKILLS_ROOT, UPSTREAM_FILE } from './paths.js'

const skills = (await readCatalog(SKILLS_ROOT)).filter(
  (s) => s.source?.type === 'git' && s.source.commit && s.source.skillPath,
)
const upstream = await readUpstreamFile(UPSTREAM_FILE)
const today = new Date().toISOString().slice(0, 10)
const updated: string[] = []
const gone: string[] = []
const failed: string[] = []

for (const skill of skills) {
  const source = skill.source!
  try {
    const result = await checkUpstream(source)
    if (result.status === 'gone') {
      upstream[skill.name] = { status: 'gone', reason: result.reason, since: upstream[skill.name]?.since ?? today }
      gone.push(`${skill.name}(${result.reason})`)
      continue
    }
    delete upstream[skill.name]
    if (result.status === 'changed') {
      await importGitSkill({ skillsRoot: SKILLS_ROOT, repository: source.location, skillPath: source.skillPath! })
      updated.push(skill.name)
    }
  } catch (error) {
    // 网络之类的偶发错误:这次跳过,不当成「消失」
    failed.push(`${skill.name}: ${error instanceof Error ? error.message : String(error)}`)
  }
}

const entries = Object.entries(upstream).sort(([a], [b]) => a.localeCompare(b))
await writeFile(UPSTREAM_FILE, `${JSON.stringify(Object.fromEntries(entries), null, 2)}\n`, 'utf8')

console.log(`检查了 ${skills.length} 个 git 来源的技能`)
console.log(`  更新:${updated.length ? updated.join('、') : '无'}`)
console.log(`  上游消失:${gone.length ? gone.join('、') : '无'}`)
if (failed.length) {
  console.log(`  检查失败(下次再试):`)
  for (const f of failed) console.log(`    ${f}`)
  process.exitCode = 1
}
