/**
 * Knowledge Vault 的页面数据:从归档(skills/、library.json、leads.json……)生成 读blog/vault/vault.json。
 *
 * reading(yingliupabot/reading)是 public 仓库 + public Pages:没有构建步骤、没有 exclude、
 * 没有 Access,推上去的每个字节都公开,删了也还在 git 历史里。所以这里一律白名单:
 *
 *   - 领域可以只挑几个,也可以全部(domains 给 null;2026-11-30 起是全部)
 *   - 字段一个个写出来,不 spread:provenance、本机路径不进页面数据
 *   - 从 git 收的技能,归档里有许可原文(LICENSE)才导出;自己提炼的导出,链接指向材料的出处,
 *     提炼用的材料路径(location)不出去;本地目录导入的不导出
 *   - reading 的 catalog.json 里已经有的论文只记 id,页面从 catalog.json 读,不另存一份
 *
 * 写出去之前用 findLeaks 再查一遍,有问题就不写。见 scripts/page.ts。
 */
import type { SkillSource } from './catalog.js'
import { repoKey, staleReason, type FreshnessFile } from './freshness.js'
import type { Lead, Leads } from './leads.js'
import type { Library } from './library.js'
import type { UpstreamFile } from './upstream.js'

/** 归档里的一个技能,CLI 从 skills/<name>/ 读出来交给 buildPublicVault */
export type ArchivedSkill = {
  name: string
  description: string
  source: SkillSource | null
  /** SKILL.md 原文 */
  raw: string
  /** LICENSE 原文;没有就是 null,这个技能不导出 */
  licenseText: string | null
  /** Apache-2.0 的 NOTICE 原文,上游有才有 */
  notice: string | null
}

export type PublicSkill = {
  name: string
  /** git = 从上游仓库收的;distilled = 自己从某份材料提炼的 */
  kind: 'git' | 'distilled'
  domain: string
  description: string
  note: string | null
  tags: string[]
  /** owner/repo;自己提炼的没有 */
  repo: string | null
  /** 上游仓库;自己提炼的指向材料的出处 */
  url: string | null
  path: string | null
  commit: string | null
  /** 自己提炼的没有许可 */
  license: string | null
  licenseText: string | null
  notice: string | null
  body: string
  /** reading 站上的读后笔记 */
  reading: string | null
  importedAt: string
  lastCommit: string | null
  stale: string | null
}

export type PublicLead = {
  id: string
  type: Lead['type']
  domain: string
  url: string
  note: string
  idea: string | null
  tags: string[]
  reading: string | null
  license: string | null
  addedAt: string
  stale: string | null
}

export type PublicVault = {
  generatedAt: string
  /** 导出了的领域,按条数从多到少 */
  domains: string[]
  skills: PublicSkill[]
  leads: PublicLead[]
  /** 这些论文在 reading 的 trading-ideas/ideas/catalog.json 里,页面去那里读 */
  catalogPapers: { id: string; domain: string }[]
}

export type Skipped = { name: string; reason: string }

/** Windows 上 git 会把归档 checkout 成 CRLF;统一成 LF,同一份数据在哪台机器上导出都一样 */
const lf = (text: string) => text.replace(/\r\n/g, '\n')

export function buildPublicVault(input: {
  skills: ArchivedSkill[]
  library: Library
  leads: Leads
  freshness: FreshnessFile
  upstream: UpstreamFile
  /** reading 的 catalog.json 里全部条目的 id */
  catalogIds: string[]
  /** null = 全部领域 */
  domains: string[] | null
  generatedAt: string
  now?: number
}): { vault: PublicVault; skipped: Skipped[] } {
  const now = input.now ?? Date.now()
  const inScope = (domain: string) => input.domains === null || input.domains.includes(domain)
  const inCatalog = new Set(input.catalogIds)
  const skipped: Skipped[] = []
  const counts = new Map<string, number>()
  const count = (domain: string) => counts.set(domain, (counts.get(domain) ?? 0) + 1)

  const skills: PublicSkill[] = []
  for (const skill of [...input.skills].sort((a, b) => a.name.localeCompare(b.name))) {
    const entry = input.library[skill.name]
    const domain = entry?.domain
    if (domain === undefined || !inScope(domain)) continue
    const source = skill.source
    if (source?.type === 'distilled') {
      count(domain)
      skills.push({
        name: skill.name,
        kind: 'distilled',
        domain,
        description: skill.description,
        note: entry.note ?? null,
        tags: entry.tags ?? [],
        repo: null,
        url: source.origin ?? null,
        path: null,
        commit: null,
        license: null,
        licenseText: null,
        notice: null,
        body: lf(skill.raw),
        reading: source.reading ?? null,
        importedAt: source.importedAt,
        lastCommit: null,
        stale: staleReason(entry.outdated, false, null, now),
      })
      continue
    }
    if (source?.type !== 'git') {
      skipped.push({ name: skill.name, reason: '本地目录导入的,公开前要单独过一遍' })
      continue
    }
    if (!skill.licenseText) {
      skipped.push({ name: skill.name, reason: '归档里没有许可原文(LICENSE),补上再公开' })
      continue
    }
    const url = repoKey(source.location)
    const lastCommit = input.freshness[url]?.lastCommit ?? null
    count(domain)
    skills.push({
      name: skill.name,
      kind: 'git',
      domain,
      description: skill.description,
      note: entry.note ?? null,
      tags: entry.tags ?? [],
      repo: url.replace(/^https?:\/\/(github\.com\/)?/, ''),
      url,
      path: source.skillPath ?? null,
      commit: source.commit ?? null,
      license: source.license ?? '见许可原文',
      licenseText: lf(skill.licenseText),
      notice: skill.notice === null ? null : lf(skill.notice),
      body: lf(skill.raw),
      reading: source.reading ?? null,
      importedAt: source.importedAt,
      lastCommit,
      stale: staleReason(entry.outdated, Boolean(input.upstream[skill.name]), lastCommit, now),
    })
  }

  const leads: PublicLead[] = []
  const catalogPapers: PublicVault['catalogPapers'] = []
  for (const [id, lead] of Object.entries(input.leads).sort(([a], [b]) => a.localeCompare(b))) {
    if (!inScope(lead.domain)) continue
    count(lead.domain)
    if (lead.type === 'paper' && inCatalog.has(id)) {
      catalogPapers.push({ id, domain: lead.domain })
      continue
    }
    const lastCommit = lead.type === 'repo' ? (input.freshness[`https://github.com/${id}`]?.lastCommit ?? null) : null
    leads.push({
      id,
      type: lead.type,
      domain: lead.domain,
      url: lead.url ?? `https://github.com/${id}`,
      note: lead.note,
      idea: lead.idea ?? null,
      tags: lead.tags,
      reading: lead.reading ?? null,
      license: lead.license ?? null,
      addedAt: lead.addedAt,
      stale: staleReason(lead.outdated, false, lastCommit, now),
    })
  }

  const domains = [...counts].sort(([a, x], [b, y]) => y - x || a.localeCompare(b)).map(([domain]) => domain)
  return { vault: { generatedAt: input.generatedAt, domains, skills, leads, catalogPapers }, skipped }
}

