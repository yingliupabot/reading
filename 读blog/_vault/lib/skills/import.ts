/**
 * 把一个技能收进归档 —— 就是把文件夹拷到 skills/<name>/,外加一份 source.json。
 *
 * 版本历史交给 git,不再自己维护 snapshots/<id>/<revision>/ 那套目录。
 * 想看某个技能改了什么就 `git log -- skills/<name>`。
 */
import { execFile } from 'node:child_process'
import { copyFile, cp, mkdir, mkdtemp, readdir, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { isAbsolute, join, relative, resolve } from 'node:path'
import { promisify } from 'node:util'

import type { SkillSource } from '../catalog.js'
import { parseSkill } from './parse.js'

const exec = promisify(execFile)

const LICENSE_FILES = ['LICENSE', 'LICENSE.md', 'LICENSE.txt']
const NOTICE_FILES = ['NOTICE', 'NOTICE.md', 'NOTICE.txt']

/**
 * 技能目录里没有这一类文件,就从仓库根拷过来。合集仓库的许可原文常常只放在根上,
 * 光在 source.json 记个许可名不够 —— 公开再分发 MIT / Apache 要附原文,Apache 还要带 NOTICE。
 * 大小写不敏感地判断「已经有了」,免得在 Windows 上把技能自己的 license 覆盖掉。
 */
async function copyMissing(names: string[], from: string, to: string) {
  const present = new Set((await readdir(to)).map((n) => n.toUpperCase()))
  if (names.some((n) => present.has(n.toUpperCase()))) return
  for (const name of names) {
    await copyFile(join(from, name), join(to, name)).catch((error: NodeJS.ErrnoException) => {
      if (error.code !== 'ENOENT') throw error
    })
  }
}

async function detectLicense(root: string): Promise<string | null> {
  for (const name of LICENSE_FILES) {
    try {
      const value = await readFile(join(root, name), 'utf8')
      if (/MIT License/i.test(value)) return 'MIT'
      if (/Apache License.*2\.0/is.test(value)) return 'Apache-2.0'
      return `SEE ${name}`
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== 'ENOENT') throw error
    }
  }
  return null
}

/**
 * frontmatter 里的许可优先;但像 anthropics/skills 那样只写「Complete terms in LICENSE.txt」的,
 * 是指向文件而不是许可名,就去读文件。技能目录里的 LICENSE 比仓库根的优先(合集仓库常常每个技能单独授权)。
 */
async function resolveLicense(declared: string | undefined, roots: string[]): Promise<string | null> {
  if (declared && !/LICEN[CS]E/i.test(declared)) return declared
  for (const root of roots) {
    const found = await detectLicense(root)
    if (found) return found
  }
  return declared ?? null
}

export type ImportResult = { name: string; target: string; source: SkillSource }

async function archive(options: {
  skillsRoot: string
  directory: string
  licenseRoot: string
  source: Omit<SkillSource, 'importedAt' | 'license'>
}): Promise<ImportResult> {
  const parsed = await parseSkill(options.directory)
  const target = join(options.skillsRoot, parsed.name)

  // 直接在 skills/<name>/ 里写的技能(比如自己提炼的)原地登记,不拷贝 —— 否则会先把自己删掉
  if (resolve(options.directory) !== resolve(target)) {
    // 覆盖式写入:同名技能重新导入就是更新它,改了什么由 git diff 告诉你。
    // runs/ 是本地跑分记录,上游没有,先挪开再放回来,别被更新冲掉
    const runs = join(target, 'runs')
    const stash = await mkdtemp(join(tmpdir(), 'vault-runs-'))
    try {
      await cp(runs, stash, { recursive: true }).catch((error: NodeJS.ErrnoException) => {
        if (error.code !== 'ENOENT') throw error
      })
      await rm(target, { recursive: true, force: true })
      await mkdir(options.skillsRoot, { recursive: true })
      await cp(options.directory, target, { recursive: true })
      if ((await readdir(stash)).length > 0) await cp(stash, runs, { recursive: true })
    } finally {
      await rm(stash, { recursive: true, force: true })
    }
  }

  if (resolve(options.licenseRoot) !== resolve(options.directory)) {
    await copyMissing(LICENSE_FILES, options.licenseRoot, target)
    await copyMissing(NOTICE_FILES, options.licenseRoot, target)
  }

  const source: SkillSource = {
    ...options.source,
    license: await resolveLicense(parsed.license, [options.directory, options.licenseRoot]),
    importedAt: new Date().toISOString(),
  }
  await writeFile(join(target, 'source.json'), `${JSON.stringify(source, null, 2)}\n`, 'utf8')
  return { name: parsed.name, target, source }
}

/**
 * 收一个本地目录里的技能。
 * 给了 `from` 就记成「自己提炼」:from 是提炼所用的材料(仓库内路径或网址),
 * origin 是那份材料本身的出处(比如原视频)。
 */
export async function importLocalSkill(input: {
  skillsRoot: string
  directory: string
  from?: string
  origin?: string
}): Promise<ImportResult> {
  if (!isAbsolute(input.directory)) throw new Error('本地技能目录必须是绝对路径。')
  const directory = resolve(input.directory)
  return archive({
    skillsRoot: input.skillsRoot,
    directory,
    licenseRoot: directory,
    source: input.from
      ? { type: 'distilled', location: input.from, ...(input.origin ? { origin: input.origin } : {}), commit: null }
      : { type: 'local', location: directory, commit: null },
  })
}

export async function importGitSkill(input: {
  skillsRoot: string
  repository: string
  skillPath: string
  ref?: string
}): Promise<ImportResult> {
  if (!input.repository.trim()) throw new Error('需要 git 仓库地址。')
  if (!input.skillPath.trim() || isAbsolute(input.skillPath)) {
    throw new Error('技能路径必须是相对于仓库根的相对路径。')
  }
  const cloneRoot = await mkdtemp(join(tmpdir(), 'vault-'))
  try {
    const args = ['clone', '--filter=blob:none', '--depth', '1']
    if (input.ref) args.push('--branch', input.ref)
    args.push('--', input.repository, cloneRoot)
    await exec('git', args)

    const skillDirectory = resolve(cloneRoot, input.skillPath)
    const rel = relative(cloneRoot, skillDirectory)
    if (rel.startsWith('..') || isAbsolute(rel)) throw new Error('技能路径逃出了克隆目录。')

    const { stdout } = await exec('git', ['rev-parse', 'HEAD'], { cwd: cloneRoot })
    return await archive({
      skillsRoot: input.skillsRoot,
      directory: skillDirectory,
      licenseRoot: cloneRoot,
      source: {
        type: 'git',
        location: input.repository,
        skillPath: input.skillPath.replaceAll('\\', '/'),
        commit: stdout.trim(),
      },
    })
  } finally {
    await rm(cloneRoot, { recursive: true, force: true })
  }
}
