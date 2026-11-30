# Knowledge Vault

只收能拿来用的:现成的 Agent 技能、从视频 / 播客 / 论文里提炼的「打法」、值得留着的论文,还有等着提炼成技能的仓库。
来源钉在收录时那一版,附许可原文。页面在 [`读blog/vault/`](../vault/)(线上 https://yingliupabot.github.io/reading/读blog/vault/ ),
读 Blog 和点子库的侧栏都有入口。

2026-11-30 起整个搬进 reading,和读 Blog 合在一起,这里是唯一的一份。之前它是另一个仓库里的独立小站。

## 目录

```
读blog/
  vault/
    index.html       页面(直接改这个文件)
    vault.json       页面数据,npm run page 生成,别手改
  _vault/            ← 这里。下划线开头,GitHub Pages 的 Jekyll 不发布它(仓库里照样公开)
    skills/<name>/
      SKILL.md       技能本体(YAML frontmatter: name / description)
      source.json    出处:从哪来、哪个 commit、什么许可、什么时候收的
      LICENSE        上游许可原文(Apache-2.0 的还有 NOTICE)
    library.json     技能的领域、标签、一句话备注(手写)
    leads.json       待提炼的仓库、论文、视频、播客(手写)
    rejected.json    拒收过的候选,以后不再推荐
    upstream.json    上游已消失的技能(npm run check-updates 维护)
    freshness.json   上游最后一次提交的日期(npm run freshness 维护)
    lib/ scripts/    维护脚本和测试
    WEEKLY.md        更新 Vault 的步骤和收录标准(手动跑,没有定时任务)
    SCOUT.md         全网找意外之喜的步骤(手动跑)
```

**为什么归档放在下划线目录里:** SKILL.md 开头是 YAML front matter,放在别处 Jekyll 会把它当页面渲染,
内容里的 `{{` `{%` 还可能让整站构建失败。放在 `_vault/` 里 Jekyll 直接跳过;页面要的原文由 `npm run page` 塞进 vault.json。

## 用法

```
cd 读blog/_vault
npm install          # 首次
npm test && npm run typecheck
```

| 命令 | 做什么 |
|---|---|
| `npm run import -- --repo <git 地址> --path <技能目录>` | 收一个技能:钉住 commit;技能目录里没有 LICENSE 时,把仓库根的 LICENSE / NOTICE 一起拷来 |
| `npm run check-updates` | 上游改过就重新收(只看技能自己的目录);仓库没了或目录删了,记进 upstream.json,页面标「上游已消失」 |
| `npm run freshness` | 记每个上游仓库最后一次提交的日期,一年没动的页面上灰掉 |
| `npm run page` | 重新生成 `../vault/vault.json`。改了上面任何数据都要跑一次,和改动一起提交;内容没变就不动文件 |

自己提炼的技能(打法):直接在 `skills/<name>/` 写 SKILL.md 和 source.json(`"type": "distilled"`,`location` / `origin` 写材料的出处),
再在 library.json 加一条。领域、标签、备注都在 library.json;仓库和论文这些在 leads.json。格式见 [WEEKLY.md](./WEEKLY.md)「记录格式」。

过时的只灰掉不删:上游一年没提交的自动灰掉;内容过时(弃用了、被取代了)看日期看不出来,在 library.json / leads.json 那一条写 `"outdated": "原因"`。

## 公开仓库,所以

reading 是 public 仓库加 public Pages,推上来的每个字节都公开,删了也还在 git 历史里:

- 技能必须带许可原文(LICENSE)才收。没有许可的不收(2026-11-30 搬家时 `vercel-react-best-practices` 因此没搬过来)
- 不放本机路径和个人信息。`npm run page` 写之前查跑的人的 git 身份、本机用户名和机器名,自己写的备注里再查邮箱和本机路径,查出来就不写
- 页面数据只放页面要的字段,在 lib/public-export.ts 里一个个列出来

## 推送

照仓库根 AGENT.md 的「读 Blog 多 agent 协作」:动手前记下 main 的 commit,提交前再核一次;被拒就 fetch + rebase 再推,不强推。
`读blog/_vault/` 和 `读blog/vault/` 只有 vault 自己的任务改,这两处的改动可以放进一个提交;别的文件照规矩一次提交只改一个。
