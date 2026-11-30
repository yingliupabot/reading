/**
 * 目录 = 文件系统本身。
 *
 * 没有 catalog.json 这种中心状态文件 —— 扫 skills/ 目录即可得到全部内容。
 * 少一份状态就少一处不同步的可能,也不需要任何服务器来维护它。
 *
 *   skills/<name>/SKILL.md      技能本体(带 YAML frontmatter)
 *   skills/<name>/source.json   出处:从哪来、什么版本、什么许可
 *   skills/<name>/runs/*.json   跑分结果
 */
import { readFile, readdir } from 'node:fs/promises'
import { join } from 'node:path'

import { parseSkill } from './skills/parse.js'

export type SkillSource = {
  /**
   * distilled = 自己从某份材料提炼的;location 是材料,origin 是材料本身的出处。
   * lead = leads.json 里的一条(仓库、论文、视频、播客),不在 skills/ 里,location 是它的地址
   */
  type: 'local' | 'git' | 'distilled' | 'lead'
  /** 只有 lead 有:仓库、论文、视频还是播客 */
  kind?: 'repo' | 'paper' | 'video' | 'podcast'
  location: string
  /** reading 站上对应的读后笔记 */
  reading?: string
  /** provenance:哪个 agent 最先找到的(reading-daily / vault-weekly),2026-11-07 起记 */
  foundBy?: string
  origin?: string
  skillPath?: string
  commit?: string | null
  license?: string | null
  importedAt: string
}

export type RunSummary = {
  id: string
  benchmark: string
  configuration: 'baseline' | 'with_skill'
  passed: boolean
  durationMs: number
  totalTokens: number | null
  ranAt: string
}

export type CatalogEntry = {
  name: string
  description: string
  source: SkillSource | null
  runs: RunSummary[]
}

async function readJson<T>(path: string): Promise<T | null> {
  try {
    return JSON.parse(await readFile(path, 'utf8')) as T
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return null
    throw error
  }
}

async function readRuns(skillDir: string): Promise<RunSummary[]> {
  let names: string[]
  try {
    names = await readdir(join(skillDir, 'runs'))
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return []
    throw error
  }
  const runs: RunSummary[] = []
  for (const name of names.filter((n) => n.endsWith('.json'))) {
    const run = await readJson<RunSummary>(join(skillDir, 'runs', name))
    if (run) runs.push(run)
  }
  return runs.sort((a, b) => b.ranAt.localeCompare(a.ranAt))
}

/** 扫描归档目录,返回全部技能。目录不存在时返回空数组(还没导入过任何东西)。 */
export async function readCatalog(skillsRoot: string): Promise<CatalogEntry[]> {
  let names: string[]
  try {
    names = (await readdir(skillsRoot, { withFileTypes: true }))
      .filter((entry) => entry.isDirectory())
      .map((entry) => entry.name)
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return []
    throw error
  }

  const entries: CatalogEntry[] = []
  for (const name of names.sort()) {
    const dir = join(skillsRoot, name)
    try {
      const parsed = await parseSkill(dir)
      entries.push({
        name: parsed.name,
        description: parsed.description,
        source: await readJson<SkillSource>(join(dir, 'source.json')),
        runs: await readRuns(dir),
      })
    } catch (error) {
      // 有个目录没有合法的 SKILL.md —— 报出来而不是静默跳过,否则你会以为它导入成功了
      console.warn(`  跳过 ${name}: ${error instanceof Error ? error.message : String(error)}`)
    }
  }
  return entries
}

/** 前端拿到的一条:归档本体 + 手写分类备注 + 用量 */
export type CatalogSkill = CatalogEntry & {
  /** 领域(前端、AI短剧……),library.json 里手写或每周任务打的 */
  domain: string | null
  tags: string[]
  note: string | null
  /** 只有待提炼的仓库有:能提炼成什么技能 */
  idea: string | null
  usage: { count: number; lastUsed: string | null }
  /** 公开热度:上游仓库的 GitHub 星数(stats.json,npm run stats 抓的)。非 GitHub 来源为 null */
  stars: number | null
  /** 上游仓库没了或目录删了(npm run check-updates 记的);归档里这份还在 */
  upstreamGone: { reason: string; since: string } | null
  /** 冷藏:60 天没用过(没用过的从收录那天算起)。构建时算 */
  cold: boolean
  /** 上游仓库最后一次提交的日期(freshness.json,npm run freshness 记的);没查过为 null */
  lastCommit: string | null
  /** 灰掉的原因:上游一年没提交、上游已消失、或手写的 outdated。null 就是正常的 */
  stale: string | null
}

export type Catalog = { generatedAt: string; skills: CatalogSkill[] }
