import { describe, expect, it } from 'vitest'

import { LeadsSchema } from './leads.js'
import { buildPublicVault, findLeaks, keepTimestampIfUnchanged, personalMarkers, type ArchivedSkill, type PublicVault } from './public-export.js'

const MIT = 'MIT License - Copyright (c) 2026 Upstream Author'
const NOW = Date.parse('2026-11-29T00:00:00Z')

function archived(name: string, overrides: Partial<ArchivedSkill> = {}): ArchivedSkill {
  return {
    name,
    description: `${name} 的描述`,
    source: {
      type: 'git',
      location: 'https://github.com/acme/trading-skills',
      skillPath: `skills/${name}`,
      commit: 'abc1234def5678abc1234def5678abc1234def56',
      license: 'MIT',
      importedAt: '2026-11-01T00:00:00.000Z',
    },
    raw: `---\nname: ${name}\ndescription: ${name} 的描述\n---\n正文`,
    licenseText: MIT,
    notice: null,
    ...overrides,
  }
}

const library = {
  'position-sizer': { domain: '金融交易', tags: ['风控'], note: '按风险算仓位' },
  'gsap-core': { domain: '前端', tags: [], note: '动画库' },
}

const leads = LeadsSchema.parse({
  'acme/backtester': { domain: '金融交易', tags: ['回测'], note: '回测框架', idea: '提炼成回测技能', license: 'MIT', addedAt: '2026-10-26' },
  'acme/ui-kit': { domain: '前端', note: 'UI 组件库', addedAt: '2026-10-26' },
  'momentum-jt-1993': {
    type: 'paper',
    url: 'https://doi.org/10.1111/j.1540-6261.1993.tb04702.x',
    reading: 'https://yingliupabot.github.io/reading/trading-ideas/papers/momentum-jt-1993/',
    domain: '金融交易',
    note: '动量的经典',
    addedAt: '2026-11-07',
  },
  'brini-2026': {
    type: 'paper',
    url: 'https://arxiv.org/abs/2611.14325',
    reading: 'https://yingliupabot.github.io/reading/读blog/',
    domain: '金融交易',
    note: '前视偏差',
    addedAt: '2026-11-12',
  },
})

function build(overrides: Partial<Parameters<typeof buildPublicVault>[0]> = {}) {
  return buildPublicVault({
    skills: [archived('position-sizer'), archived('gsap-core')],
    library,
    leads,
    freshness: {},
    upstream: {},
    catalogIds: [],
    domains: ['金融交易'],
    generatedAt: '2026-11-29T00:00:00.000Z',
    now: NOW,
    ...overrides,
  })
}