export type Marker = { label: string; pattern: RegExp }

const escape = (text: string) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/**
 * 能认出「这是我」的东西:git 身份、本机用户名(只在路径里算)、机器名。
 * 值在运行时取,不写进代码 —— 这个文件本身也不该带着它们。
 */
export function personalMarkers(identity: { email?: string; name?: string; username?: string; hostname?: string }): Marker[] {
  const markers: Marker[] = []
  if (identity.email) markers.push({ label: 'git user.email', pattern: new RegExp(escape(identity.email), 'i') })
  if (identity.name) markers.push({ label: 'git user.name', pattern: new RegExp(escape(identity.name), 'i') })
  if (identity.username) markers.push({ label: '本机用户名', pattern: new RegExp(`[\\\\/]${escape(identity.username)}([\\\\/]|$)`, 'i') })
  if (identity.hostname) markers.push({ label: '本机机器名', pattern: new RegExp(escape(identity.hostname), 'i') })
  return markers
}

/**
 * 自己这边写的字段(备注、想法、标签)额外再查:任何邮箱、任何本机路径都不该有。
 * 上游的 SKILL.md、LICENSE 本来就是公开的,里面的示例路径、作者邮箱不算。
 */
const CURATED_MARKERS: Marker[] = [
  { label: '邮箱', pattern: /[\w.+-]+@[\w-]+(\.[\w-]+)+/ },
  { label: '本机路径', pattern: /\b[A-Za-z]:[\\/]|(^|[\s"'(])\/(Users|home)\// },
]
const CURATED_FIELDS = new Set(['note', 'idea', 'tags'])

/** 返回问题清单(一个字段一条),只说哪个字段命中了哪一类,不把命中的值本身打出来 */
export function findLeaks(vault: PublicVault, markers: Marker[]): string[] {
  const problems: string[] = []
  const check = (where: string, value: string, curated: boolean) => {
    const hits = (curated ? [...markers, ...CURATED_MARKERS] : markers).filter((m) => m.pattern.test(value)).map((m) => `「${m.label}」`)
    if (hits.length) problems.push(`${where} 命中 ${hits.join('')}`)
  }
  const walk = (prefix: string, item: Record<string, unknown>) => {
    for (const [field, value] of Object.entries(item)) {
      const curated = CURATED_FIELDS.has(field)
      if (typeof value === 'string') check(`${prefix}.${field}`, value, curated)
      else if (Array.isArray(value)) value.forEach((v, i) => typeof v === 'string' && check(`${prefix}.${field}[${i}]`, v, curated))
    }
  }
  for (const skill of vault.skills) walk(`skills[${skill.name}]`, skill)
  for (const lead of vault.leads) walk(`leads[${lead.id}]`, lead)
  for (const paper of vault.catalogPapers) walk(`catalogPapers[${paper.id}]`, paper)
  walk('vault', { domains: vault.domains })
  return problems
}

/**
 * 内容没变就沿用上一份的 generatedAt。不然每跑一次 npm run page,vault.json 都会因为时间戳变一行,
 * 每周维护白白多一个提交 —— reading 是几个 agent 一起推的仓库,没意义的提交越少越好。
 */
export function keepTimestampIfUnchanged(previous: PublicVault | null, next: PublicVault): PublicVault {
  if (!previous) return next
  const content = (v: PublicVault) => JSON.stringify({ ...v, generatedAt: '' })
  return content(previous) === content(next) ? { ...next, generatedAt: previous.generatedAt } : next
}
