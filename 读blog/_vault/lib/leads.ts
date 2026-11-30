/**
 * 待提炼:值得关注、但本身不是技能的热门仓库(交易框架、模型工具、漫剧工作流……)。
 * 只记链接和想法，不拷贝代码 —— 以后想用了，自己提炼成技能(source.type = distilled,origin 指回这个仓库)。
 *
 * 2026-11-07 起也收论文、视频、播客(type 字段):仓库按 owner/repo 记，其他的键随便起一个短 id,
 * 必须给 url;reading = reading 站上那篇读后笔记，有就填。论文收进来就是成品(网页上单独一个「论文」tab),
 * 视频和播客是还没提炼成「打法」的线索。
 *
 * leads.json,在 读blog/_vault/ 根目录，仓库按 owner/repo 记：
 *
 *   {
 *     "freqtrade/freqtrade": {
 *       "domain": "金融交易",
 *       "note": "它是什么，一句话",
 *       "idea": "能提炼成什么技能",
 *       "license": "GPL-3.0",
 *       "addedAt": "2026-10-26"
 *     }
 *   }
 */
import { readFile } from 'node:fs/promises'
import { z } from 'zod'

export const LEAD_TYPES = ['repo', 'paper', 'video', 'podcast'] as const

const LeadSchema = z.object({
  type: z.enum(LEAD_TYPES).default('repo'),
  /** 非仓库必填:论文 / 视频 / 播客的原始地址 */
  url: z.string().url().optional(),
  /** reading 站上对应的读后笔记 */
  reading: z.string().url().optional(),
  /** provenance:哪个 agent 最先找到的。reading-daily = 读 Blog 每日,vault-weekly = Vault 的意外之喜扫描 */
  foundBy: z.string().trim().min(1).optional(),
  domain: z.string().trim().min(1),
  tags: z.array(z.string().trim().min(1)).default([]),
  note: z.string().trim().min(1),
  idea: z.string().trim().min(1).optional(),
  license: z.string().trim().min(1).nullable().optional(),
  addedAt: z.string(),
  /** 过时了(弃用、被取代……):写原因。网页上灰掉,不删 */
  outdated: z.string().trim().min(1).optional(),
})

export const LeadsSchema = z.record(z.string().regex(/^[\w.-]+(\/[\w.-]+)?$/, '键要写成 owner/repo 或一个短 id'), LeadSchema).superRefine(
  (leads, ctx) => {
    for (const [key, lead] of Object.entries(leads)) {
      if (lead.type === 'repo' && !key.includes('/')) ctx.addIssue({ code: 'custom', path: [key], message: '仓库的键要写成 owner/repo' })
      if (lead.type !== 'repo' && !lead.url) ctx.addIssue({ code: 'custom', path: [key], message: `${lead.type} 要给 url` })
    }
  },
)

export type Lead = z.infer<typeof LeadSchema>
export type Leads = z.infer<typeof LeadsSchema>

export async function readLeads(file: string): Promise<Leads> {
  let raw: string
  try {
    raw = await readFile(file, 'utf8')
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return {}
    throw error
  }
  return LeadsSchema.parse(JSON.parse(raw))
}
