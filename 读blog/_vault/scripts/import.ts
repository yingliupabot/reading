/**
 * 把一个技能收进归档。
 *
 *   npm run import -- --dir "C:\path\to\skill"
 *   npm run import -- --dir "C:\path\to\skill" --from "notes/某个教程的笔记.html" [--origin <原始出处网址>]
 *     ↑ 自己提炼的技能:--from 是提炼用的材料,--origin 是材料本身的出处
 *   npm run import -- --repo https://github.com/acme/skills --path skills/research-helper [--ref main]
 *
 * 导入后记得 git add + commit —— 归档在版本控制里才叫归档。
 */
import { parseArgs } from 'node:util'

import { importGitSkill, importLocalSkill } from '../lib/skills/import.js'
import { fail, SKILLS_ROOT } from './paths.js'

const { values } = parseArgs({
  options: {
    dir: { type: 'string' },
    repo: { type: 'string' },
    path: { type: 'string' },
    ref: { type: 'string' },
    from: { type: 'string' },
    origin: { type: 'string' },
  },
})

if (!values.dir && !values.repo) {
  fail('用法:--dir <绝对路径>  或  --repo <git地址> --path <仓库内相对路径> [--ref <分支>]')
}
if (values.repo && !values.path) fail('--repo 必须配合 --path 使用(技能在仓库里的相对路径)')
if ((values.from || values.origin) && !values.dir) fail('--from / --origin 只能和 --dir 一起用(自己提炼的技能)')
if (values.origin && !values.from) fail('--origin 要配合 --from:先说从哪份材料提炼的')

const result = values.dir
  ? await importLocalSkill({
      skillsRoot: SKILLS_ROOT,
      directory: values.dir,
      from: values.from,
      origin: values.origin,
    })
  : await importGitSkill({
      skillsRoot: SKILLS_ROOT,
      repository: values.repo!,
      skillPath: values.path!,
      ref: values.ref,
    })

console.log(`\n✓ 已归档 ${result.name}`)
console.log(`  位置: ${result.target}`)
console.log(`  出处: ${result.source.type} · ${result.source.location}`)
if (result.source.commit) console.log(`  commit: ${result.source.commit}`)
console.log(`  许可: ${result.source.license ?? '未检测到'}`)
console.log(`\n别忘了 git add skills/${result.name} && git commit\n`)
