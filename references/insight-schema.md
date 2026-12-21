# 洞察报告结构

人工审核样本还可以带这些块。数字由生成器按证据重算，不从叙事里抄：

- `decisions`：一屏结论。每条要有 `evidence_refs`。
- `segments`：服务对象。写情境、要完成的事、现在的办法，不推断年龄或职业。
- `problems`：`mechanism` 只能是阻断上手、静默失败、迫使人工兜底、直接弃用。`severity` 为高/中/低，`solvability` 为可解/难解，两者都是用研判断。帖数和引用数按 `evidence_refs` 重算。
- 优先级：涉及审核帖数不低于这批问题的中位数，记为高频。高频且可解、高频且难解、低频且严重性为高、其余低频，分别落入四格。
- `solutions`：做法，并用 `problem_ids` 指回问题。
- `delegation.stages` 是放手梯度。用户分层用 `stage` 挂到某一阶，并写短的 `stuck` 和 `now`。
- `solutions` 用 `problem_ids` 连到问题。页面按这条关系画线。
- `commercial`：`observed` 只写样本里的说法，`inference` 才写策略推导。`left` / `right` 是权衡两端，`lean` 只能是 left、right 或 both，表示样本更常停在哪一侧，不是比例。不写市场规模和价格。
- `heat_labels` 只给讨论最多的帖一个短标注，帖数仍按归档评论数重算。


报告分两条路径，数字都要从源数据重算。

## 归档候选

`research.py` 写出 `data.json` 后，由 `insight_report.py` 生成 `report.html`、`insight.json`、`coded-units.csv` 和 `word-frequencies.csv`。

- 帖子仍是关键词候选。页面标题和限制里写明“待审核”。
- 主题取配置规则命中的第一个标签，原始多标签留在 `posts.csv`。
- 立场按固定顺序做规则初编：先看问号，再匹配反证、条件性采用、方案推荐、问题抱怨、正面经验，未命中记为其他。这不是情绪比例。
- 不生成任务机会矩阵。没有人工叙事时，不填假设。

## 人工审核样本

输入三份文件：

- `evidence.json`：帖子、引用评论、扫描覆盖、限制。帖子要有 Reddit 链接、score、`num_comments`；评论要有永久链接。
- `coding.json`：每条帖子和引用评论恰好一条主编码。`evidence` 必须是标题、已保存正文或评论正文的连续子串。立场只用：提问求证、问题抱怨、方案推荐、条件性采用、正面经验、反证、其他。自荐句子另记，不占立场。
- `narrative.json`：结论、发现和任务行。每条发现、每个任务都要引用已编码的 `post:` 或 `comment:`。任务必须带 `"hypothesis": true`。

生成命令：

```sh
python3 scripts/insight_report.py --source evidence.json --coding coding.json --narrative narrative.json --out .
```

同一输入会得到同一份 HTML。日期使用数据里的整理日，不把运行时刻写进页面。

## 哪些数字可以出现

- 审核帖数 = `posts` 条数。
- 引用评论数 = `quotes` 条数。引用评论才有正文。
- 归档评论合计 = 各帖 `num_comments` 相加，不是去重人数。
- 可读评论数 = 各帖 `usable_comments` 相加。它是覆盖记录；这些正文如果没有入库，就不能拿去做主题、立场或词频。
- 词频只统计已保存的标题、正文和引用评论。英文不词干化。`ai`、`agent`、`agents` 标成检索词。
- 扫描帖数、粗筛对照如果出现，必须来自 `scan` 或 `topic_comparison`，并写明不是重点样本的分布。

缺字段就留空或报错，不用 0 代替未知，也不把自荐和自测写成事实。
