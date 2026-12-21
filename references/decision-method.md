# 支持产品决策的探索性编码

decision-taxonomy.json分别定义使用资料、任务用途、方案、权限与笔记边界、具体问题。各维度多标签，未提及显示为缺失。用户要画像时优先用这些任务特征描述人群，职业、年龄、组织规模只能从明确自报提取。

自动规则生成有原文引用的初步编码，不应声称完成逐条语义审核。方案增加自述自建、自述使用语境、建议或设想、未说明采用。即使检测到使用动词，也仍需要人工复核其宾语。作者自荐可单独排除。只开放一个文件不能由“只读工具白名单”推断，AI/人类笔记分离不能由一般版本管理或来源字段推断。

原帖提及率 = 命中该分类的不同原帖数 / 当前筛选下全部原帖数。
关联帖互动权重 = 命中分类的帖子num_comments之和 / 当前全部帖num_comments之和。
这描述关联帖的整体互动，不是该分类评论的占比。标签重叠，不归一到100%。评论单独按有效评论计数，不混入帖数分母，不当作独立人数。

原文含notebook不能命中ebook，report不能命中repo。保留相应词边界测试。低频需求应逐条复核。搜索采样偏差使未命中不能解释为无市场需求，细分知识管理场景需要另行设计检索和样本。

网页包含场景用途矩阵、证据联动、方案使用语境筛选、月份折线及社区分图比较。12月截至日期为局部窗口，需要单独标识，不能用原始帖数推断增长。社区日均帖与评论中位数单位不同，不共用纵轴。基线窗口不同要分色且明示日期。图表不使用外部CDN，报告离线可打开。

本次联网参考了 [OpenAI data-visualization](https://skills.sh/openai/plugins/data-visualization)、[d3-data-visualization](https://skills.sh/openai/plugins/d3-data-visualization)与[Anthropic frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)。未新增安装这些第三方Skill。采用自包含SVG实现，不依赖D3运行库。

数据来源要分开表述。内容发布于Reddit，结构化字段取自Arctic Shift公开API，搜索仅发现候选。Arctic Shift文档说明不包含私密或隔离社区，约36小时后更新部分元数据。分页完成不代表归档覆盖完整，必须用“所获归档基线”，缺少Reddit同期权威全集时不能给完整性百分比。

## 易懂标签与月份对照

label-help.json保存标签的通俗名称、解释和例子。用户界面用“多少篇帖子提到”，不叫点击率。互动选项明确写成“这些帖子收到的评论占比”，解释其分母；未采集点击量，不应声称点击率。项目决策与对话记录改写成“之前定了什么、聊过什么”。

monthly_collect.py支持固定社区和固定月初观察天数，按无关键词窗口读帖子再本地筛选。月份跨度、天数、页数和缓存均可配置，例如下面命令采集每月1—7日。若用户要求整月全量，不得用固定天数样本代替而不说明。遇到服务不可用，应保留各窗口失败、已取得条数及实际覆盖，报告不能把失败的0当成无讨论。

```sh
python3 <skill目录>/scripts/monthly_collect.py --start 2026-02 --end 2026-12 --days 7 --communities AI_Agents ClaudeCode mcp --cache work/monthly-cache --raw work/monthly
```

月度分析数据包含months、cohort_ids与逐社区完成状态。decision_report.py的--raw目录若含monthly-analysis.json，网页会加载任务用途多折线，分别展示同口径样本中的帖数和占比。只连接有样本的月份，未完成观察窗口用空心点。每月必须显示样本量，选择某月某用途能回看原帖。跨工具续接等分类为规则初步编码，尚非市场需求估计。

采集后，用monthly_prepare.py整理月度队列，再运行决策报告。source指向此前research.py输出的data.json，保留已有评论和社区基线。raw为monthly_collect.py的输出目录。out中的source.json和monthly-analysis.json可作为decision_report.py的输入。准备脚本按明确的多Agent和上下文词语保守筛选，仍需语义复核。它不自动补齐评论，也不把观察天数扩大为整月。

```sh
python3 <skill目录>/scripts/monthly_prepare.py --source outputs/reddit/data.json --raw work/monthly --out work/monthly-prepared --start 2026-02 --end 2026-12 --communities AI_Agents ClaudeCode mcp
python3 <skill目录>/scripts/decision_report.py --source work/monthly-prepared/source.json --raw work/monthly-prepared --out outputs/reddit-monthly
```
