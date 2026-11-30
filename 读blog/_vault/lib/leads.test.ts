import { describe, expect, it } from 'vitest'

import { LeadsSchema } from './leads.js'

const base = { domain: '金融交易', note: '一句话', addedAt: '2026-11-07' }

describe('leads.json', () => {
  it('没写 type 的按仓库算,键要是 owner/repo', () => {
    const parsed = LeadsSchema.parse({ 'acme/tool': base })
    expect(parsed['acme/tool'].type).toBe('repo')
    expect(() => LeadsSchema.parse({ tool: base })).toThrow(/owner\/repo/)
  })

  it('论文、视频、播客用短 id 当键,必须给 url', () => {
    const parsed = LeadsSchema.parse({
      'jt-1993': { ...base, type: 'paper', url: 'https://doi.org/x', reading: 'https://yingliupabot.github.io/reading/x/' },
    })
    expect(parsed['jt-1993'].reading).toBe('https://yingliupabot.github.io/reading/x/')
    expect(() => LeadsSchema.parse({ 'some-video': { ...base, type: 'video' } })).toThrow(/要给 url/)
  })
})
