import { execFile } from 'node:child_process'
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { promisify } from 'node:util'
import { afterEach, describe, expect, it } from 'vitest'

import { importGitSkill } from './import.js'

const exec = promisify(execFile)

const SKILL = '---\nname: demo\ndescription: 测试用的技能\n---\n正文'

const temps: string[] = []
afterEach(async () => {
  for (const dir of temps.splice(0)) await rm(dir, { recursive: true, force: true })
})

async function tempDir() {
  const dir = await mkdtemp(join(tmpdir(), 'vault-import-test-'))
  temps.push(dir)
  return dir
}

/** 一个只有一次提交的本地 git 仓库,导入时当上游用 */
async function makeRepo(files: Record<string, string>) {
  const repo = await tempDir()
  for (const [path, text] of Object.entries(files)) {
    await mkdir(dirname(join(repo, path)), { recursive: true })
    await writeFile(join(repo, path), text, 'utf8')
  }
  await exec('git', ['init', '--quiet'], { cwd: repo })
  await exec('git', ['add', '-A'], { cwd: repo })
  await exec('git', ['-c', 'user.name=test', '-c', 'user.email=test@example.invalid', 'commit', '--quiet', '-m', 'init'], { cwd: repo })
  return pathToFileURL(repo).href
}

// 许可文本故意写成一行:Windows 上 autocrlf 会改换行,单行就不受影响
describe('从 git 导入时带上许可原文', () => {
  it('技能目录里没有 LICENSE,就把仓库根的 LICENSE 和 NOTICE 一起收进归档', async () => {
    const repository = await makeRepo({
      LICENSE: 'MIT License - Copyright (c) 2026 Upstream Author',
      NOTICE: 'Upstream Project - Copyright 2026 Upstream Org',
      'skills/demo/SKILL.md': SKILL,
    })
    const skillsRoot = await tempDir()

    await importGitSkill({ skillsRoot, repository, skillPath: 'skills/demo' })

    expect(await readFile(join(skillsRoot, 'demo', 'LICENSE'), 'utf8')).toBe('MIT License - Copyright (c) 2026 Upstream Author')
    expect(await readFile(join(skillsRoot, 'demo', 'NOTICE'), 'utf8')).toBe('Upstream Project - Copyright 2026 Upstream Org')
  }, 30_000)

  it('技能目录自己有 LICENSE 时用它自己的,不拿仓库根的覆盖', async () => {
    const repository = await makeRepo({
      LICENSE: 'Apache License Version 2.0 - root',
      'skills/demo/SKILL.md': SKILL,
      'skills/demo/LICENSE': 'MIT License - this skill only',
    })
    const skillsRoot = await tempDir()

    await importGitSkill({ skillsRoot, repository, skillPath: 'skills/demo' })

    expect(await readFile(join(skillsRoot, 'demo', 'LICENSE'), 'utf8')).toBe('MIT License - this skill only')
  }, 30_000)
})
