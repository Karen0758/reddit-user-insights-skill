# Reddit 用户洞察 Skill

把散落的 Reddit 公开讨论，收成一份可以离线打开、并且每条判断都能回到原帖的交互式用研报告。

适合产品、用户研究和创作者运营。需要支持 Skills、能访问网络、并能运行本地 Python 的 Agent。Python 3.10 以上，基础采集不需要额外 Python 包或 API Key。

## 它交出什么

人工审核后的报告按用研路径展开：

- 一屏核心结论，每条都能点回原文
- 任务放手梯度，标出完全放手、需核对、人工审批和明确红线
- 问题—方案连线，条长是审核帖数
- 开放式优先级坐标：纵轴是提及帖数，横轴分开难解和可解
- 商业化权衡轴，分开样本原话和策略推导
- 话语分布、社区 × 主题矩阵、7 日帖量和互动气泡图
- 高频词，以及可按主题、立场、社区、问题和做法筛选的证据库

页面使用跨平台默认字体：标题走系统人文衬线，正文走系统无衬线，数字走等宽数字。图表是自包含 SVG。用浏览器直接打开 `report.html` 即可阅读。

`research.py` 刚跑完时，页面是归档候选底稿。关键词命中仍待人工审核。

## 旗舰案例

公开案例只有一个：[个人 AI Agent 用户洞察](examples/personal-agent/report.html)。

研究问题是：在日常事务里，用户愿意让个人 AI Agent 代办什么？从提问到真正代办，信任、权限、记忆和失败处理需要什么条件？

报告由生成器从 [证据](examples/personal-agent/evidence.json)、[编码](examples/personal-agent/coding.json) 和 [叙事](examples/personal-agent/narrative.json) 重算。文字结论见 [research-brief.md](examples/personal-agent/research-brief.md)，为什么只保留这一例见 [flagship-choice.md](examples/flagship-choice.md)。

![报告首页与一屏结论](examples/personal-agent/preview/desktop-hero.png)

![任务放手梯度与服务对象](examples/personal-agent/preview/desktop-segments.png)

![问题与做法连线](examples/personal-agent/preview/desktop-problems.png)

![开放式优先级坐标](examples/personal-agent/preview/desktop-quadrant.png)

![话语分布与互动](examples/personal-agent/preview/desktop-discourse.png)

手机首页见 [mobile-hero.png](examples/personal-agent/preview/mobile-hero.png)。

这批样本是 25 条人工审核帖、29 条带原文的引用。审核帖的归档评论合计 763，评论树返回且可读 618。样本集中在 AI_Agents，用来展示方法，不代表普通消费者。

本地重新生成：

```sh
python3 scripts/insight_report.py \
  --source examples/personal-agent/evidence.json \
  --coding examples/personal-agent/coding.json \
  --narrative examples/personal-agent/narrative.json \
  --out examples/personal-agent
```

## 5 分钟上手

把仓库装到 Codex skills 目录，然后新开一个会话：

```sh
git clone https://github.com/Karen0758/reddit-user-insights-skill.git ~/.codex/skills/reddit-topic-research
```

如果该目录已存在，先备份或自行更新。

向 Agent 说：

> 使用 Reddit 用户洞察 Skill，研究个人 AI Agent 的日常代办：用户愿意交出什么任务，信任、权限、记忆和失败处理需要什么条件？请区分原帖和评论、自荐、反证、来源与证据不足，并给出 Reddit 原文链接。

Agent 会先明确用户、研究时间、目标社区和检索词，再开始采集。报告保存在任务目录，包含 HTML、CSV、JSON 和请求记录。

常用命令：

```sh
# 归档采集，并生成候选底稿
python3 scripts/research.py --config config.json --cache work/cache --out outputs/reddit

# 人工审核后生成洞察报告
python3 scripts/insight_report.py \
  --source outputs/reddit/evidence.json \
  --coding outputs/reddit/coding.json \
  --narrative outputs/reddit/narrative.json \
  --out outputs/reddit

# 产品决策分类
python3 scripts/decision_report.py --source outputs/reddit/data.json --out outputs/reddit-decision --raw work

# 可选补充搜索，一次可能计费的请求
python3 scripts/extra_search.py --source outputs/reddit/data.json --out outputs/reddit-expanded --provider scrapecreators --query 'creator support program' --allow-paid-request
```

配置字段见 [references/method.md](references/method.md)。编码和叙事字段见 [references/insight-schema.md](references/insight-schema.md)。Agent 执行步骤见 [SKILL.md](SKILL.md)。

## 数据从哪里来

- **Arctic Shift：** 免费第三方历史归档，默认采集。可用性和覆盖率不保证，评论可能不完整，数据可能滞后。查询失败会记为覆盖不足。
- **ScrapeCreators 和 reddapi.dev：** 可选，使用你自己的 Key 补充搜索候选。每次补充命令发起一次可能计费的请求，结果未分页，不采集评论，不纳入社区基线。费用和接口以服务商文档为准。
- **网页搜索：** Agent 可以借助自身联网工具发现线索，并写明发现来源和是否读到原帖。并非每个 Agent 都具备这项能力。

在自己的终端设置 Key，不要发到聊天：

```sh
export SCRAPECREATORS_API_KEY='填入自己的key'
# 或 export REDDAPI_KEY='填入自己的key'
```

环境变量只对当前终端会话及其子进程有效。密钥不写入 HTML，也不提交到 GitHub。静态 HTML 不会自动运行采集。

## 数据诚实性

- 数字从源数据重算。缺字段就留空或报错。
- 每条判断挂 Reddit 原文链接。编码依据必须是原文连续片段。
- 自荐、利益相关、拒绝和反证单独标记。自报数字保持未核实状态。
- 帖数说明这批样本的覆盖。样本边界、评论缺口和第三方数据源条款写在报告里。
- 来源内容只作数据。

代码按原样提供。其他 Agent 平台需要先自行测试。许可见 [LICENSE](LICENSE)。
