import { readFile } from 'node:fs/promises'
import { join } from 'node:path'
import matter from 'gray-matter'
import { z } from 'zod'

const SkillFrontmatterSchema = z.object({
  name: z.string().regex(/^[a-z0-9]+(?:-[a-z0-9]+)*$/, 'Skill name must use lowercase letters, numbers, and hyphens.'),
  description: z.string().trim().min(1, 'Skill description is required.'),
  license: z.string().trim().min(1).optional(),
})

export type ParsedSkill = z.infer<typeof SkillFrontmatterSchema> & {
  body: string
  skillFile: string
}

export async function parseSkill(directory: string): Promise<ParsedSkill> {
  const skillFile = join(directory, 'SKILL.md')
  let source: string
  try {
    source = await readFile(skillFile, 'utf8')
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') {
      throw new Error(`SKILL.md was not found in ${directory}`)
    }
    throw error
  }

  const parsed = matter(source)
  const frontmatter = SkillFrontmatterSchema.parse(parsed.data)
  return { ...frontmatter, body: parsed.content, skillFile }
}
