/**
 * 检查已归档的 git 技能,上游后来有没有改、还在不在。
 *
 * 只看技能自己那个目录:仓库别处的提交不算更新。判断方法是比较
 * 「钉住的 commit 时,这个目录最后一次被改的提交」和「现在 HEAD 时的」—— 不同就是上游改过。
 */
import { execFile } from 'node:child_process'
import { mkdtemp, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { promisify } from 'node:util'

import type { SkillSource } from './catalog.js'

const exec = promisify(execFile)

export type UpstreamCheck =
  | { status: 'same' }
  | { status: 'changed'; latest: string }
  /** 仓库没了(或转私有),或者 HEAD 上已经没有这个目录 */
  | { status: 'gone'; reason: string }

/** 上游消失的记录:upstream.json,在 读blog/_vault/ 根目录。只记消失的,恢复了就删掉 */
export type UpstreamFile = Record<string, { status: 'gone'; reason: string; since: string }>

const git = (args: string[], cwd?: string) =>
  exec('git', args, { cwd, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' }, maxBuffer: 16 * 1024 * 1024 })

export async function checkUpstream(source: SkillSource): Promise<UpstreamCheck> {
  if (source.type !== 'git' || !source.commit || !source.skillPath) {
    throw new Error('只能检查带 commit 和 skillPath 的 git 来源')
  }
  const root = await mkdtemp(join(tmpdir(), 'vault-upstream-'))
  try {
    try {
      // 不要 --depth:要能找到钉住的那个 commit。blob:none 让它只下历史不下文件内容
      await git(['clone', '--filter=blob:none', '--no-checkout', '--quiet', '--', source.location, root])
    } catch (error) {
      const stderr = String((error as { stderr?: string }).stderr ?? error)
      // GitHub 对删掉或转私有的仓库一律要求登录
      if (/not found|could not read Username|Authentication failed|does not exist/i.test(stderr)) {
        return { status: 'gone', reason: '仓库不存在或已转私有' }
      }
      throw new Error(`克隆 ${source.location} 失败:${stderr.trim()}`)
    }

    const { stdout: atHead } = await git(['ls-tree', '-d', 'HEAD', '--', source.skillPath], root)
    if (!atHead.trim()) return { status: 'gone', reason: `HEAD 上已经没有 ${source.skillPath}` }

    const lastTouch = async (rev: string) =>
      (await git(['log', '-1', '--format=%H', rev, '--', source.skillPath!], root)).stdout.trim()
    const pinned = await lastTouch(source.commit)
    const latest = await lastTouch('HEAD')
    return pinned === latest ? { status: 'same' } : { status: 'changed', latest }
  } finally {
    await rm(root, { recursive: true, force: true })
  }
}

export async function readUpstreamFile(file: string): Promise<UpstreamFile> {
  try {
    return JSON.parse(await readFile(file, 'utf8')) as UpstreamFile
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return {}
    throw error
  }
}
