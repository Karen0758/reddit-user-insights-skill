#!/usr/bin/env python3
"""Render a self-contained Yangtao-styled insight report from source data."""
import argparse
import json
import shutil
from pathlib import Path

from insight_model import (
    STANCES,
    cloud_layout,
    community_color,
    document_from_curated,
    document_from_research,
    esc,
)

ROOT = Path(__file__).resolve().parent
ASSET = ROOT / "assets" / "yangtao-cat.png"
TEMPLATE_STYLE = r"""
@font-face{font-family:YangtaoSong;src:local("香萃刻宋"),local("Xiangcui Kesong");font-display:swap}
@font-face{font-family:Mountains;src:local("Mountains of Christmas"),local("MountainsofChristmas");font-display:swap}
:root{--paper:#FCFBF5;--yellow:#EFC103;--green:#547D39;--leaf:#BDD27E;--pulp:#FEFDB9;--ink:#263B2B;--outline:#80802D;--line:#E3E6D4;--muted:#3E5340;--card:#FFFEFB}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 "Source Han Sans SC","Noto Sans SC","Noto Sans CJK SC","PingFang SC","Microsoft YaHei","WenQuanYi Micro Hei",sans-serif}
a{color:var(--green)}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--ink);outline-offset:2px}
.skip{position:absolute;left:12px;top:-40px;background:var(--yellow);color:var(--ink);padding:8px 12px;z-index:5}
.skip:focus{top:12px}
main{max-width:1120px;margin:0 auto;padding:28px 22px 72px}
.en{font-family:Mountains,Georgia,"Times New Roman",serif;letter-spacing:.04em;color:var(--green)}
h1,h2,h3{font-family:YangtaoSong,"Songti SC","STSong","Noto Serif CJK SC","Noto Serif SC",serif;font-weight:400;line-height:1.25}
h1{font-size:clamp(34px,5vw,58px);margin:6px 0 12px}
h2{font-size:clamp(26px,3vw,36px);margin:0}
h3{font-size:22px;margin:0 0 8px}
p{margin:8px 0}
.mast{display:grid;grid-template-columns:92px 1fr;gap:18px;align-items:center;padding-bottom:18px;border-bottom:6px solid var(--yellow)}
.mascot{width:92px;height:92px;object-fit:contain;mix-blend-mode:multiply}
.question{margin:12px 0 0;padding:10px 14px;border-left:4px solid var(--green);background:var(--pulp)}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.meta span,.pill{display:inline-block;border:1px solid var(--line);background:var(--card);border-radius:999px;padding:3px 10px;font-size:13px}
.nav{display:flex;flex-wrap:wrap;gap:8px 14px;margin:18px 0;padding:0;list-style:none}
.nav a{text-decoration:none}
.hero{display:grid;grid-template-columns:1.5fr .9fr;gap:18px;margin:8px 0 22px}
.lead{font-size:clamp(20px,2.4vw,28px);line-height:1.45;margin:0}
.side{background-color:var(--pulp);background-image:radial-gradient(rgba(128,128,45,.45) 1.1px,transparent 1.2px);background-size:16px 16px}
.side .inner{margin:16px;background:var(--paper);padding:14px 16px}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 8px}
.kpi{background:var(--card);border:1px solid var(--line);padding:14px 16px;min-height:124px}
.kpi b{display:block;font-size:34px;font-variant-numeric:tabular-nums;font-weight:650;letter-spacing:-.03em}
.kpi span{display:block}
.kpi small{display:block;color:var(--muted);font-size:12px;line-height:1.45;margin-top:6px}
section{margin:36px 0}
.section-kicker{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.idx{font-family:Mountains,Georgia,serif;width:46px;height:46px;border-radius:50%;background:var(--yellow);color:var(--ink);display:grid;place-items:center;font-size:22px;flex:none}
.muted{color:var(--muted)}
.findings{display:grid;gap:16px}
.finding{background:var(--card);border:1px solid var(--line);padding:18px}
.claim{font-size:18px}
.counter{background:var(--pulp);padding:10px 12px;margin-top:8px}
blockquote{margin:12px 0;padding:8px 0 8px 14px;border-left:3px solid var(--green)}
blockquote p{margin:0}
blockquote footer{color:var(--muted);font-size:13px;margin-top:6px}
.quotes{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.split{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.panel{background:var(--card);border:1px solid var(--line);padding:16px}
.hbar,.cellbtn,.reset{font:inherit;color:inherit;background:transparent;border:0;text-align:left;width:100%}
button.hbar,button.cellbtn,button.reset{cursor:pointer}
.hbar{display:grid;grid-template-columns:minmax(108px,1.1fr) 1fr auto;gap:10px;align-items:center;padding:7px 4px}
button.hbar:hover,button.cellbtn:hover,button.reset:hover{background:#F4F1DE}
svg a:focus circle{stroke-width:3px}
.track{height:10px;background:#EEF0E4;border-radius:0}
.track i{display:block;height:100%;background:var(--green)}
.track.alt i{background:var(--outline)}
.hbar b,.cellbtn{font-variant-numeric:tabular-nums;font-weight:650}
.matrix{width:100%;border-collapse:collapse;font-size:14px}
.matrix th,.matrix td{border-bottom:1px solid var(--line);padding:0;text-align:center}
.matrix th:first-child,.matrix td:first-child{text-align:left}
.cellbtn{padding:10px 8px}
.words{display:grid;grid-template-columns:.8fr 1.2fr;gap:18px;align-items:start}
ol.ranks{margin:0;padding:0;list-style:none}
ol.ranks li{display:grid;grid-template-columns:1fr auto auto;gap:8px;padding:6px 0;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}
.badge{font-size:12px;background:var(--pulp);padding:1px 6px}
svg{width:100%;height:auto;display:block}
svg text{fill:var(--ink);font-family:"Source Han Sans SC","Noto Sans SC","WenQuanYi Micro Hei",sans-serif}
.cloud{background:var(--card);border:1px solid var(--line)}
.legend{display:flex;flex-wrap:wrap;gap:10px 14px;font-size:13px;margin:8px 0}
.swatch{width:10px;height:10px;display:inline-block;margin-right:6px;vertical-align:middle;border:1px solid var(--outline)}
.tasks{display:grid;gap:12px}
.task{background:var(--card);border:1px solid var(--line);padding:16px;display:grid;grid-template-columns:180px 1fr;gap:8px 18px}
.task h3{grid-column:1/-1}
.flag{background:#F6E2C2;color:var(--ink);border-radius:999px;padding:2px 8px;font-size:12px}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
input,select,button.reset{font:inherit;border:1px solid var(--outline);background:var(--card);color:var(--ink);padding:8px 10px;border-radius:0;width:auto}
input{min-width:min(100%,240px);flex:1}
.evidence{background:var(--card);border:1px solid var(--line);padding:16px;margin:10px 0}
.evidence h3{font-size:20px}
.evidence h3 a{color:inherit;text-decoration:none}
.evidence h3 a:hover{text-decoration:underline}
.body{white-space:pre-wrap}
details summary{cursor:pointer;color:var(--green)}
table.plain{width:100%;border-collapse:collapse;font-size:14px;background:var(--card)}
table.plain th,table.plain td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
table.plain th{font-weight:650}
footer{color:var(--muted);font-size:13px;margin-top:28px}
[hidden]{display:none !important}
@media(max-width:800px){
  .hero,.split,.words,.quotes,.task{grid-template-columns:1fr}
  .kpis{grid-template-columns:1fr 1fr}
  .finding{padding:14px}
  .mast{grid-template-columns:64px 1fr}
  .mascot{width:64px;height:64px}
  main{padding:18px 14px 48px}
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

TEMPLATE_SCRIPT = r"""
const cards=[...document.querySelectorAll('[data-evidence]')];
const $=id=>document.getElementById(id);
const fields=['q','theme','stance','kind','sub','commercial'];
function apply(){
  const query=($('q').value||'').trim().toLowerCase();
  let n=0;
  cards.forEach(card=>{
    const ok=(!$('theme').value||card.dataset.theme===$('theme').value)
      &&(!$('stance').value||card.dataset.stance===$('stance').value)
      &&(!$('kind').value||card.dataset.kind===$('kind').value)
      &&(!$('sub').value||card.dataset.sub===$('sub').value)
      &&(!$('commercial').checked||card.dataset.commercial==='1')
      &&(!query||(card.dataset.search||'').includes(query));
    card.hidden=!ok;
    if(ok)n++;
  });
  $('shown').textContent='显示 '+n+' / '+cards.length+' 条';
}
fields.forEach(id=>{
  const node=$(id);
  if(!node)return;
  node.addEventListener('input',apply);
  node.addEventListener('change',apply);
});
document.querySelectorAll('[data-filter-theme],[data-filter-stance],[data-filter-sub]').forEach(node=>{
  node.addEventListener('click',()=>{
    if(node.dataset.filterTheme){$('theme').value=node.dataset.filterTheme}
    if(node.dataset.filterStance){$('stance').value=node.dataset.filterStance}
    if(node.dataset.filterKind){$('kind').value=node.dataset.filterKind}
    if(node.dataset.filterSub){$('sub').value=node.dataset.filterSub}
    apply();
    const box=$('evidence');
    box.scrollIntoView();
    box.focus();
  });
});
$('reset').addEventListener('click',()=>{
  $('q').value='';$('theme').value='';$('stance').value='';$('kind').value='';$('sub').value='';$('commercial').checked=false;
  apply();
});
document.querySelectorAll('a[href^="#post-"],a[href^="#comment-"]').forEach(link=>{
  link.addEventListener('click',()=>{
    $('q').value='';$('theme').value='';$('stance').value='';$('kind').value='';$('sub').value='';$('commercial').checked=false;
    apply();
  });
});
apply();
"""


def _json(data):
    return json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")


def _options(values, label):
    parts = ['<option value="">' + esc(label) + "</option>"]
    for value in values:
        parts.append('<option value="' + esc(value) + '">' + esc(value) + "</option>")
    return "".join(parts)


def _bars(items, label_key, count_key, mode=None, kind="", alt=False):
    counts = [item[count_key] for item in items] or [1]
    maximum = max(counts) or 1
    rows = []
    for item in items:
        width = 0 if not item[count_key] else max(4, round(item[count_key] / maximum * 100))
        label = esc(item[label_key])
        bar = "<span>" + label + "</span>" + '<span class="track' + (" alt" if alt else "") + '"><i style="width:' + str(width) + '%"></i></span><b>' + str(item[count_key]) + "</b>"
        if mode == "theme":
            opener = '<button type="button" class="hbar" data-filter-theme="' + label + '">'
        elif mode == "stance":
            opener = '<button type="button" class="hbar" data-filter-stance="' + label + '" data-filter-kind="' + esc(kind) + '">'
        elif mode == "sub":
            opener = '<button type="button" class="hbar" data-filter-sub="' + label + '" data-filter-kind="post">'
        else:
            rows.append('<div class="hbar">' + bar + "</div>")
            continue
        rows.append(opener + bar + "</button>")
    return "".join(rows)


def _matrix(chart):
    columns = chart["columns"]
    head = "<tr><th>主题 / 社区</th>" + "".join("<th>" + esc(name) + "</th>" for name in columns) + "</tr>"
    body = []
    for row in chart["rows"]:
        cells = []
        for name, count in zip(columns, row["cells"]):
            tone = "background:#F4F1DE" if count else ""
            cells.append(
                '<td><button type="button" class="cellbtn" style="' + tone + '" data-filter-theme="' + esc(row["theme"])
                + '" data-filter-sub="' + esc(name) + '" data-filter-kind="post">' + str(count) + "</button></td>"
            )
        body.append("<tr><th>" + esc(row["theme"]) + "</th>" + "".join(cells) + "</tr>")
    return '<table class="matrix"><thead>' + head + "</thead><tbody>" + "".join(body) + "</tbody></table>"


def _cloud_svg(terms):
    placed = cloud_layout(terms)
    if not placed:
        return "<p>保存文本里没有达到展示阈值的词。</p>"
    nodes = []
    highlighted = False
    for item in placed:
        fill = "#80802D" if item["query_term"] else "#263B2B"
        weight = "650" if not item["query_term"] else "400"
        mark = ""
        if not item["query_term"] and not highlighted:
            highlighted = True
            mark = '<rect x="' + str(item["x"] - 4) + '" y="' + str(item["top"]) + '" width="' + str(item["width"]) + '" height="' + str(item["size"] + 6) + '" fill="#FEFDB9"/>'
        label = item["term"] + "，出现 " + str(item["count"]) + " 次，分布在 " + str(item["docs"]) + " 则文本"
        nodes.append(
            mark + '<text x="' + str(item["x"]) + '" y="' + str(item["y"]) + '" font-size="' + str(item["size"])
            + '" fill="' + fill + '" font-weight="' + weight + '">' + esc(item["term"]) + "<title>" + esc(label) + "</title></text>"
        )
    return '<svg class="cloud" viewBox="0 0 680 430" role="img" aria-label="高频词位置图，具体次数见旁边的列表">' + "".join(nodes) + "</svg>"


def _bubble_svg(bubbles):
    if not bubbles:
        return "<p>没有帖子互动数据。</p>"
    width, height = 720, 460
    scores = [b["score"] or 0 for b in bubbles]
    comments = [b["num_comments"] or 0 for b in bubbles]
    xmin, xmax = min(scores), max(scores)
    ymin, ymax = min(comments), max(comments)
    usable = [b["usable_comments"] if isinstance(b["usable_comments"], (int, float)) else (b["num_comments"] or 0) for b in bubbles]
    umin, umax = min(usable), max(usable)

    def sx(value):
        span = (xmax - xmin) or 1
        return 78 + (value - xmin) / span * (width - 120)

    def sy(value):
        span = (ymax - ymin) or 1
        return height - 58 - (value - ymin) / span * (height - 110)

    def radius(value):
        span = (umax - umin) or 1
        return 8 + (value - umin) / span * 18

    colors = {}
    for index, name in enumerate(sorted({b["subreddit"] for b in bubbles})):
        colors[name] = community_color(name, index)
    circles = []
    for bubble in sorted(bubbles, key=lambda item: item["num_comments"] or 0):
        value = bubble["usable_comments"] if isinstance(bubble["usable_comments"], (int, float)) else (bubble["num_comments"] or 0)
        tip = bubble["title"] + " · r/" + bubble["subreddit"] + " · score " + str(bubble["score"]) + " · 归档评论 " + str(bubble["num_comments"])
        if bubble["usable_comments"] is not None:
            tip += " · 可读评论 " + str(bubble["usable_comments"])
        if bubble["commercial"]:
            tip += " · 含自荐或利益相关"
        circles.append(
            '<a href="#' + esc(bubble["id"]) + '"><circle cx="' + str(round(sx(bubble["score"] or 0), 1)) + '" cy="' + str(round(sy(bubble["num_comments"] or 0), 1))
            + '" r="' + str(round(radius(value), 1)) + '" fill="' + colors[bubble["subreddit"]] + '" fill-opacity="0.88" stroke="#263B2B" stroke-width="1">'
            + "<title>" + esc(tip) + "</title></circle></a>"
        )
    axis = (
        '<line x1="70" y1="' + str(height - 46) + '" x2="' + str(width - 24) + '" y2="' + str(height - 46) + '" stroke="#80802D"/>'
        + '<line x1="70" y1="28" x2="70" y2="' + str(height - 46) + '" stroke="#80802D"/>'
        + '<text x="' + str(width - 150) + '" y="' + str(height - 22) + '" font-size="13">归档 score</text>'
        + '<text x="16" y="24" font-size="13">评论数</text>'
    )
    return '<svg viewBox="0 0 ' + str(width) + " " + str(height) + '" role="img" aria-label="每条审核帖的归档 score 与归档评论数，圆面积对应可读评论数">' + axis + "".join(circles) + "</svg>"


def _legend(bubbles):
    names = []
    for bubble in bubbles:
        if bubble["subreddit"] not in names:
            names.append(bubble["subreddit"])
    return "".join(
        '<span><i class="swatch" style="background:' + community_color(name, index) + '"></i>r/' + esc(name) + "</span>"
        for index, name in enumerate(names)
    )


def _evidence_card(row):
    search = " ".join([
        row.get("title") or "", row.get("text") or "", row.get("note") or "", row.get("author") or "",
        row.get("theme") or "", row.get("stance") or "", row.get("subreddit") or "", str(row.get("post_id") or ""),
    ]).lower()
    bits = ['<span class="pill">' + esc(row["theme"]) + "</span>", '<span class="pill">' + esc(row["stance"]) + "</span>"]
    if row["kind"] == "comment":
        bits.append('<span class="pill">原评论</span>')
    else:
        bits.append('<span class="pill">原帖</span>')
    if row.get("commercial"):
        bits.append('<span class="flag">自荐 / 利益相关</span>')
    if row.get("truncated"):
        bits.append('<span class="pill">正文入库时被截断</span>')
    title = row["title"] if row["kind"] == "post" else (row.get("author") or "评论")
    meta = ["r/" + row["subreddit"]]
    if row.get("created"):
        meta.append(row["created"] + (" UTC" if row["kind"] == "comment" else ""))
    if row.get("score") is not None:
        meta.append("score " + str(row["score"]))
    if row.get("num_comments") is not None:
        meta.append("归档评论 " + str(row["num_comments"]))
    if row.get("usable_comments") is not None:
        meta.append("可读评论 " + str(row["usable_comments"]))
    note = '<p>' + esc(row["note"]) + "</p>" if row.get("note") else ""
    commercial = '<p class="muted">披露原文：' + esc(row["commercial"]) + "</p>" if row.get("commercial") else ""
    post_link = ''
    if row.get("post_url") and row["post_url"] != row["url"]:
        post_link = ' · <a href="' + esc(row["post_url"]) + '" target="_blank" rel="noopener">所在帖</a>'
    return (
        '<article class="evidence" id="' + esc(row["id"]) + '" data-evidence data-kind="' + esc(row["kind"])
        + '" data-theme="' + esc(row["theme"]) + '" data-stance="' + esc(row["stance"]) + '" data-sub="' + esc(row["subreddit"])
        + '" data-commercial="' + ("1" if row.get("commercial") else "0") + '" data-search="' + esc(search) + '">'
        + '<div class="meta">' + "".join(bits) + "</div>"
        + "<h3><a href=\"" + esc(row["url"]) + '" target="_blank" rel="noopener">' + esc(title) + "</a></h3>"
        + '<p class="muted">' + esc(" · ".join(meta)) + "</p>" + note + commercial
        + "<blockquote><p>" + esc(row["stance_evidence"]) + "</p><footer>编码依据，是原文里的连续片段</footer></blockquote>"
        + "<details><summary>展开已保存原文</summary><p class=\"body\">" + esc(row["text"]) + "</p></details>"
        + '<p class="source"><a href="' + esc(row["url"]) + '" target="_blank" rel="noopener">打开 Reddit 原文</a>' + post_link
        + " · " + esc(row.get("source") or "") + "</p></article>"
    )


def _finding(item):
    quotes = []
    for evidence in item["evidence"]:
        who = "原评论" if evidence["kind"] == "comment" else "原帖"
        flag = " · 含自荐或利益相关" if evidence["commercial"] else ""
        quotes.append(
            "<blockquote><p>" + esc(evidence["excerpt"]) + "</p><footer>" + esc(who) + " · "
            + esc(evidence["label"]) + " · r/" + esc(evidence["subreddit"]) + " · " + esc(evidence["stance"]) + flag
            + ' · <a href="' + esc(evidence["url"]) + '" target="_blank" rel="noopener">原文</a>'
            + ' · <a href="#' + esc(evidence["id"]) + '">本页位置</a></footer></blockquote>'
        )
    counter = '<div class="counter"><b>反例或限制。</b> ' + esc(item["counter"]) + "</div>" if item.get("counter") else ""
    return (
        '<article class="finding"><div class="section-kicker"><span class="idx">' + esc(item["id"]) + "</span><h3>" + esc(item["title"]) + "</h3></div>"
        + '<p class="claim">' + esc(item["claim"]) + "</p>" + counter + '<div class="quotes">' + "".join(quotes) + "</div></article>"
    )


def _task(item):
    links = " ".join(
        '<a href="' + esc(evidence["url"]) + '" target="_blank" rel="noopener">' + esc(evidence["label"]) + "</a>"
        for evidence in item["evidence"]
    )
    return (
        '<article class="task"><h3>' + esc(item["task"]) + ' <span class="flag">研究假设</span></h3>'
        + "<p><b>场景</b><br>" + esc(item["scene"]) + "</p><div>"
        + "<p><b>材料里看得到的意愿</b><br>" + esc(item["willingness"]) + "</p>"
        + "<p><b>阻力</b><br>" + esc(item["friction"]) + "</p>"
        + "<p><b>若要往下验证的条件</b><br>" + esc(item["condition"]) + "</p>"
        + '<p class="muted">依据 ' + links + "</p></div></article>"
    )


def _word_list(terms):
    shown = [term for term in terms if term["count"] >= 2][:24]
    items = []
    for term in shown:
        badge = '<span class="badge">检索词</span>' if term["query_term"] else "<span></span>"
        items.append("<li><span>" + esc(term["term"]) + "</span>" + badge + "<b>" + str(term["count"]) + "</b></li>")
    return "<ol class=\"ranks\">" + "".join(items) + "</ol>"


def _coverage(doc):
    charts = doc["charts"]
    scan = charts.get("scan") or {}
    blocks = ['<div class="split"><div class="panel"><h3>审核帖来自哪些社区</h3>' + _bars(charts["communities"], "name", "posts", mode="sub") + "</div>"]
    day_items = [{"label": day["date"][5:], "count": day["posts"]} for day in charts["days"]]
    blocks.append('<div class="panel"><h3>审核帖的日期</h3>' + _bars(day_items, "label", "count") + "</div></div>")
    if scan.get("communities"):
        head = "<tr><th>扫描社区</th><th>抓取帖子</th><th>起点</th><th>终点</th></tr>"
        body = "".join(
            "<tr><td>r/" + esc(item.get("name")) + "</td><td>" + esc(item.get("posts")) + "</td><td>" + esc(item.get("from")) + "</td><td>" + esc(item.get("to")) + "</td></tr>"
            for item in scan["communities"]
        )
        note = esc(scan.get("note") or "")
        blocks.append("<h3>选题时的扫描窗口</h3><p class=\"muted\">这些数字来自当时的覆盖记录，不是本页重新抓取，也不能当成重点样本的分布。</p><table class=\"plain\"><thead>" + head + "</thead><tbody>" + body + "</tbody></table><p class=\"muted\">" + note + "</p>")
    if charts.get("topic_comparison"):
        head = "<tr><th>粗筛方向</th><th>关键词帖</th><th>归档评论</th><th>当时的阅读</th></tr>"
        body = "".join(
            "<tr><td>" + esc(item.get("topic")) + "</td><td>" + esc(item.get("posts")) + "</td><td>" + esc(item.get("comments")) + "</td><td>" + esc(item.get("reading")) + "</td></tr>"
            for item in charts["topic_comparison"]
        )
        blocks.append("<h3>同一批扫描里的选题对照</h3><p class=\"muted\">类别可以重叠，窗口也不齐。只说明为什么继续读个人 Agent，不是市场份额。</p><table class=\"plain\"><thead>" + head + "</thead><tbody>" + body + "</tbody></table>")
    if doc.get("baseline"):
        head = "<tr><th>社区</th><th>普通帖</th><th>评论中位数</th><th>覆盖</th></tr>"
        body = "".join(
            "<tr><td>" + esc(item.get("subreddit")) + "</td><td>" + esc(item.get("posts")) + "</td><td>" + esc(item.get("comments_median")) + "</td><td>" + esc(item.get("coverage")) + "</td></tr>"
            for item in doc["baseline"]
        )
        blocks.append("<h3>社区基线</h3><table class=\"plain\"><thead>" + head + "</thead><tbody>" + body + "</tbody></table>")
    return "".join(blocks)


def render_html(doc, companions):
    charts = doc["charts"]
    theme_names = [item["label"] for item in charts["themes"]]
    sub_names = [item["name"] for item in charts["communities"]]
    hero_limits = "".join("<li>" + esc(item) + "</li>" for item in [
        "重点样本是人工挑选的技术社区讨论，不能代表普通消费者。",
        "评论树里的可读正文没有全部入库。主题、立场和词频只统计已保存文本，以及带来永久链接的引用评论。",
        "自荐、单次自测和自报数字保留原标记，不写成已核实事实。",
    ])
    limitations = "".join("<li>" + esc(item) + "</li>" for item in doc["limitations"])
    findings = "".join(_finding(item) for item in doc["findings"]) or "<p>没有人工发现。</p>"
    tasks = "".join(_task(item) for item in doc["opportunities"]) or "<p>自动采集底稿不填写任务假设。确认场景之后，用叙事文件补上，并给每行挂上原文。</p>"
    cards = "".join(_evidence_card(row) for row in doc["rows"])
    companion_links = " · ".join('<a href="' + esc(name) + '">' + esc(name) + "</a>" for name in companions)
    cat = '<img class="mascot" src="assets/yangtao-cat.png" alt="杨桃猫">'
    noscript = "".join("<li>" + esc(item["label"]) + "：" + esc(item["value"]) + "</li>" for item in doc["kpis"])
    kpis = "".join(
        '<article class="kpi" data-kpi="' + esc(item["key"]) + '" data-value="' + esc(item["value"]) + '"><b>'
        + esc(item["value"]) + "</b><span>" + esc(item["label"]) + "</span><small>" + esc(item["note"]) + "</small></article>"
        for item in doc["kpis"]
    )
    stance_posts = _bars(charts["stances"]["posts"], "label", "count", mode="stance", kind="post")
    stance_comments = _bars(charts["stances"]["comments"], "label", "count", mode="stance", kind="comment", alt=True)
    theme_bars = _bars(
        [{"label": item["label"], "count": item["posts"]} for item in charts["themes"]],
        "label", "count", mode="theme",
    )
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>""" + esc(doc["title"]) + """</title><style>""" + TEMPLATE_STYLE + """</style></head><body>
<a class="skip" href="#evidence">跳到证据</a><main>
<header class="mast"><""" + "div" + ">" + cat + """</div><div>
<p class="en">""" + esc(doc["eyebrow"]) + """</p><h1>""" + esc(doc["title"]) + """</h1>
<p class="question">""" + esc(doc["question"]) + """</p>
<div class="meta"><span>""" + esc(doc["mode_label"]) + """</span><span>""" + esc(doc.get("sample_window") or doc["window_label"]) + """</span><span>整理于 """ + esc(doc["generated"]) + """</span></div>
</div></header>
<nav aria-label="报告章节"><ul class="nav">
<li><a href="#read">结论</a></li><li><a href="#discourse">话语</a></li><li><a href="#words">用词</a></li>
<li><a href="#heat">热度</a></li><li><a href="#coverage">覆盖</a></li><li><a href="#tasks">任务</a></li>
<li><a href="#evidence">证据</a></li><li><a href="#method">方法</a></li>
</ul></nav>
<div class="hero" id="read"><div><p class="lead">""" + esc(doc["lead"]) + """</p><p class="muted">""" + esc(doc["lead_note"]) + """</p></div>
<div class="side"><div class="inner"><b>先看限制</b><ul>""" + hero_limits + """</ul><p class="muted">其余边界在文末。</p></div></div></div>
<div class="kpis">""" + kpis + """</div>
<section id="findings"><div class="section-kicker"><span class="idx">01</span><h2>可以带着走的阅读</h2></div>
<p class="muted">每条都挂着编码依据和 Reddit 链接。旁边的反例说明它不能被说成全部。</p>
<div class="findings">""" + findings + """</div></section>
<section id="discourse"><div class="section-kicker"><span class="idx">02</span><h2>话语从哪里来</h2></div>
<p class="muted">主题沿用人工标签。立场是言语行为，帖子和评论分开数，因为发帖多半在提问，立场差异主要在回复里。点一条会筛到下方证据。</p>
<div class="split"><div class="panel"><h3>审核帖的主题</h3>""" + theme_bars + """</div>
<div class="panel"><h3>帖子怎么开口</h3>""" + stance_posts + """<h3>引用评论在做什么</h3>""" + stance_comments + """</div></div>
<div class="panel"><h3>社区 × 主题</h3><p class="muted">格子里是审核帖数量。0 是这批材料里没有，不是市场空白。</p>""" + _matrix(charts["matrix"]) + """</div></section>
<section id="words"><div class="section-kicker"><span class="idx">03</span><h2>他们反复用到的词</h2></div>
<p class="muted">""" + esc(doc["word_rules"]) + """</p>
<div class="words"><div class="panel"><h3>出现次数</h3>""" + _word_list(charts["words"]["terms"]) + """<p class="muted">共 """ + str(charts["words"]["total_tokens"]) + """ 个计入词，""" + str(charts["words"]["unique_terms"]) + """ 个不同词。列表只显示至少出现 2 次的前 24 个。</p></div>
<div>""" + _cloud_svg(charts["words"]["terms"]) + """</div></div></section>
<section id="heat"><div class="section-kicker"><span class="idx">04</span><h2>讨论热度</h2></div>
<p class="muted">横轴是归档 score，纵轴是归档 num_comments，圆面积是可读评论数。悬停或键盘聚焦可看标题。点开会跳到对应证据，数字不代表影响范围。</p>
<div class="legend">""" + _legend(charts["bubbles"]) + """</div>
""" + _bubble_svg(charts["bubbles"]) + """</section>
<section id="coverage"><div class="section-kicker"><span class="idx">05</span><h2>社区、时间和来源</h2></div>
""" + _coverage(doc) + """<p class="muted">来源：""" + esc("；".join(doc["sources"])) + """。引用评论中的自荐披露 """ + str(doc["commercial_comments"]) + """ 条，和帖子上的利益相关标记分开计。</p></section>
<section id="tasks"><div class="section-kicker"><span class="idx">06</span><h2>任务、阻力和采用条件</h2></div>
<p class="muted">每一行都是研究假设，用来决定下一次该验证什么，不是已经发生的需求规模。</p>
<div class="tasks">""" + tasks + """</div></section>
<section id="evidence" tabindex="-1"><div class="section-kicker"><span class="idx">07</span><h2>回到原文</h2></div>
<p class="muted">可以按社区、主题、立场和关键词收窄。展开后是入库时保存的文本，不是评论树全文。</p>
<div class="controls"><input id="q" type="search" placeholder="搜索标题、原文、作者、主题" aria-label="搜索证据">
<select id="kind" aria-label="证据类型"><option value="">帖子和评论</option><option value="post">只看原帖</option><option value="comment">只看原评论</option></select>
<select id="theme" aria-label="主题">""" + _options(theme_names, "全部主题") + """</select>
<select id="stance" aria-label="立场">""" + _options(STANCES, "全部立场") + """</select>
<select id="sub" aria-label="社区">""" + _options(sub_names, "全部社区") + """</select>
<label><input id="commercial" type="checkbox"> 只看自荐或利益相关</label>
<button type="button" class="reset" id="reset">清除筛选</button></div>
<p id="shown" aria-live="polite">显示 """ + str(len(doc["rows"])) + """ / """ + str(len(doc["rows"])) + """ 条</p>
<div id="cards">""" + cards + """</div></section>
<section id="method"><div class="section-kicker"><span class="idx">08</span><h2>方法</h2></div>
<p>""" + esc(doc["coding_method"]) + """</p>
<p>""" + esc(doc["author_policy"]) + """</p>
<p class="muted">配色使用暖白、杨桃黄、植物绿和深墨绿。中文标题在已安装香萃刻宋时使用该字体，否则回退宋体；英文短标题在已安装 Mountains of Christmas 时使用，否则回退 Georgia。正文回退思源黑体、Noto 或系统中文黑体。本页不打包字体，也不把回退字体说成已经加载的品牌字库。杨桃猫只出现在页眉。</p>
<ul>""" + limitations + """</ul></section>
<footer>同目录文件：""" + companion_links + """。页面可离线打开，图表和筛选不请求外部脚本。</footer>
</main><noscript><p>没有脚本时，上方的数字、引用和证据卡仍然在。筛选和跳转会退回到浏览器自带的页内链接。</p><ul>""" + noscript + """</ul></noscript>
<script>""" + TEMPLATE_SCRIPT + """</script></body></html>"""


