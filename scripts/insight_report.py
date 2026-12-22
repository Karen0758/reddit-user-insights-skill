#!/usr/bin/env python3
"""Render a self-contained Yangtao-styled insight report from source data."""
import argparse
import json
import re
import shutil
from pathlib import Path

from insight_model import (
    STANCES,
    cloud_layout,
    community_color,
    document_from_curated,
    document_from_research,
    esc,
    layout_priority,
)

ROOT = Path(__file__).resolve().parent
ASSET = ROOT / "assets" / "yangtao-cat.png"
TEMPLATE_STYLE = r"""
:root{--paper:#FCFBF5;--yellow:#EFC103;--green:#547D39;--leaf:#BDD27E;--pulp:#FEFDB9;--ink:#263B2B;--outline:#80802D;--line:#dfe4d9;--muted:#526354;--card:#fff;--serif:"Iowan Old Style","Palatino Linotype","Georgia","Noto Serif","Liberation Serif","Songti SC","Hiragino Mincho ProN","Noto Serif CJK SC","Source Han Serif SC","STSong",serif;--sans:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei UI","Microsoft YaHei","Noto Sans CJK SC","Noto Sans",sans-serif;--num:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Helvetica Neue",Arial,"Noto Sans",sans-serif;--mono:ui-monospace,"SFMono-Regular",Menlo,Consolas,monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.75 var(--sans);letter-spacing:.015em;text-rendering:optimizeLegibility;overflow-wrap:break-word}
a{color:var(--green)}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--ink);outline-offset:3px}
.skip{position:absolute;left:12px;top:-48px;background:var(--ink);color:var(--paper);padding:8px 12px;z-index:5}
.skip:focus{top:12px}
main{max-width:1320px;margin:0 auto;padding:28px 28px 80px;min-width:0}
code,.mono{font-family:var(--mono);font-size:.9em;letter-spacing:0;font-weight:500}
.eyebrow{margin:0 0 8px;font-family:var(--sans);font-size:11px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--green);line-height:1.4}
.idx{font-family:var(--serif);font-variant-numeric:tabular-nums;font-feature-settings:"tnum" 1;font-weight:600;letter-spacing:.08em;color:#6d8a62;line-height:1}
h1,h2,h3,.judgment{font-family:var(--serif);font-weight:600;font-optical-sizing:auto;text-rendering:optimizeLegibility}
h1{font-size:clamp(28px,3vw,40px);line-height:1.24;letter-spacing:-.015em;margin:0 0 8px}
h2{font-size:26px;line-height:1.3;letter-spacing:-.01em;margin:0}
h3{font-size:17px;font-weight:600;line-height:1.38;letter-spacing:.01em;margin:0 0 8px}
p{margin:8px 0;max-width:68ch}
.mast{display:grid;grid-template-columns:86px minmax(0,1fr);gap:8px 20px;align-items:center;padding:18px 22px;border:1px solid #e4e2c8;border-radius:18px;background:linear-gradient(105deg,#fff6cc 0%,#fcfbf5 52%,#f4f7ec 100%)}
.mascot{width:84px;height:84px;object-fit:contain;mix-blend-mode:multiply}
.question{margin:0;max-width:68ch;color:var(--muted);font-size:15px;line-height:1.7;letter-spacing:.015em}
.mast-side{grid-column:1 / -1;display:flex;flex-direction:row;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.meta{display:flex;flex-wrap:wrap;gap:6px}
.meta span,.pill,.chip{display:inline-block;border:1px solid var(--line);background:#fff;border-radius:999px;padding:3px 10px;font-size:12px;letter-spacing:.01em;line-height:1.45}
.nav{display:flex;flex-wrap:wrap;gap:6px 12px;margin:0;padding:0;list-style:none}
.nav a{color:var(--ink);text-decoration:none;font-size:13px;letter-spacing:.01em}
.nav a:hover{color:var(--green)}
.scope,.caliber,.muted,blockquote footer,.source,footer{color:var(--muted);font-size:13px;line-height:1.6;letter-spacing:.01em}
.scope{margin:16px 2px 0;max-width:68ch}
section{margin:60px 0 0}
.section-kicker{display:flex;align-items:baseline;gap:10px;margin:0 0 8px}
.section-kicker .idx{font-size:13px;min-width:2.4ch}
.section-kicker + p,.section-kicker + .muted{margin-top:6px}
.judgment{font-size:clamp(20px,2vw,24px);line-height:1.45;letter-spacing:-.01em;margin:0 0 16px;max-width:68ch}
.decisions{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.card,.kpi,.panel{background:var(--card);border:1px solid var(--line);border-radius:16px}
.card,.panel{padding:18px 18px 16px}
.card p,.panel p,.decision p,.evidence p,.axis p{max-width:none}
.decision .idx{display:block;font-size:13px;margin-bottom:8px}
.decision h3{margin-bottom:6px}
.kpis{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;margin-top:14px}
.kpi{padding:14px 14px 12px}
.kpi b,.hbar b,.cellbtn,ol.ranks b,.matrix,.days-chart text,.plot text.tick{font-family:var(--num);font-variant-numeric:tabular-nums;font-feature-settings:"tnum" 1}
.kpi b{display:block;font-size:30px;font-weight:650;letter-spacing:-.03em;line-height:1.1}
.kpi span{display:block;margin-top:6px;font-size:13px;line-height:1.45;letter-spacing:.01em;color:var(--muted)}
.caliber{margin:10px 2px 0;max-width:68ch}
.cards-3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;align-items:stretch}
.cards-2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:stretch}
dl{margin:0}
dt{font-size:12px;color:var(--muted);margin-top:8px;letter-spacing:.04em}
dd{margin:0}
.links{margin-top:10px;font-size:13px;line-height:1.55}
.links a{margin-right:8px}
.kicker{font-size:12px;font-weight:600;letter-spacing:.08em;color:var(--green);margin:10px 0 0}
.sheet,.plain{width:100%;border-collapse:separate;border-spacing:0;background:#fff;border:1px solid var(--line);border-radius:16px;overflow:hidden}
.sheet th,.sheet td,.plain th,.plain td{padding:11px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top;font-size:14px;line-height:1.55}
.sheet tr:last-child td,.plain tr:last-child td{border-bottom:0}
.sheet th,.plain th{font-size:12px;color:var(--muted);font-weight:650;background:#f7f6ef;letter-spacing:.04em}
.sheet button{font:inherit;color:inherit;background:transparent;border:0;padding:0;text-align:left;cursor:pointer}
.sheet button:hover{color:var(--green)}
.plain td:nth-child(n+2),.plain th:nth-child(n+2){font-family:var(--num);font-variant-numeric:tabular-nums;font-feature-settings:"tnum" 1}
.tag{display:inline-block;border-radius:999px;padding:1px 8px;font-size:12px;background:#f4f1de}
@media(min-width:800px){
  .tag,.sheet td:nth-child(2),.sheet td:nth-child(3),.sheet th:nth-child(2),.sheet th:nth-child(3){white-space:nowrap}
}
.spec-narrow,.map-narrow{display:none}
.spectrum,.relation{margin:0 0 16px}
.axis{margin:0 0 22px}
.axis-top{display:flex;justify-content:space-between;gap:12px;font-size:15px;font-weight:600;letter-spacing:.01em}
.axis-track{position:relative;height:2px;margin:10px 0 8px;background:#d5d8c8}
.axis-track i{position:absolute;top:-5px;width:12px;height:12px;border-radius:50%;background:#547D39}
.slim p{margin:4px 0}
.map-line{fill:none}
.map-node.dim{opacity:.38}
.hot-list{display:none;margin:8px 0 0;padding-left:18px;font-size:13px;line-height:1.6;color:var(--muted)}
.days-chart{margin-top:12px}
.plot{position:relative}
.plot-narrow{display:none}
.quad-tip{position:absolute;z-index:3;max-width:280px;padding:10px 12px;background:#263B2B;color:#FCFBF5;border-radius:12px;font-size:13px;line-height:1.55;letter-spacing:.01em;pointer-events:none;white-space:pre-line}
.plot a:focus{outline:none}
.plot a:focus circle{stroke:#263B2B;stroke-width:2.5}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:stretch}
.hbar{font:inherit;color:inherit;background:transparent;border:0;text-align:left;width:100%;display:grid;grid-template-columns:minmax(120px,1.2fr) 1fr auto;gap:10px;align-items:center;padding:6px 2px;cursor:pointer}
.hbar:hover{background:#f7f6ef}
.track{height:8px;background:#eef0e6;border-radius:99px}
.track i{display:block;height:100%;background:var(--green);border-radius:99px}
.track.alt i{background:var(--outline)}
.hbar b{letter-spacing:-.02em}
.matrix{width:100%;border-collapse:collapse;font-size:14px;table-layout:fixed}
.matrix th,.matrix td{border-bottom:1px solid var(--line);padding:0;text-align:center}
.matrix th{overflow-wrap:anywhere;padding:6px 2px;font-size:12px;line-height:1.35}
.matrix th:first-child,.matrix td:first-child{text-align:left;font-family:var(--sans);letter-spacing:.01em}
.cellbtn{font:inherit;color:inherit;background:transparent;border:0;width:100%;padding:10px 8px;cursor:pointer}
.cellbtn:hover{background:#f7f6ef}
.days{display:flex;flex-wrap:wrap;gap:6px;margin-top:auto;padding-top:12px}
.days .chip b{font-weight:650}
.words{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:stretch}
ol.ranks{margin:0;padding:0;list-style:none;columns:2;column-gap:28px}
ol.ranks li{display:grid;grid-template-columns:1fr auto;gap:8px;padding:6px 0;border-bottom:1px solid var(--line);break-inside:avoid;font-size:14px;line-height:1.5}
ol.ranks code{font-size:.92em}
.badge{font-size:11px;background:var(--pulp);border-radius:999px;padding:0 6px;letter-spacing:.04em}
svg{width:100%;height:auto;display:block}
svg text{fill:var(--ink);font-family:var(--sans);letter-spacing:.01em}
svg text.tick,svg text.num,svg tspan.num{font-family:var(--num);font-variant-numeric:tabular-nums;font-feature-settings:"tnum" 1;letter-spacing:-.02em}
.cloud{background:#fff;border:1px solid var(--line);border-radius:16px;min-height:280px}
.legend{display:flex;flex-wrap:wrap;gap:8px 14px;font-size:13px;margin:0 0 8px;line-height:1.5}
.swatch{width:9px;height:9px;display:inline-block;margin-right:5px;border-radius:99px;vertical-align:middle}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 8px}
input,select,button.reset{font:inherit;border:1px solid var(--outline);background:#fff;color:var(--ink);padding:8px 10px;border-radius:10px}
input{min-width:min(100%,220px);flex:1}
button.reset{cursor:pointer}
.evidence{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin:12px 0}
.evidence h3{font-size:17px;margin:10px 0 6px;overflow-wrap:anywhere}
.evidence h3 a{color:inherit;text-decoration:none;overflow-wrap:anywhere}
.evidence h3 a:hover{text-decoration:underline}
.body{white-space:pre-wrap;max-width:68ch}
details summary{cursor:pointer;color:var(--green)}
blockquote{margin:10px 0;padding:2px 0 2px 12px;border-left:3px solid var(--green)}
blockquote p{margin:0;max-width:68ch}
blockquote footer{margin-top:6px}
.flag{background:#f6e2c2;border-radius:999px;padding:1px 8px;font-size:12px}
footer{margin-top:28px}
[hidden]{display:none !important}
@media(max-width:980px){
  .mast,.decisions,.cards-3,.cards-2,.pair,.words,.kpis{grid-template-columns:1fr 1fr}
  .mast{grid-template-columns:72px 1fr}
  h2{font-size:24px}
}
@media(max-width:700px){
  main{padding:16px 14px 48px}
  .decisions,.cards-3,.cards-2,.pair,.words,.kpis{grid-template-columns:1fr}
  .plot-wide,.spec-wide,.map-wide,.callout{display:none}
  .plot-narrow,.spec-narrow,.map-narrow,.hot-list{display:block}
  .kpis{grid-template-columns:1fr 1fr}
  .mascot{width:64px;height:64px}
  section{margin-top:48px}
  h1{font-size:28px}
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

TEMPLATE_SCRIPT = r"""
const cards=[...document.querySelectorAll('[data-evidence]')];
const $=id=>document.getElementById(id);
function wantedProblem(card){
  const want=$('problem')?$('problem').value:'';
  if(!want) return true;
  return (card.dataset.problems||'').split(/\s+/).includes(want);
}
function wantedSolution(card){
  const want=$('solution')?$('solution').value:'';
  if(!want) return true;
  return (card.dataset.solutions||'').split(/\s+/).includes(want);
}
function apply(){
  const query=($('q').value||'').trim().toLowerCase();
  let n=0;
  cards.forEach(card=>{
    const ok=(!$('theme').value||card.dataset.theme===$('theme').value)
      &&(!$('stance').value||card.dataset.stance===$('stance').value)
      &&(!$('kind').value||card.dataset.kind===$('kind').value)
      &&(!$('sub').value||card.dataset.sub===$('sub').value)
      &&wantedProblem(card)
      &&wantedSolution(card)
      &&(!$('commercial').checked||card.dataset.commercial==='1')
      &&(!query||(card.dataset.search||'').includes(query));
    card.hidden=!ok;
    if(ok)n++;
  });
  $('shown').textContent='显示 '+n+' / '+cards.length+' 条';
}
['q','theme','stance','kind','sub','commercial','problem','solution'].forEach(id=>{
  const node=$(id); if(!node) return;
  node.addEventListener('input',apply);
  node.addEventListener('change',apply);
});
document.querySelectorAll('[data-filter-theme],[data-filter-stance],[data-filter-sub],[data-filter-problem],[data-filter-solution]').forEach(node=>{
  node.addEventListener('click',()=>{
    if(node.dataset.filterTheme){$('theme').value=node.dataset.filterTheme}
    if(node.dataset.filterStance){$('stance').value=node.dataset.filterStance}
    if(node.dataset.filterKind){$('kind').value=node.dataset.filterKind}
    if(node.dataset.filterSub){$('sub').value=node.dataset.filterSub}
    if(node.dataset.filterProblem && $('problem')){$('problem').value=node.dataset.filterProblem; if($('solution')) $('solution').value=''}
    if(node.dataset.filterSolution && $('solution')){$('solution').value=node.dataset.filterSolution; if($('problem')) $('problem').value=''}
    apply();
    const box=$('evidence');
    if(box){box.focus()}
  });
});
if($('reset')) $('reset').addEventListener('click',()=>{
  $('q').value='';$('theme').value='';$('stance').value='';$('kind').value='';$('sub').value='';
  if($('problem')) $('problem').value='';
  if($('solution')) $('solution').value='';
  $('commercial').checked=false;
  apply();
});
document.querySelectorAll('a[href^="#post-"],a[href^="#comment-"]').forEach(link=>{
  link.addEventListener('click',()=>{
    $('q').value='';$('theme').value='';$('stance').value='';$('kind').value='';$('sub').value='';
    if($('problem')) $('problem').value='';
    if($('solution')) $('solution').value='';
    $('commercial').checked=false;
    apply();
  });
});
function paintMap(problem, solution){
  const active=problem||solution;
  document.querySelectorAll('.map-line').forEach(line=>{
    const hit=(problem&&line.dataset.problem===problem)||(solution&&line.dataset.solution===solution);
    line.setAttribute('stroke', hit?'#547D39':(active?'#E4E6D8':'#BDD27E'));
    line.setAttribute('stroke-width', hit?'2.6':'1.5');
  });
  document.querySelectorAll('.map-node').forEach(node=>{
    const links=(node.dataset.links||'').split(/\s+/).filter(Boolean);
    const hit=(problem&&(node.dataset.filterProblem===problem||links.includes(problem)))||(solution&&(node.dataset.filterSolution===solution||links.includes(solution)));
    node.classList.toggle('dim', !!active&&!hit);
  });
}
document.querySelectorAll('.map-node').forEach(node=>{
  const enter=()=>paintMap(node.dataset.filterProblem||'', node.dataset.filterSolution||'');
  node.addEventListener('pointerenter', enter);
  node.addEventListener('focus', enter);
  node.addEventListener('pointerleave', ()=>paintMap('',''));
  node.addEventListener('blur', ()=>paintMap('',''));
});
const plot=document.querySelector('.plot'), tip=document.getElementById('quad-tip');
if(plot&&tip){
  document.querySelectorAll('.plot [data-filter-problem]').forEach(node=>{
    const show=()=>{
      tip.hidden=false;
      tip.textContent=node.getAttribute('data-tip')||'';
      const host=plot.getBoundingClientRect(), rect=node.getBoundingClientRect();
      let left=rect.right-host.left+10, top=rect.top-host.top-8;
      if(left+240>host.width) left=Math.max(8, rect.left-host.left-248);
      if(top+110>host.height) top=Math.max(8, host.height-120);
      tip.style.left=left+'px'; tip.style.top=top+'px';
    };
    node.addEventListener('pointerenter', show);
    node.addEventListener('focus', show);
    node.addEventListener('pointerleave', ()=>{tip.hidden=true});
    node.addEventListener('blur', ()=>{tip.hidden=true});
  });
}
apply();
"""

TECH_RE = re.compile(r"(r/[A-Za-z0-9_]+|\b[a-z]+[A-Z][A-Za-z0-9]*\b)")


def mark_tech(value):
    return TECH_RE.sub(r"<code>\1</code>", esc(value))


def _ord(index):
    return str(index).zfill(2)


def _json(data):
    return json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")


def _options(values, label):
    parts = ['<option value="">' + esc(label) + "</option>"]
    for value in values:
        parts.append('<option value="' + esc(value) + '">' + esc(value) + "</option>")
    return "".join(parts)


def _bars(items, label_key, count_key, mode=None, kind="", alt=False):
    items = [item for item in items if item[count_key]]
    counts = [item[count_key] for item in items] or [1]
    maximum = max(counts) or 1
    rows = []
    for item in items:
        width = 0 if not item[count_key] else max(4, round(item[count_key] / maximum * 100))
        label = esc(item[label_key])
        bar = "<span>" + label + "</span>" + '<span class="track' + (" alt" if alt else "") + '"><i style="width:' + str(width) + '%"></i></span><b>' + str(item[count_key]) + "</b>"
        count_attr = ' data-count="' + str(item[count_key]) + '"'
        if mode == "theme":
            opener = '<button type="button" class="hbar"' + count_attr + ' data-filter-theme="' + label + '">'
        elif mode == "stance":
            opener = '<button type="button" class="hbar"' + count_attr + ' data-filter-stance="' + label + '" data-filter-kind="' + esc(kind) + '">'
        elif mode == "sub":
            opener = '<button type="button" class="hbar"' + count_attr + ' data-filter-sub="' + label + '" data-filter-kind="post">'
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
    placed = cloud_layout([term for term in terms if term["count"] >= 2][:14], limit=14, width=640, height=300)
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
    return '<svg class="cloud" viewBox="0 0 640 300" role="img" aria-label="高频词位置图，具体次数见旁边的列表">' + "".join(nodes) + "</svg>"


def _bubble_svg(bubbles, labels=None):
    labels = labels or {}
    if not bubbles:
        return "<p>没有帖子互动数据。</p>"
    width, height = 720, 500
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
        return height - 72 - (value - ymin) / span * (height - 150)

    def radius(value):
        span = (umax - umin) or 1
        return 8 + (value - umin) / span * 18

    colors = {}
    for index, name in enumerate(sorted({b["subreddit"] for b in bubbles})):
        colors[name] = community_color(name, index)
    circles = []
    placed = []
    ranked = sorted(bubbles, key=lambda item: (-(item["num_comments"] or 0), item["id"]))
    hot_ids = {item["id"] for item in ranked[:3]}
    hot_notes = []
    for bubble in sorted(bubbles, key=lambda item: item["num_comments"] or 0):
        value = bubble["usable_comments"] if isinstance(bubble["usable_comments"], (int, float)) else (bubble["num_comments"] or 0)
        cx, cy, rad = round(sx(bubble["score"] or 0), 1), round(sy(bubble["num_comments"] or 0), 1), round(radius(value), 1)
        tip = bubble["title"] + " · r/" + bubble["subreddit"] + " · score " + str(bubble["score"]) + " · 归档评论 " + str(bubble["num_comments"])
        if bubble["usable_comments"] is not None:
            tip += " · 可读评论 " + str(bubble["usable_comments"])
        if bubble["commercial"]:
            tip += " · 含自荐或利益相关"
        circles.append(
            '<a href="#' + esc(bubble["id"]) + '"><circle cx="' + str(cx) + '" cy="' + str(cy) + '" r="' + str(rad) + '" fill="' + colors[bubble["subreddit"]] + '" fill-opacity="0.88" stroke="#263B2B" stroke-width="1">'
            + "<title>" + esc(tip) + "</title></circle></a>"
        )
        if bubble["id"] in hot_ids:
            caption = labels.get(bubble["post_id"]) or _callout(bubble.get("note") or bubble["title"])
            tw = max(36, len(caption) * 13)
            candidates = [
                (cx - rad - 12 - tw, cy + 4),
                (cx + rad + 12, cy + 4),
                (cx - tw / 2, cy + rad + 18),
                (cx - tw / 2, cy - rad - 8),
            ]
            chosen = None
            for lx, ly in candidates:
                box = (lx, ly - 14, lx + tw, ly + 4)
                dot = (cx - rad - 4, cy - rad - 4, cx + rad + 4, cy + rad + 4)
                if box[0] < 78 or box[2] > width - 12 or box[1] < 18 or box[3] > height - 56:
                    continue
                blocked = [dot] + placed
                if any(not (box[2] < other[0] - 2 or other[2] < box[0] - 2 or box[3] < other[1] - 2 or other[3] < box[1] - 2) for other in blocked):
                    continue
                chosen = (lx, ly, box)
                break
            if chosen:
                placed.append(chosen[2])
                end_x = chosen[0] + (tw if chosen[0] < cx else 0)
                circles.append('<line class="callout" x1="' + str(cx) + '" y1="' + str(cy) + '" x2="' + str(round(end_x, 1)) + '" y2="' + str(round(chosen[1] - 4, 1)) + '" stroke="#80802D" stroke-width="1"/>')
                circles.append('<text class="callout" x="' + str(round(chosen[0], 1)) + '" y="' + str(round(chosen[1], 1)) + '" font-size="13" fill="#263B2B">' + esc(caption) + "</text>")
            hot_notes.append(caption + " · " + str(bubble["num_comments"]) + " 条归档评论")
    axis = (
        '<line x1="70" y1="' + str(height - 46) + '" x2="' + str(width - 24) + '" y2="' + str(height - 46) + '" stroke="#80802D"/>'
        + '<line x1="70" y1="28" x2="70" y2="' + str(height - 46) + '" stroke="#80802D"/>'
        + '<text x="' + str(width - 150) + '" y="' + str(height - 22) + '" font-size="13">归档 score</text>'
        + '<text x="16" y="24" font-size="13">评论数</text>'
    )
    hot = '<ol class="hot-list">' + "".join("<li>" + esc(note) + "</li>" for note in hot_notes) + "</ol>"
    return '<svg viewBox="0 0 ' + str(width) + " " + str(height) + '" role="img" aria-label="每条审核帖的归档 score 与归档评论数，圆面积对应可读评论数。讨论最多的三帖有引导标注。">' + axis + "".join(circles) + "</svg>" + hot


def _legend(bubbles):
    names = []
    for bubble in bubbles:
        if bubble["subreddit"] not in names:
            names.append(bubble["subreddit"])
    return "".join(
        '<span><i class="swatch" style="background:' + community_color(name, index) + '"></i><code>r/' + esc(name) + "</code></span>"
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
    meta = ["<code>r/" + esc(row["subreddit"]) + "</code>"]
    if row.get("created"):
        meta.append(esc(row["created"] + (" UTC" if row["kind"] == "comment" else "")))
    if row.get("score") is not None:
        meta.append("score " + str(row["score"]))
    if row.get("num_comments") is not None:
        meta.append("归档评论 " + str(row["num_comments"]))
    if row.get("usable_comments") is not None:
        meta.append("可读评论 " + str(row["usable_comments"]))
    note = "<p>" + mark_tech(row["note"]) + "</p>" if row.get("note") else ""
    commercial = '<p class="muted">披露原文：' + esc(row["commercial"]) + "</p>" if row.get("commercial") else ""
    post_link = ''
    if row.get("post_url") and row["post_url"] != row["url"]:
        post_link = ' · <a href="' + esc(row["post_url"]) + '" target="_blank" rel="noopener">所在帖</a>'
    return (
        '<article class="evidence" id="' + esc(row["id"]) + '" data-evidence data-kind="' + esc(row["kind"])
        + '" data-theme="' + esc(row["theme"]) + '" data-stance="' + esc(row["stance"]) + '" data-sub="' + esc(row["subreddit"])
        + '" data-commercial="' + ("1" if row.get("commercial") else "0") + '" data-problems="' + esc(" ".join(row.get("problem_ids") or [])) + '" data-solutions="' + esc(" ".join(row.get("solution_ids") or [])) + '" data-search="' + esc(search) + '">'
        + '<div class="meta">' + "".join(bits) + "</div>"
        + "<h3><a href=\"" + esc(row["url"]) + '" target="_blank" rel="noopener">' + esc(title) + "</a></h3>"
        + '<p class="muted">' + " · ".join(meta) + "</p>" + note + commercial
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
    counter = '<div class="counter"><b>反例或限制。</b> ' + mark_tech(item["counter"]) + "</div>" if item.get("counter") else ""
    return (
        '<article class="finding"><div class="section-kicker"><span class="idx">' + esc(item["id"]) + "</span><h3>" + esc(item["title"]) + "</h3></div>"
        + '<p class="claim">' + mark_tech(item["claim"]) + "</p>" + counter + '<div class="quotes">' + "".join(quotes) + "</div></article>"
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
            "<tr><td><code>r/" + esc(item.get("name")) + "</code></td><td>" + esc(item.get("posts")) + "</td><td>" + esc(item.get("from")) + "</td><td>" + esc(item.get("to")) + "</td></tr>"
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


def _ev_links(evidence):
    return "".join(
        '<a href="' + esc(item["url"]) + '" target="_blank" rel="noopener">' + esc(item["label"]) + "</a> "
        for item in evidence[:4]
    )


def _head(index, title):
    return '<div class="section-kicker"><span class="idx">' + esc(_ord(index)) + "</span><h2>" + esc(title) + "</h2></div>"


def _priority_svg(problems, median, compact):
    layout = layout_priority(problems, median, compact=compact)
    colors = {"高频可解": "#547D39", "高频难解": "#80802D", "低频高危": "#EFC103", "低频难解": "#263B2B"}
    x0, y0, x1, y1 = layout["x0"], layout["y0"], layout["x1"], layout["y1"]
    cx, my = layout["center_x"], layout["median_y"]
    parts = [
        '<line x1="' + str(round(cx, 1)) + '" y1="' + str(y0) + '" x2="' + str(round(cx, 1)) + '" y2="' + str(y1) + '" stroke="#80802D" stroke-width="1" stroke-dasharray="3 6"/>',
        '<line x1="' + str(x0) + '" y1="' + str(round(my, 1)) + '" x2="' + str(x1) + '" y2="' + str(round(my, 1)) + '" stroke="#80802D" stroke-width="1" stroke-dasharray="3 6"/>',
        '<text x="' + str(round(cx, 1)) + '" y="16" text-anchor="middle" font-size="12" fill="#526354">提及帖数</text>',
        '<text x="' + str(round((x0 + cx) / 2, 1)) + '" y="' + str(layout["height"] - 16) + '" text-anchor="middle" font-size="13" fill="#526354">难解</text>',
        '<text x="' + str(round((cx + x1) / 2, 1)) + '" y="' + str(layout["height"] - 16) + '" text-anchor="middle" font-size="13" fill="#526354">可解</text>',
    ]
    for count, tick_y in layout["ticks"]:
        parts.append('<text class="tick" x="' + str(round(cx - 8, 1)) + '" y="' + str(round(tick_y + 4, 1)) + '" text-anchor="end" font-size="11" fill="#80802D">' + str(count) + "</text>")
    for mark in layout["marks"]:
        lines = []
        for index, line in enumerate(mark["lines"]):
            lines.append('<tspan x="' + str(round(mark["x"], 1)) + '" dy="' + ("0" if index == 0 else str(mark["size"] + 2)) + '">' + esc(line) + "</tspan>")
        parts.append('<text x="' + str(round(mark["x"], 1)) + '" y="' + str(round(mark["y"], 1)) + '" text-anchor="' + mark["anchor"] + '" font-size="' + str(mark["size"]) + '" fill="#80802D" fill-opacity="0.55">' + "".join(lines) + "</text>")
    for point in layout["points"]:
        tip = point["title"] + "\n" + str(point["posts"]) + " 帖 · " + str(point["comments"]) + " 条引用\n严重性" + point["severity"] + " · " + point["mechanism"] + "\n" + point["quadrant"] + " · " + point["priority"] + "\n" + point["impact"]
        parts.append(
            '<a href="#evidence" data-filter-problem="' + esc(point["id"]) + '" data-tip="' + esc(tip) + '" tabindex="0" aria-label="' + esc(point["title"] + "，" + str(point["posts"]) + "帖") + '">'
            + '<circle cx="' + str(point["x"]) + '" cy="' + str(point["y"]) + '" r="' + str(point["r"]) + '" fill="' + colors.get(point["quadrant"], "#547D39") + '" stroke="#263B2B" stroke-width="1.2"/>'
            + "</a>"
            + '<text x="' + str(point["label_x"]) + '" y="' + str(point["label_y"]) + '" font-size="' + str(layout["font"]) + '" fill="#263B2B">' + esc(point["caption"]) + "</text>"
        )
    klass = "plot-narrow" if compact else "plot-wide"
    return '<svg class="' + klass + '" viewBox="0 0 ' + str(layout["width"]) + " " + str(layout["height"]) + '" role="img" aria-label="优先级坐标。横轴分开难解和可解，纵轴是审核帖数，虚线是中位数。">' + "".join(parts) + "</svg>"


def _spectrum_svg(stages, segments, compact=False):
    if not stages:
        return ""
    width, height = (360, 460) if compact else (960, 156)
    count = len(stages)
    if compact:
        xs = [36] * count
        ys = [36 + index * ((height - 72) / max(count - 1, 1)) for index in range(count)]
    else:
        ys = [78] * count
        xs = [70 + index * ((width - 140) / max(count - 1, 1)) for index in range(count)]
    by_stage = {}
    for segment in segments:
        by_stage.setdefault(segment.get("stage") or "", []).append(segment["name"])
    parts = []
    if compact:
        parts.append('<line x1="36" y1="' + str(ys[0]) + '" x2="36" y2="' + str(ys[-1]) + '" stroke="#80802D" stroke-width="1.4"/>')
    else:
        parts.append('<line x1="' + str(xs[0]) + '" y1="78" x2="' + str(xs[-1]) + '" y2="78" stroke="#80802D" stroke-width="1.4"/>')
    for index, stage in enumerate(stages):
        x, y = xs[index], ys[index]
        names = by_stage.get(stage["id"], [])
        parts.append('<circle cx="' + str(round(x, 1)) + '" cy="' + str(round(y, 1)) + '" r="7" fill="' + ("#EFC103" if names else "#FCFBF5") + '" stroke="#547D39" stroke-width="2"/>')
        if compact:
            parts.append('<text x="56" y="' + str(round(y - 6, 1)) + '" font-size="15" font-weight="600" fill="#263B2B">' + esc(stage["name"]) + "</text>")
            parts.append('<text x="56" y="' + str(round(y + 14, 1)) + '" font-size="12" fill="#526354">' + esc(stage.get("tasks") or "") + "</text>")
            if names:
                parts.append('<text x="56" y="' + str(round(y + 32, 1)) + '" font-size="12" fill="#547D39">' + esc("、".join(names)) + "</text>")
        else:
            if names:
                parts.append('<text x="' + str(round(x, 1)) + '" y="28" text-anchor="middle" font-size="13" fill="#547D39">' + esc("、".join(names)) + "</text>")
            parts.append('<text x="' + str(round(x, 1)) + '" y="62" text-anchor="middle" font-size="16" font-weight="600" fill="#263B2B">' + esc(stage["name"]) + "</text>")
            parts.append('<text x="' + str(round(x, 1)) + '" y="112" text-anchor="middle" font-size="12" fill="#526354">' + esc(stage.get("tasks") or "") + "</text>")
    klass = "spec-narrow" if compact else "spec-wide"
    return '<svg class="' + klass + '" viewBox="0 0 ' + str(width) + " " + str(height) + '" role="img" aria-label="任务放手梯度，从完全放手到明确红线">' + "".join(parts) + "</svg>"


def _map_svg(problems, solutions, compact=False):
    if not problems or not solutions:
        return ""
    width, height = (400, 640) if compact else (960, 390)
    rows = max(len(problems), len(solutions))
    top, gap = 12, (height - 24) / rows
    left_w = 168 if compact else 300
    right_x = 232 if compact else 640
    right_w = 156 if compact else 300
    left_edge = left_w + 8
    max_posts = max(item["posts"] for item in problems) or 1
    parts = []
    centers_l = []
    centers_r = []
    for index, item in enumerate(problems):
        y = top + index * gap
        cy = y + gap / 2
        centers_l.append(cy)
        bar = max(8, int(118 * item["posts"] / max_posts)) if not compact else max(6, int(70 * item["posts"] / max_posts))
        label = item.get("short") or item["title"]
        parts.append(
            '<a class="map-node" href="#evidence" data-filter-problem="' + esc(item["id"]) + '" data-links="' + esc(" ".join(sol["id"] for sol in solutions if item["id"] in sol["problem_ids"])) + '" data-tip="' + esc(item["impact"]) + '" tabindex="0">'
            + '<rect x="8" y="' + str(round(y + 8, 1)) + '" width="' + str(left_w) + '" height="' + str(round(gap - 16, 1)) + '" fill="#FCFBF5" fill-opacity="0.01"/>'
            + '<text x="12" y="' + str(round(cy - 6, 1)) + '" font-size="14" font-weight="600" fill="#263B2B">' + esc(label) + "</text>"
            + '<rect x="12" y="' + str(round(cy + 4, 1)) + '" width="' + str(bar) + '" height="5" fill="#547D39"/>'
            + '<text x="' + str(16 + bar) + '" y="' + str(round(cy + 10, 1)) + '" font-size="11" fill="#526354"><tspan class="num">' + str(item["posts"]) + "</tspan> 帖 · " + esc(item["mechanism"]) + "</text></a>"
        )
    for index, item in enumerate(solutions):
        y = top + index * gap
        cy = y + gap / 2
        centers_r.append((item, cy))
        parts.append(
            '<a class="map-node" href="#evidence" data-filter-solution="' + esc(item["id"]) + '" data-links="' + esc(" ".join(item["problem_ids"])) + '" data-tip="' + esc(item["mechanism"]) + '" tabindex="0">'
            + '<text x="' + str(right_x) + '" y="' + str(round(cy + 4, 1)) + '" font-size="14" font-weight="600" fill="#263B2B">' + esc(item.get("short") or item["title"]) + "</text></a>"
        )
    lines = []
    lookup = {item["id"]: centers_l[index] for index, item in enumerate(problems)}
    for item, cy in centers_r:
        for problem_id in item["problem_ids"]:
            if problem_id not in lookup:
                continue
            y_left = lookup[problem_id]
            bend = 36 + abs(y_left - cy) * 0.15
            path = 'M ' + str(left_edge) + ' ' + str(round(y_left, 1)) + ' C ' + str(left_edge + bend) + ' ' + str(round(y_left, 1)) + ', ' + str(right_x - bend) + ' ' + str(round(cy, 1)) + ', ' + str(right_x - 8) + ' ' + str(round(cy, 1))
            lines.append('<path class="map-line" data-problem="' + esc(problem_id) + '" data-solution="' + esc(item["id"]) + '" d="' + path + '" fill="none" stroke="#BDD27E" stroke-width="1.6"/>')
    klass = "map-narrow" if compact else "map-wide"
    return '<svg class="' + klass + '" viewBox="0 0 ' + str(width) + " " + str(height) + '" role="img" aria-label="问题与做法的对应关系">' + "".join(lines) + "".join(parts) + "</svg>"


def _day_svg(days):
    if not days:
        return ""
    width, height = 360, 128
    peak = max(day["posts"] for day in days) or 1
    gap = (width - 24) / len(days)
    bars = []
    for index, day in enumerate(days):
        bar_h = 8 + (day["posts"] / peak) * 72
        x = 16 + index * gap
        y = 96 - bar_h
        color = "#EFC103" if day["posts"] == peak else "#547D39"
        bars.append('<rect x="' + str(round(x, 1)) + '" y="' + str(round(y, 1)) + '" width="' + str(round(gap * 0.62, 1)) + '" height="' + str(round(bar_h, 1)) + '" fill="' + color + '"/>')
        bars.append('<text class="num" x="' + str(round(x + gap * 0.31, 1)) + '" y="112" text-anchor="middle" font-size="11" fill="#526354">' + esc(day["date"][5:]) + "</text>")
        bars.append('<text class="num" x="' + str(round(x + gap * 0.31, 1)) + '" y="' + str(round(y - 4, 1)) + '" text-anchor="middle" font-size="11" fill="#263B2B">' + str(day["posts"]) + "</text>")
    return '<svg class="days-chart" viewBox="0 0 ' + str(width) + " " + str(height) + '" role="img" aria-label="审核帖按日期的分布，最高的一天用杨桃黄标出">' + "".join(bars) + "</svg>"


def _tradeoff(item):
    if not item.get("left") or not item.get("right"):
        return '<article class="card"><h3>' + esc(item["title"]) + "</h3><p>" + mark_tech(item["observed"]) + "</p><p>" + mark_tech(item["inference"]) + "</p></article>"
    spot = {"left": "12%", "right": "82%", "both": "47%"}.get(item.get("lean") or "", "")
    mark = '<i style="left:' + spot + '"></i>' if spot else ""
    return (
        '<div class="axis"><div class="axis-top"><b>' + esc(item["left"]) + "</b><b>" + esc(item["right"]) + "</b></div>"
        + '<div class="axis-track">' + mark + "</div>"
        + '<p><span class="kicker">样本</span> ' + mark_tech(item["observed"]) + "</p>"
        + '<p><span class="kicker">推导</span> ' + mark_tech(item["inference"]) + "</p></div>"
    )


def _callout(text):
    text = (text or "").strip()
    for sep in ("；", "。", "，"):
        if sep in text:
            text = text.split(sep)[0]
            break
    return text[:16]


def _stance_options(charts):
    labels = []
    for group in (charts["stances"]["posts"], charts["stances"]["comments"]):
        for item in group:
            if item["count"] and item["label"] not in labels:
                labels.append(item["label"])
    return labels


def render_html(doc, companions):
    charts = doc["charts"]
    theme_names = [item["label"] for item in charts["themes"] if item["posts"] or item["comments"]]
    sub_names = [item["name"] for item in charts["communities"] if item["posts"]]
    stance_names = _stance_options(charts)
    problem_options = [(item["id"], item["title"]) for item in doc.get("problems") or []]
    kpis = "".join(
        '<article class="kpi" data-kpi="' + esc(item["key"]) + '" data-value="' + esc(item["value"]) + '" title="' + esc(item["note"]) + '"><b>'
        + esc(item["value"]) + "</b><span>" + esc(item["label"]) + "</span></article>"
        for item in doc["kpis"]
    )
    decisions = "".join(
        '<article class="card decision"><span class="idx">' + _ord(index) + "</span><h3>" + esc(item["title"]) + "</h3><p>" + mark_tech(item["claim"]) + "</p><p class=\"links\">" + _ev_links(item["evidence"][:2]) + "</p></article>"
        for index, item in enumerate(doc.get("decisions") or [], 1)
    )
    spectrum = ""
    if doc.get("delegation"):
        spectrum = '<div class="spectrum">' + _spectrum_svg(doc["delegation"], doc.get("segments") or [], False) + _spectrum_svg(doc["delegation"], doc.get("segments") or [], True) + "</div>"
    segments = "".join(
        '<article class="card slim"><h3>' + esc(item["name"]) + "</h3><p><b>卡点</b> " + mark_tech(item.get("stuck") or item.get("job") or "") + "</p><p><b>现状</b> " + mark_tech(item.get("now") or item.get("alternative") or "") + "</p></article>"
        for item in doc.get("segments") or []
    ) or '<p class="muted">这一节需要人工标出的用户和任务。候选底稿不推断身份。</p>'
    study_problems = doc.get("problems") or []
    study_solutions = doc.get("solutions") or []
    relation = ""
    if study_problems and study_solutions:
        relation = '<div class="relation">' + _map_svg(study_problems, study_solutions, False) + _map_svg(study_problems, study_solutions, True) + "</div>"
    quadrant = ""
    if study_problems:
        chart = '<div class="plot">' + _priority_svg(study_problems, doc.get("coverage_median") or 0, False) + _priority_svg(study_problems, doc.get("coverage_median") or 0, True) + '<div id="quad-tip" class="quad-tip" hidden></div></div>'
        quadrant = '<section id="quadrant">' + _head("4", "优先级") + chart + '<p class="caliber">纵轴是这个问题涉及的审核帖数，横虚线是中位数 ' + esc(doc.get("coverage_median")) + '。横轴分开难解和可解。点的大小是引用条数。严重性仍是用研判断。悬停或键盘聚焦可看机制，点击会筛到证据。</p></section>'
    notes = "".join(_tradeoff(item) for item in doc.get("commercial_notes") or [])
    commercial = notes or '<p class="muted">样本里没有足够的成本、部署或付费讨论时，这里留空。</p>'
    theme_bars = _bars([{"label": item["label"], "count": item["posts"]} for item in charts["themes"] if item["posts"]], "label", "count", mode="theme")
    comment_bars = _bars([item for item in charts["stances"]["comments"] if item["count"]], "label", "count", mode="stance", kind="comment", alt=True)
    post_asking = next((item["count"] for item in charts["stances"]["posts"] if item["label"] == "提问求证"), 0)
    post_total = sum(item["count"] for item in charts["stances"]["posts"])
    days = _day_svg(charts["days"])
    word_items = [term for term in charts["words"]["terms"] if term["count"] >= 2][:16]
    ranks = "".join(
        "<li><span>" + ("<code>" + esc(term["term"]) + "</code>" if term["query_term"] else esc(term["term"])) + (" <i class=\"badge\">检索词</i>" if term["query_term"] else "") + "</span><b>" + str(term["count"]) + "</b></li>"
        for term in word_items
    )
    cards = "".join(_evidence_card(row) for row in doc["rows"])
    limitations = "".join("<li>" + mark_tech(item) + "</li>" for item in doc["limitations"])
    companion_links = " · ".join('<a href="' + esc(name) + '">' + esc(name) + "</a>" for name in companions)
    problem_select = "".join('<option value="' + esc(pid) + '">' + esc(title) + "</option>" for pid, title in problem_options)
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>""" + esc(doc["title"]) + """</title><style>""" + TEMPLATE_STYLE + """</style></head><body>
<a class="skip" href="#evidence">跳到证据</a><main>
<header class="mast"><img class="mascot" src="assets/yangtao-cat.png" alt="杨桃猫"><div>
<p class="eyebrow">Field Notes · User Insights</p><h1>""" + esc(doc["title"]) + """</h1>
<p class="question">""" + mark_tech(doc["question"]) + """</p></div>
<div class="mast-side"><div class="meta"><span>""" + esc(doc["mode_label"]) + """</span><span>""" + esc(doc.get("sample_window") or doc["window_label"]) + """</span><span>""" + esc(doc["generated"]) + """</span></div>
<nav aria-label="报告章节"><ul class="nav"><li><a href="#summary">结论</a></li><li><a href="#segments">对象</a></li><li><a href="#problems">问题</a></li><li><a href="#quadrant">优先级</a></li><li><a href="#commercial">形态</a></li><li><a href="#discourse">分布</a></li><li><a href="#evidence">证据</a></li></ul></nav>
</div></header>
<p class="scope">""" + mark_tech(doc.get("scope_line") or doc.get("lead_note") or "") + """</p>
<section id="summary">""" + _head("1", "研究结论") + """
<p class="judgment">""" + mark_tech(doc["lead"]) + """</p>
<div class="decisions">""" + decisions + """</div>
<div class="kpis">""" + kpis + """</div>
<p class="caliber">""" + mark_tech(doc.get("lead_note") or "") + """</p>
</section>
<section id="segments">""" + _head("2", "服务对象与核心任务") + spectrum + """
<div class="cards-3">""" + segments + """</div></section>
<section id="problems">""" + _head("3", "问题与做法") + """
<p class="muted">条的长短是审核帖数。悬停看机制，点击筛证据。</p>
""" + (relation or '<p class="muted">没有成对的问题和做法。</p>') + """</section>
""" + quadrant + """
<section id="commercial">""" + _head("5", "产品形态与商业化") + """
<p class="muted">轴上的圆点只表示样本更常停在哪一侧，不是比例。</p>
""" + commercial + """</section>
<section id="discourse">""" + _head("6", "话语分布与互动") + """
<p class="muted">""" + str(post_total) + """ 条帖里 """ + str(post_asking) + """ 条以提问开口。下面只画有计数的评论立场。</p>
<div class="pair"><div class="panel"><h3>主题 · 审核帖</h3>""" + theme_bars + """</div>
<div class="panel"><h3>引用评论的言语行为</h3>""" + comment_bars + """</div></div>
<div class="pair" style="margin-top:12px"><div class="panel"><h3>社区 × 主题</h3><p class="muted">格子是审核帖数。</p>""" + _matrix(charts["matrix"]) + """<div class="days">""" + days + """</div></div>
<div class="panel"><h3>互动</h3><div class="legend">""" + _legend(charts["bubbles"]) + """</div><p class="muted">横轴归档 score，纵轴归档评论数，面积是可读评论数。</p>""" + _bubble_svg(charts["bubbles"], doc.get("heat_labels") or {}) + """</div></div>
</section>
<section id="words">""" + _head("7", "高频表达") + """
<p class="muted">英文按词切分，不合并单复数。<code>ai</code>、<code>agent</code>、<code>agents</code> 标成检索词。计入 """ + str(charts["words"]["total_tokens"]) + """ 词。</p>
<div class="words"><div class="panel"><ol class="ranks">""" + ranks + """</ol></div><div>""" + _cloud_svg(charts["words"]["terms"]) + """</div></div></section>
<section id="evidence" tabindex="-1">""" + _head("8", "证据") + """
<div class="controls"><input id="q" type="search" placeholder="搜索标题、原文、作者" aria-label="搜索证据">
<select id="kind" aria-label="证据类型"><option value="">帖子和评论</option><option value="post">原帖</option><option value="comment">原评论</option></select>
<select id="theme" aria-label="主题">""" + _options(theme_names, "全部主题") + """</select>
<select id="stance" aria-label="立场">""" + _options(stance_names, "全部立场") + """</select>
<select id="sub" aria-label="社区">""" + _options(sub_names, "全部社区") + """</select>
<select id="problem" aria-label="问题">""" + _options_pairs(problem_select) + """</select>
<select id="solution" aria-label="做法"><option value="">全部做法</option>""" + "".join('<option value="' + esc(item["id"]) + '">' + esc(item.get("short") or item["title"]) + "</option>" for item in study_solutions) + """</select>
<label><input id="commercial" type="checkbox"> 自荐或利益相关</label>
<button type="button" class="reset" id="reset">清除</button></div>
<p id="shown" aria-live="polite">显示 """ + str(len(doc["rows"])) + """ / """ + str(len(doc["rows"])) + """ 条</p>
<div id="cards">""" + cards + """</div></section>
<section id="method">""" + _head("9", "方法与边界") + """
<p>""" + mark_tech(doc["word_rules"]) + """</p>
<p>""" + mark_tech(doc["coding_method"]) + """</p>
<p>""" + mark_tech(doc["author_policy"]) + """</p>
<p class="muted">标题使用系统人文衬线：英文优先 Iowan Old Style、Palatino、Georgia，中文回退宋体与 Noto Serif CJK。正文使用系统无衬线。数字使用等宽数字。页面不请求外部脚本，也不附带自定义字体文件。</p>
<ul>""" + limitations + """</ul></section>
<footer>同目录文件：""" + companion_links + """</footer>
</main>
<script>""" + TEMPLATE_SCRIPT + """</script></body></html>"""


def _options_pairs(prebuilt):
    return '<option value="">全部问题</option>' + prebuilt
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
