/**
 * 手写的分类和备注:library.json,在 读blog/_vault/ 根目录。
 *
 * 不放进 skills/<name>/ 里,因为重新导入会整个覆盖那个目录 —— 手写的东西要活过上游更新。
 *
 *   {
 *     "impeccable": { "domain": "前端", "tags": ["设计"], "note": "为什么收它,一句话" }
 *
 * domain 是领域,一个技能一个,网页上按它筛选/隐藏;tags 是细分标签,只展示和参与搜索。
 * outdated 是内容过时的原因(可选),写了就灰掉。
 *   }
 */
import { readFile } from 'node:fs/promises'
import { z } from 'zod'

const EntrySchema = z.object({
  domain: z.string().trim().min(1).optional(),
  tags: z.array(z.string().trim().min(1)).default([]),
  note: z.string().trim().min(1).optional(),
  /** 内容过时了(上游弃用、被取代……):写原因。网页上灰掉,不删 */
  outdated: z.string().trim().min(1).optional(),
})

export const LibrarySchema = z.record(EntrySchema)

export type LibraryEntry = z.infer<typeof EntrySchema>
export type Library = z.infer<typeof LibrarySchema>

export async function readLibrary(file: string): Promise<Library> {
  let raw: string
  try {
    raw = await readFile(file, 'utf8')
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return {}
    throw error
  }
  return LibrarySchema.parse(JSON.parse(raw))
}