def _write_tables(out, doc):
    from research import write_csv
    fields = ["id", "kind", "post_id", "subreddit", "theme", "stance", "stance_evidence", "commercial", "score", "num_comments", "url", "created"]
    units = []
    for row in doc["rows"]:
        units.append({key: "" if row.get(key) is None else row.get(key) for key in fields})
    write_csv(out / "coded-units.csv", units, fields)
    words = [
        {"term": item["term"], "count": item["count"], "docs": item["docs"], "query_term": "yes" if item["query_term"] else ""}
        for item in doc["charts"]["words"]["terms"]
    ]
    write_csv(out / "word-frequencies.csv", words, ["term", "count", "docs", "query_term"])


def _copy_asset(out):
    target = out / "assets"
    target.mkdir(parents=True, exist_ok=True)
    if ASSET.exists():
        shutil.copyfile(ASSET, target / "yangtao-cat.png")


def emit(doc, out, companions):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    _copy_asset(out)
    (out / "insight.json").write_text(_json(doc) + "\n", encoding="utf-8")
    (out / "report.html").write_text(render_html(doc, companions), encoding="utf-8")
    _write_tables(out, doc)


def emit_research_report(payload, out):
    doc = document_from_research(payload)
    emit(doc, out, ["report.html", "insight.json", "data.json", "posts.csv", "comments.csv", "baseline.csv", "coded-units.csv", "word-frequencies.csv"])
    return doc


def main():
    parser = argparse.ArgumentParser(description="生成可离线打开的用户洞察报告")
    parser.add_argument("--source", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--coding")
    parser.add_argument("--narrative")
    parser.add_argument("--from-research", action="store_true")
    args = parser.parse_args()
    source = json.loads(Path(args.source).read_text(encoding="utf-8"))
    if args.from_research or ("comments" in source and "quotes" not in source and "meta" in source):
        emit_research_report(source, args.out)
        return
    coding = json.loads(Path(args.coding).read_text(encoding="utf-8")) if args.coding else {"units": []}
    narrative = json.loads(Path(args.narrative).read_text(encoding="utf-8")) if args.narrative else {}
    doc = document_from_curated(source, coding, narrative)
    companions = ["report.html", "insight.json", "evidence.json", "coding.json", "narrative.json", "coded-units.csv", "word-frequencies.csv", "posts.csv", "quotes.csv", "research-brief.md"]
    emit(doc, args.out, companions)


if __name__ == "__main__":
    main()
