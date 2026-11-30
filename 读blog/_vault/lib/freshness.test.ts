import { execFileSync } from 'node:child_process'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import { isStale, lastCommitDate, repoKey } from './freshness.js'

describe('freshness', () => {
  it('一年没提交算久未维护;没查过的不算', () => {
    const now = Date.parse('2026-11-01')
    expect(isStale('2025-10-01', now)).toBe(true)
    expect(isStale('2026-06-01', now)).toBe(false)
    expect(isStale(null, now)).toBe(false)
  })

  it('同一仓库的不同写法是同一个键', () => {
    expect(repoKey('https://github.com/a/b.git')).toBe('https://github.com/a/b')
    expect(repoKey('https://github.com/a/b/')).toBe('https://github.com/a/b')
  })

  it('读出仓库最后一次提交的日期', async () => {
    const repo = await mkdtemp(join(tmpdir(), 'fresh-'))
    const git = (...args: string[]) =>
      execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...args], {
        cwd: repo,
        env: { ...process.env, GIT_COMMITTER_DATE: '2024-03-05T12:00:00Z' },
      })
    git('init', '-q', '-b', 'main')
    await writeFile(join(repo, 'a'), 'x')
    git('add', '.')
    git('commit', '-qm', 'x')
    expect(await lastCommitDate(`file://${repo}`)).toBe('2024-03-05')
    await rm(repo, { recursive: true, force: true })
  })
})