describe('公开版导出', () => {
  it('只导出指定领域的技能和 leads', () => {
    const { vault } = build()
    expect(vault.skills.map((s) => s.name)).toEqual(['position-sizer'])
    expect(vault.leads.map((l) => l.id)).toEqual(['acme/backtester', 'brini-2026', 'momentum-jt-1993'])
  })

  it('domains 给 null 就导出全部领域,每一条带着自己的领域;领域按条数从多到少列出来', () => {
    const { vault } = build({ domains: null })
    expect(vault.skills.map((s) => [s.name, s.domain])).toEqual([
      ['gsap-core', '前端'],
      ['position-sizer', '金融交易'],
    ])
    expect(vault.leads.map((l) => [l.id, l.domain])).toEqual([
      ['acme/backtester', '金融交易'],
      ['acme/ui-kit', '前端'],
      ['brini-2026', '金融交易'],
      ['momentum-jt-1993', '金融交易'],
    ])
    expect(vault.domains).toEqual(['金融交易', '前端'])
  })

  it('技能带着上游地址、钉住的版本、许可原文和 SKILL.md 原文', () => {
    const skill = build().vault.skills[0]
    expect(skill).toMatchObject({
      name: 'position-sizer',
      kind: 'git',
      domain: '金融交易',
      note: '按风险算仓位',
      tags: ['风控'],
      repo: 'acme/trading-skills',
      url: 'https://github.com/acme/trading-skills',
      path: 'skills/position-sizer',
      commit: 'abc1234def5678abc1234def5678abc1234def56',
      license: 'MIT',
      licenseText: MIT,
      body: '---\nname: position-sizer\ndescription: position-sizer 的描述\n---\n正文',
    })
  })

  it('原文换行统一成 LF:Windows 上 checkout 出来的 CRLF 不会让 vault.json 在两台机器之间来回变', () => {
    const crlf = archived('position-sizer', { raw: '---\r\nname: position-sizer\r\n---\r\n正文\r\n', licenseText: 'MIT License\r\n\r\nCopyright', notice: 'Notice\r\nline' })
    const skill = build({ skills: [crlf] }).vault.skills[0]
    expect(skill.body).toBe('---\nname: position-sizer\n---\n正文\n')
    expect(skill.licenseText).toBe('MIT License\n\nCopyright')
    expect(skill.notice).toBe('Notice\nline')
  })

  it('provenance 和跑分记录不出去', () => {
    const withPrivate = archived('position-sizer', {
      source: { ...archived('position-sizer').source!, foundBy: 'reading-daily', reading: 'https://yingliupabot.github.io/reading/读blog/' },
    })
    // 运行时 CLI 可能把整条 catalog 记录传进来,多出来的字段也不能漏出去
    Object.assign(withPrivate, { runs: [{ id: 'r1', totalTokens: 1234 }] })
    const { vault } = build({ skills: [withPrivate] })
    expect(vault.skills.map((s) => s.name)).toEqual(['position-sizer'])
    const json = JSON.stringify(vault)
    expect(json).not.toContain('reading-daily')
    expect(json).not.toContain('foundBy')
    expect(json).not.toContain('totalTokens')
  })

  it('没有许可原文的技能不导出,说明原因', () => {
    const { vault, skipped } = build({ skills: [archived('position-sizer', { licenseText: null })] })
    expect(vault.skills).toEqual([])
    expect(skipped).toEqual([{ name: 'position-sizer', reason: expect.stringContaining('LICENSE') }])
  })

  it('本地目录导入的技能不导出,本机路径不会出去', () => {
    const local = archived('position-sizer', {
      source: { type: 'local', location: 'C:\\Users\\someone\\skills\\position-sizer', commit: null, license: null, importedAt: '2026-11-01T00:00:00.000Z' },
    })
    const { vault, skipped } = build({ skills: [local] })
    expect(vault.skills).toEqual([])
    expect(skipped.map((s) => s.name)).toEqual(['position-sizer'])
    expect(JSON.stringify(vault)).not.toContain('someone')
  })

  it('自己提炼的技能导出:链接指向材料的出处,没有许可原文,提炼用的材料路径不出去', () => {
    const distilled = archived('manju-pipeline', {
      source: {
        type: 'distilled',
        location: 'private-notes/某个教程的笔记.html',
        origin: 'https://www.youtube.com/watch?v=abc123',
        license: null,
        importedAt: '2026-10-25T20:40:00.000Z',
      },
      licenseText: null,
    })
    const { vault, skipped } = build({
      skills: [distilled],
      library: { 'manju-pipeline': { domain: 'AI短剧', tags: [], note: '漫剧流程' } },
      domains: null,
    })
    expect(skipped).toEqual([])
    expect(vault.skills[0]).toMatchObject({
      name: 'manju-pipeline',
      kind: 'distilled',
      domain: 'AI短剧',
      url: 'https://www.youtube.com/watch?v=abc123',
      repo: null,
      path: null,
      commit: null,
      license: null,
      licenseText: null,
      body: '---\nname: manju-pipeline\ndescription: manju-pipeline 的描述\n---\n正文',
    })
    expect(JSON.stringify(vault)).not.toContain('private-notes')
  })

  it('reading 的 catalog.json 里已有的论文只记 id 和领域,不另存一份', () => {
    const { vault } = build({ catalogIds: ['momentum-jt-1993', 'some-strategy'] })
    expect(vault.catalogPapers).toEqual([{ id: 'momentum-jt-1993', domain: '金融交易' }])
    expect(vault.leads.map((l) => l.id)).toEqual(['acme/backtester', 'brini-2026'])
  })

  it('仓库的地址按 owner/repo 补全,论文用自己的 url 和读后笔记', () => {
    const byId = Object.fromEntries(build().vault.leads.map((l) => [l.id, l]))
    expect(byId['acme/backtester']).toMatchObject({
      type: 'repo',
      url: 'https://github.com/acme/backtester',
      note: '回测框架',
      idea: '提炼成回测技能',
      license: 'MIT',
      reading: null,
    })
    expect(byId['brini-2026']).toMatchObject({
      type: 'paper',
      url: 'https://arxiv.org/abs/2611.14325',
      reading: 'https://yingliupabot.github.io/reading/读blog/',
      idea: null,
    })
  })

  it('上游一年多没提交的标成过时,手写的 outdated 优先', () => {
    const outdated = LeadsSchema.parse({ ...leads, 'acme/backtester': { ...leads['acme/backtester'], outdated: '被 acme/next 取代' } })
    const freshness = {
      'https://github.com/acme/trading-skills': { lastCommit: '2025-06-01', checkedAt: '2026-11-20' },
      'https://github.com/acme/backtester': { lastCommit: '2025-06-01', checkedAt: '2026-11-20' },
    }
    expect(build({ freshness }).vault.skills[0].stale).toMatch(/^上游一年多没更新/)
    expect(build({ freshness }).vault.leads[0].stale).toMatch(/^上游一年多没更新/)
    expect(build({ freshness, leads: outdated }).vault.leads[0].stale).toBe('被 acme/next 取代')
    expect(build().vault.skills[0].stale).toBeNull()
  })
})

