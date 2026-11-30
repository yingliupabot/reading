/**
 * 上游还有没有人维护:按仓库记最后一次提交的日期。存在 freshness.json,npm run freshness 维护。
 *
 *   { "https://github.com/acme/skills": { "lastCommit": "2026-09-30", "checkedAt": "2026-11-05" } }
 *
 * 一年没有提交就算「久未维护」,网页上灰掉,不删 —— 归档的意义就是留着。
 * 内容过时(上游说已弃用、被别的取代)判断不了日期,写进 library.json / leads.json 的 outdated 字段。
 */
import { execFile } from 'node:child_process'
import { mkdtemp, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { promisify } from 'node:util'

const exec = promisify(execFile)

export type FreshnessFile = Record<string, { lastCommit: string; checkedAt: string }>

/** 多久没提交算久未维护 */
export const STALE_AFTER_DAYS = 365

/** 同一个仓库的不同写法归成一个键 */
export function repoKey(location: string): string {
  return location.trim().replace(/\.git$/, '').replace(/\/+$/, '')
}

export function isStale(lastCommit: string | null | undefined, now = Date.now()): boolean {
  if (!lastCommit) return false
  return Date.parse(lastCommit) < now - STALE_AFTER_DAYS * 86_400_000
}

/** 灰掉的原因:手写的过时 > 上游消失 > 一年没提交。null 就是正常的 */
export function staleReason(outdated: string | undefined, gone: boolean, lastCommit: string | null, now = Date.now()): string | null {
  if (outdated) return outdated
  if (gone) return '上游已消失'
  if (isStale(lastCommit, now)) return `上游一年多没更新(最后一次 ${lastCommit})`
  return null
}

/** 只要最后一个提交:浅克隆、不下文件内容 */
export async function lastCommitDate(location: string): Promise<string> {
  const root = await mkdtemp(join(tmpdir(), 'vault-fresh-'))
  const env = { ...process.env, GIT_TERMINAL_PROMPT: '0' }
  try {
    await exec('git', ['clone', '--depth', '1', '--filter=blob:none', '--no-checkout', '--quiet', '--', location, root], { env })
    const { stdout } = await exec('git', ['log', '-1', '--format=%cs'], { cwd: root, env })
    return stdout.trim()
  } finally {
    await rm(root, { recursive: true, force: true })
  }
}

export async function readFreshness(file: string): Promise<FreshnessFile> {
  try {
    return JSON.parse(await readFile(file, 'utf8')) as FreshnessFile
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return {}
    throw error
  }
}
