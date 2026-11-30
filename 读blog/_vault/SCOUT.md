# 意外之喜扫描(手动跑的说明)

想额外找一批意外之喜时,让 agent 照这份文件做。2026-11-30 以前它是每两天一次的定时任务,现在删了。**写完直接推,不等用户审批**(用户 2026-11-07:agent 自己 self-maintain,用户只读新闻)。

## 分工

- **reading(`yingliupabot/reading`)是所有信息的唯一入口。** 谁找到的东西都先写进它的「读 Blog」。
- 这个任务只做一件事:全网找用户自己想不到去搜的好东西(「意外之喜」),写成读 Blog 卡片,直接推到 reading 的 `main`。
- 收不收进 Knowledge Vault 不归这里管。更新 Vault 时([WEEKLY.md](./WEEKLY.md))会读新增的卡片,自己决定萃取什么。
  所以这里**只改 `读blog/index.html`**,不碰 `读blog/_vault/` 和 `读blog/vault/`。

## 1. 准备

```
git clone --depth 1 https://github.com/yingliupabot/reading /tmp/reading   # 会话里已有就 git pull --rebase
```

会话里要有 `yingliupabot/reading`,而且要能推(access: push)。没有就用 add_repo 加上。

先读 `读blog/setup.html`(尤其「Provenance:谁找的」一节)和 `读blog/index.html` 里最近两周的卡片,心里有数:已经写过的不再写。

## 2. 找什么

**每次最多 3 条,宁缺毋滥,找不到好的就少写,一条没有也行。** 每条都要是真的够格。

- 有想象力、用户自己想不到去搜的东西,用户会很开心。兴趣重点是金融交易、AI、AI 短剧,但意外之喜不必在这三个里,越出人意料越好
  - 用户很喜欢过 **hormuz-strait**(实时查霍尔木兹海峡和油轮通行)。它只是一个例子,不是模板:别只找「地缘 → 油价 → 交易」这一类,每次换着方向
- 形式不限:GitHub 仓库、YouTube 教育视频、播客、论文都行,放进读 Blog 对应的分类(`GitHub 交易 / AI 短剧热门`、`GitHub 其他热门`、`YouTube 教育`、`炒股 Podcast / 教育`、`论文`)
- 用网页搜索(WebSearch)找。仓库要 `git clone --depth 1` 下来亲自看(云端的 GitHub 工具只能访问会话里的仓库,别的仓库靠 clone):最近 6 个月有提交、内容实在、不是营销页
- **别和读 Blog 每日撞车**:它自己每天也会放 1 条「意外之喜」(看 `读blog/setup.html` 的每日规则)。读最近两周的卡片,它往哪个方向找了,你就换个方向;同一个东西已经有卡片就跳过
- 跳过:读 Blog 里已有的;Knowledge Vault 里已有的 —— 就在同一个仓库:`读blog/_vault/skills/`、`读blog/_vault/leads.json`、`读blog/_vault/rejected.json`

## 3. 写成卡片

照 `读blog/index.html` 现有卡片的写法,一条一张 `<article class="article-card">`,**必须带 provenance**:

```html
<article class="article-card" data-found-by="vault-weekly">
<span class="tag-pill">GitHub 其他热门</span>
<h3><a href="<地址>" target="_blank" rel="noopener"><名字></a></h3>
<p><一两句中文:它是什么、为什么意外></p>
<p class="meta">来源:GitHub · <星数> stars · <许可> · <日期> · 判断:<一句判断> · 发现:Knowledge Vault 意外之喜</p></article>
```

- 放进当天的「已读笔记 · YYYY-MM-DD」那个 `<section>`(美东日期);当天还没有就在最上面新建一个,和现有的写法一样
- 顶部分类卡片上的「已读 N 篇」跟着加上
- 数字(星数、回测结果)写清楚出处,作者自报的注明「不可直接采信」
- 不删、不改别的 agent 写的卡片

## 4. 推送

```
cd /tmp/reading
git add 读blog/index.html
git commit -m "读 Blog <日期>:Knowledge Vault 意外之喜 <N> 条"   # N 最多 3
git fetch origin main && git rebase origin/main && git push origin HEAD:main
```

另一个 agent 也在推 `main`,push 被拒就 fetch + rebase 再推,冲突只会在 `读blog/index.html`,两边的卡片都留着。**直接推 main,不开 PR**,GitHub Pages 几分钟后自动上线。

## 5. 收尾

在 thread 里发一段简短中文总结:写了几条(每条一行:名字 + 一句为什么意外 + 分类),reading 的 commit 链接。一条都没写就说一句「这次没找到够格的意外之喜」。
