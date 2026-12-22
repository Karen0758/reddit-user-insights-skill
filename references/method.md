# 配置与口径

config.json 示例，可更换所有关键词、社区和规则。

```json
{
  "topic": "多 Agent 上下文管理",
  "start": "2026-08-01",
  "end": "2026-12-15",
  "subreddits": ["AI_Agents", "ContextEngineering", "mcp"],
  "keywords": ["handoff", "shared memory", "cross-agent", "context", "state"],
  "themes": {"交接": ["handoff"], "记忆": ["memory"], "状态": ["state"]},
  "comment_categories": {"实践": ["I use", "we use"], "故障": ["failed", "lost"], "建议": ["should", "schema"], "追问": ["\\?"]},
  "page_size": 100,
  "post_pages": 0,
  "comment_top": 30,
  "comment_pages": 0,
  "retries": 3
}
```

日期含北京时间首尾自然日，显式时间作为边界时刻，未来终点截至运行时。post_pages/comment_pages为每个社区或原帖页数上限，0为不限。comment_top为热度前多少帖采评论。page_size用1–100。分类值是正则表达式，多标签并存，不能理解为人工情绪判断。

按created_utc升序，满页以末条时间前1秒重叠查询并按ID去重。同秒满页游标停滞会报告覆盖不足。缺字段、失败、分页上限同样标记。

普通帖排除置顶、移除与删除内容及删除作者，保留零评论。中位数取无关键词普通帖num_comments集合，缺值不补0。日均按窗口秒数/86400计算，包含零发帖日。分页完成仅说明归档查询到达末页，Reddit实际采集覆盖率未知，不写无依据百分比。

评论仅取研究日期内的数据，不能称为原帖终生全量评论。归档评论数与取得的评论条数分别保留。互动字段可能有约36小时更新滞后，热度按评论数降序，同数按score排序。

[Arctic Shift官方API文档](https://github.com/ArthurHeitmann/arctic_shift/blob/master/api/README.md)，2026-12-15核对。无可用性保证，全文检索实现可能变化，脚本不依赖其语义。基础Client支持ID批量核验和缓存。每次成功响应保存URL、获取时间与原始字段，缓存支持离线复算。

采集脚本写出的 report.html 由 `scripts/insight_report.py` 渲染。结构化字段、编码和词频规则见 [洞察报告结构](insight-schema.md)。自动页里的主题和立场是规则计数；要写成研究发现，必须另附人工编码和叙事，且每条依据都能在原文里找到。