describe('推送前查泄漏', () => {
  const me = personalMarkers({ email: 'me.person@example.com', name: 'Me Person', username: 'meuser', hostname: 'MY-DESKTOP-01' })

  function vaultWith(patch: (v: PublicVault) => void): PublicVault {
    const { vault } = build()
    patch(vault)
    return vault
  }

  it('干净的数据没有问题', () => {
    expect(findLeaks(build().vault, me)).toEqual([])
  })

  it('备注里出现自己的邮箱:报出是哪个字段、命中了什么,但不把邮箱本身打出来', () => {
    const vault = vaultWith((v) => (v.leads[0].note = '有问题发邮件给 me.person@example.com'))
    const problems = findLeaks(vault, me)
    expect(problems).toHaveLength(1)
    expect(problems[0]).toContain('acme/backtester')
    expect(problems[0]).toContain('note')
    expect(problems[0]).not.toContain('me.person@example.com')
  })

  it('自己的用户名、机器名、git 名字,出现在哪里都算', () => {
    const vault = vaultWith((v) => {
      v.skills[0].body += '\n见 C:\\Users\\meuser\\Desktop\\notes.md'
      v.leads[1].note = '在 MY-DESKTOP-01 上跑过'
      v.leads[2].idea = '原始数据问 Me Person 要'
    })
    expect(findLeaks(vault, me)).toHaveLength(3)
  })

  it('自己写的备注里不许有任何邮箱和本机路径', () => {
    const vault = vaultWith((v) => {
      v.skills[0].note = '作者邮箱 someone@else.org'
      v.leads[0].idea = '数据在 D:\\Users\\x\\data 下'
    })
    expect(findLeaks(vault, me)).toHaveLength(2)
  })

  it('上游 SKILL.md 里的示例路径和作者邮箱是公开内容,不算泄漏', () => {
    const vault = vaultWith((v) => {
      v.skills[0].body += '\n把文件放到 C:\\Users\\YourName\\trading\\ 下;问题反馈 author@upstream.dev'
    })
    expect(findLeaks(vault, me)).toEqual([])
  })
})

describe('重新生成 vault.json', () => {
  it('内容没变就沿用上一份的 generatedAt,省掉只改了时间戳的提交;内容变了才用新的', () => {
    const before = build({ generatedAt: '2026-11-29T00:00:00.000Z' }).vault
    const same = build({ generatedAt: '2026-12-03T00:00:00.000Z' }).vault
    expect(keepTimestampIfUnchanged(before, same).generatedAt).toBe('2026-11-29T00:00:00.000Z')
    const changed = build({ generatedAt: '2026-12-03T00:00:00.000Z', catalogIds: ['momentum-jt-1993'] }).vault
    expect(keepTimestampIfUnchanged(before, changed).generatedAt).toBe('2026-12-03T00:00:00.000Z')
    expect(keepTimestampIfUnchanged(null, same)).toBe(same)
  })
})
