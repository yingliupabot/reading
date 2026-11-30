import { execFileSync } from 'node:child_process'
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import { checkUpstream } from './upstream.js'

const run = (cwd: string, ...args: string[]) =>
  execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...args], { cwd }).toString().trim()

describe('checkUpstream', () => {
  it('只看技能目录:别处改动不算,目录改了算更新,目录删了算消失', async () => {
    const repo = await mkdtemp(join(tmpdir(), 'upstream-'))
    run(repo, 'init', '-q', '-b', 'main')
    await mkdir(join(repo, 'skills/a'), { recursive: true })
    await writeFile(join(repo, 'skills/a/SKILL.md'), 'v1')
    await writeFile(join(repo, 'README.md'), 'x')
    run(repo, 'add', '.')
    run(repo, 'commit', '-qm', 'v1')
    const pinned = run(repo, 'rev-parse', 'HEAD')
    const source = { type: 'git' as const, location: repo, skillPath: 'skills/a', commit: pinned, license: null, importedAt: '' }

    await writeFile(join(repo, 'README.md'), 'y')
    run(repo, 'commit', '-qam', 'readme')
    expect(await checkUpstream(source)).toEqual({ status: 'same' })

    await writeFile(join(repo, 'skills/a/SKILL.md'), 'v2')
    run(repo, 'commit', '-qam', 'v2')
    expect(await checkUpstream(source)).toMatchObject({ status: 'changed', latest: run(repo, 'rev-parse', 'HEAD') })

    run(repo, 'rm', '-rq', 'skills/a')
    run(repo, 'commit', '-qm', 'drop')
    expect(await checkUpstream(source)).toMatchObject({ status: 'gone' })

    await rm(repo, { recursive: true, force: true })
  })
})
