import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

/** 读blog/_vault/:归档和脚本都在这里。目录名下划线开头,GitHub Pages 的 Jekyll 不发布它 */
export const ROOT = dirname(dirname(fileURLToPath(import.meta.url)))

/** reading 仓库根 */
export const READING_ROOT = resolve(ROOT, '..', '..')

/** 公开页面的目录:读blog/vault/(index.html 手写,vault.json 由 npm run page 生成) */
export const PAGE_DIR = resolve(ROOT, '..', 'vault')

/** 归档本体:一个技能一个目录,SKILL.md + source.json + LICENSE */
export const SKILLS_ROOT = join(ROOT, 'skills')

/** 分类和备注,手写,见 lib/library.ts */
export const LIBRARY_FILE = join(ROOT, 'library.json')

/** 上游已消失的技能,npm run check-updates 维护,见 lib/upstream.ts */
export const UPSTREAM_FILE = join(ROOT, 'upstream.json')

/** 上游最后一次提交的日期,npm run freshness 维护,见 lib/freshness.ts */
export const FRESHNESS_FILE = join(ROOT, 'freshness.json')

/** 待提炼的仓库、论文、视频、播客,见 lib/leads.ts */
export const LEADS_FILE = join(ROOT, 'leads.json')

/** 拒收过的候选,每周挑候选时跳过,见 WEEKLY.md */
export const REJECTED_FILE = join(ROOT, 'rejected.json')

export function fail(message: string): never {
  console.error(`\n✗ ${message}\n`)
  process.exit(1)
}
