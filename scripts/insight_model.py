"""Structured, source-backed report document. Counts are derived, not typed in."""
import html as html_lib
import math
import re
import statistics
from collections import Counter
from datetime import datetime, timezone

SCHEMA = "reddit-insight/2"
MECHANISMS = ["阻断上手", "静默失败", "迫使人工兜底", "直接弃用"]
SEVERITIES = ["高", "中", "低"]
SOLVABILITIES = ["可解", "难解"]
QUADRANTS = [
    ("高频可解", "P0 必做"),
    ("高频难解", "核心技术深水区"),
    ("低频高危", "信任与安全底线"),
    ("低频难解", "人工兜底或暂缓"),
]
STANCES = ["提问求证", "问题抱怨", "方案推荐", "条件性采用", "正面经验", "反证", "其他"]
QUERY_TERMS = {"ai", "agent", "agents"}
STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "you", "your", "are", "was", "were", "been",
    "have", "has", "had", "not", "but", "from", "they", "them", "their", "what", "when", "where",
    "which", "who", "why", "how", "can", "could", "would", "should", "will", "just", "about",
    "into", "over", "than", "then", "there", "here", "its", "it's", "our", "out", "all", "any",
    "some", "more", "most", "other", "only", "also", "very", "too", "dont", "doesnt", "didnt",
    "cant", "wont", "im", "ive", "id", "youre", "thats", "isnt", "arent", "wasnt", "werent",
    "because", "while", "before", "after", "again", "once", "still", "even", "much", "many",
    "such", "own", "same", "each", "every", "both", "few", "being", "does", "did", "doing",
    "done", "get", "got", "getting", "make", "made", "like", "really", "something", "anything",
    "everything", "nothing", "someone", "anyone", "everyone", "one", "two", "three", "per",
    "via", "using", "use", "used", "want", "need", "needs", "know", "think", "say", "said",
    "says", "see", "look", "looking", "way", "ways", "thing", "things", "lot", "bit", "etc",
    "http", "https", "www", "com", "org", "reddit", "amp", "removed", "deleted",
    "的", "了", "和", "是", "在", "我", "有", "就", "不", "人", "都", "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好", "自己", "这", "那",
}
URL_RE = re.compile(r"https?://\S+|www\.\S+")
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9']{1,}|[\u4e00-\u9fff]{2,}")
PRELIMINARY_RULES = [
    ("反证", [r"never deployed", r"\bno point\b", r"cron\s?job", r"\bzero value\b", r"not insane enough", r"couldn'?t do"]),
    ("条件性采用", [r"human review", r"before anything (gets|is) sent", r"i press pay", r"no payments", r"write access only", r"i'?d block"]),
    ("方案推荐", [r"\bi would\b", r"\bshould\b", r"what works for me", r"start with"]),
    ("问题抱怨", [r"\bfail", r"\bstuck\b", r"silent", r"can'?t be trusted"]),
    ("正面经验", [r"helped a lot", r"saves a lot", r"most useful"]),
]


def esc(value):
    return html_lib.escape("" if value is None else str(value), quote=True)


def tokenize(text):
    cleaned = URL_RE.sub(" ", text or "")
    cleaned = cleaned.replace("’", "'").replace("“", " ").replace("”", " ")
    out = []
    for raw in TOKEN_RE.findall(cleaned):
        if re.fullmatch(r"[\u4e00-\u9fff]{2,}", raw):
            token = raw
        else:
            token = raw.lower().replace("'", "")
            if len(token) < 3 or token in STOPWORDS or token.isdigit():
                continue
        if token not in STOPWORDS:
            out.append(token)
    return out


def word_stats(units):
    """units: iterable of text. Returns term counts over saved text only."""
    counts, docs = Counter(), Counter()
    total = 0
    for text in units:
        tokens = tokenize(text)
        total += len(tokens)
        counts.update(tokens)
        docs.update(set(tokens))
    ranked = [
        {
            "term": term,
            "count": count,
            "docs": docs[term],
            "query_term": term in QUERY_TERMS,
        }
        for term, count in counts.most_common()
    ]
    return {"total_tokens": total, "unique_terms": len(ranked), "terms": ranked}


def _snippet(text, pattern):
    match = re.search(pattern, text or "", re.I)
    if not match:
        return ""
    start = max(0, match.start() - 40)
    end = min(len(text), match.end() + 40)
    return text[start:end].strip()


def preliminary_stance(text):
    """Ordered keyword rules for archive candidates. Not an emotion code."""
    blob = text or ""
    if "?" in blob or "？" in blob:
        return "提问求证", _snippet(blob, r".{0,24}[?？]")
    for label, patterns in PRELIMINARY_RULES:
        for pattern in patterns:
            if re.search(pattern, blob, re.I):
                return label, _snippet(blob, pattern)
    return "其他", ""


def _stance_counts(rows, kind):
    found = Counter(row["stance"] for row in rows if row["kind"] == kind)
    return [{"label": label, "count": found.get(label, 0)} for label in STANCES]


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _index_units(posts, quotes, coding):
    post_blob = {p["id"]: (p.get("title") or "") + "\n" + (p.get("selftext") or p.get("body") or "") for p in posts}
    quote_blob = {q["comment_url"]: q.get("body") or "" for q in quotes}
    seen = set()
    coded = {}
    for unit in coding.get("units", []):
        ref = unit.get("ref") or ""
        stance = unit.get("stance")
        evidence = unit.get("evidence") or ""
        _require(stance in STANCES, "未知立场：" + str(stance))
        _require(ref not in seen, "重复编码：" + ref)
        seen.add(ref)
        if ref.startswith("post:"):
            key = ref.split(":", 1)[1]
            blob = post_blob.get(key)
            _require(blob is not None, "编码指向不存在的帖子：" + ref)
        elif ref.startswith("comment:"):
            key = ref.split(":", 1)[1]
            blob = quote_blob.get(key)
            _require(blob is not None, "编码指向不存在的评论：" + ref)
        else:
            raise ValueError("无法识别的编码引用：" + ref)
        _require(evidence and evidence in blob, "编码依据不是原文连续片段：" + ref)
        commercial = unit.get("commercial") or ""
        if commercial:
            _require(commercial in blob, "自荐标记不是原文连续片段：" + ref)
        coded[ref] = {"stance": stance, "evidence": evidence, "commercial": commercial}
    expected = {"post:" + p["id"] for p in posts} | {"comment:" + q["comment_url"] for q in quotes}
    missing = expected - set(coded)
    extra = set(coded) - expected
    _require(not missing and not extra, "编码必须覆盖每条帖子和引用评论，且不能多出：" + ",".join(sorted(missing or extra)[:6]))
    return coded


def _rows_from_curated(evidence, coded):
    rows = []
    for post in evidence["posts"]:
        ref = "post:" + post["id"]
        code = coded[ref]
        commercial = (post.get("commercial") or "").strip()
        text = post.get("selftext") or ""
        rows.append({
            "id": "post-" + post["id"],
            "kind": "post",
            "ref": ref,
            "post_id": post["id"],
            "subreddit": post.get("subreddit") or "",
            "title": post.get("title") or "",
            "text": text,
            "note": post.get("note") or "",
            "url": post.get("url") or "",
            "created": post.get("created") or "",
            "score": post.get("score"),
            "num_comments": post.get("num_comments"),
            "usable_comments": post.get("usable_comments"),
            "theme": post.get("tag") or "未分主题",
            "stance": code["stance"],
            "stance_evidence": code["evidence"],
            "commercial": commercial,
            "source": post.get("source") or "",
            "author": "",
            "truncated": len(text) >= 1100,
        })
    for index, quote in enumerate(evidence["quotes"], 1):
        ref = "comment:" + quote["comment_url"]
        code = coded[ref]
        commercial = code["commercial"]
        rows.append({
            "id": "comment-" + str(index),
            "kind": "comment",
            "ref": ref,
            "post_id": quote.get("post_id") or "",
            "subreddit": quote.get("subreddit") or "",
            "title": quote.get("theme") or "",
            "text": quote.get("body") or "",
            "note": "",
            "url": quote.get("comment_url") or "",
            "post_url": quote.get("post_url") or "",
            "created": _utc_date(quote.get("created_utc")),
            "score": quote.get("score"),
            "num_comments": None,
            "usable_comments": None,
            "theme": quote.get("tag") or "未分主题",
            "thread": quote.get("theme") or "",
            "stance": code["stance"],
            "stance_evidence": code["evidence"],
            "commercial": commercial,
            "source": "评论永久链接，正文来自归档引用",
            "author": quote.get("author") or "",
            "truncated": False,
        })
    return rows


def _utc_date(value):
    if not isinstance(value, (int, float)):
        return ""
    return datetime.fromtimestamp(value, timezone.utc).date().isoformat()


def _validate_reddit_url(url, label):
    _require(isinstance(url, str) and url.startswith("https://www.reddit.com/"), "不是 Reddit 原链：" + label)


def _chart_bundle(rows, evidence_scan, topic_comparison):
    posts = [r for r in rows if r["kind"] == "post"]
    comments = [r for r in rows if r["kind"] == "comment"]
    themes = []
    theme_labels = []
    for row in posts + comments:
        if row["theme"] not in theme_labels:
            theme_labels.append(row["theme"])
    for label in theme_labels:
        themes.append({
            "label": label,
            "posts": sum(r["theme"] == label for r in posts),
            "comments": sum(r["theme"] == label for r in comments),
        })
    communities = []
    for name in sorted({r["subreddit"] for r in posts}):
        group = [r for r in posts if r["subreddit"] == name]
        communities.append({
            "name": name,
            "posts": len(group),
            "archive_comments": sum(r["num_comments"] or 0 for r in group),
            "quotes": sum(r["subreddit"] == name for r in comments),
        })
    matrix_cols = [item["name"] for item in communities]
    matrix = []
    for theme in themes:
        matrix.append({
            "theme": theme["label"],
            "cells": [
                sum(r["kind"] == "post" and r["theme"] == theme["label"] and r["subreddit"] == name for r in rows)
                for name in matrix_cols
            ],
        })
    days = []
    for day in sorted({r["created"] for r in posts if r["created"]}):
        days.append({"date": day, "posts": sum(r["created"] == day for r in posts)})
    texts = [(r["title"] + "\n" + r["text"]) if r["kind"] == "post" else r["text"] for r in rows]
    words = word_stats(texts)
    bubbles = [
        {
            "id": r["id"],
            "post_id": r["post_id"],
            "title": r["title"],
            "subreddit": r["subreddit"],
            "score": r["score"],
            "num_comments": r["num_comments"],
            "usable_comments": r["usable_comments"],
            "url": r["url"],
            "commercial": bool(r["commercial"]),
            "theme": r["theme"],
            "note": r.get("note") or "",
        }
        for r in posts
    ]
    return {
        "themes": themes,
        "stances": {"posts": _stance_counts(rows, "post"), "comments": _stance_counts(rows, "comment")},
        "communities": communities,
        "matrix": {"columns": matrix_cols, "rows": matrix},
        "days": days,
        "words": words,
        "bubbles": bubbles,
        "scan": evidence_scan,
        "topic_comparison": topic_comparison,
    }


def _resolve(rows, ref):
    for row in rows:
        if row["ref"] == ref:
            return row
    raise ValueError("叙事引用不在证据中：" + ref)


def _text_width(text, size):
    width = 0
    for char in text:
        width += size if ord(char) > 127 else size * 0.58
    return width


def _hit(a, b, gap=8):
    return not (a[2] + gap < b[0] or b[2] + gap < a[0] or a[3] + gap < b[1] or b[3] + gap < a[1])


def layout_priority(problems, median, compact=False):
    """Open quadrant geometry. Y is post count. X is the solvability judgment."""
    width, height = (400, 680) if compact else (1000, 540)
    font = 13 if compact else 15
    x0, y0, x1, y1 = (58, 48, width - 14, height - 46) if compact else (86, 36, width - 24, height - 52)
    counts = [item["posts"] for item in problems] or [0]
    top = max(counts) + 0.85
    bottom = -0.15

    def sy(value):
        return y1 - (value - bottom) / (top - bottom) * (y1 - y0)

    center_x = (x0 + x1) / 2
    median_y = sy(median)
    occupied = []
    marks = []
    phrases = {
        ("难解", True): "高频难解 · 核心技术深水区",
        ("可解", True): "高频可解 · P0 必做",
        ("难解", False): "低频难解 · 人工兜底或暂缓",
        ("可解", False): "低频高危 · 信任与安全底线",
    }
    for side, high in phrases:
        text = phrases[(side, high)]
        size = 12 if compact else 13
        lines = text.split(" · ") if compact else [text]
        tw = max(_text_width(line, size) for line in lines)
        th = size * len(lines) + 4
        if side == "难解" and high:
            box = (x0 + 8, y0 + 6, x0 + 8 + tw, y0 + 6 + th)
            anchor, tx = "start", box[0]
        elif side == "可解" and high:
            box = (x1 - 8 - tw, y0 + 6, x1 - 8, y0 + 6 + th)
            anchor, tx = "end", box[2]
        elif side == "难解":
            box = (x0 + 8, y1 - 6 - th, x0 + 8 + tw, y1 - 6)
            anchor, tx = "start", box[0]
        else:
            box = (x1 - 8 - tw, y1 - 6 - th, x1 - 8, y1 - 6)
            anchor, tx = "end", box[2]
        marks.append({"lines": lines, "x": tx, "y": box[1] + size, "anchor": anchor, "size": size, "box": box})
        occupied.append(box)
    occupied.append((x0, median_y - 11, x1, median_y + 11))
    occupied.append((center_x - 16, y0, center_x + 16, y1))
    points = []
    ordered = sorted(problems, key=lambda item: (-item["posts"], item["id"]))
    for item in ordered:
        hard = item["solvability"] == "难解"
        span = x1 - x0
        cx = x0 + (0.28 if hard else 0.72) * span
        cy = sy(item["posts"])
        radius = min(20, 7 + item["comments"] * 1.2)
        label = item.get("short") or item["title"]
        caption = label + " · " + str(item["posts"])
        tw, th = _text_width(caption, font), font + 4
        above = (cx - tw / 2, cy - radius - 8 - th)
        below = (cx - tw / 2, cy + radius + 8)
        outside = (cx - radius - 8 - tw, cy - th / 2) if hard else (cx + radius + 8, cy - th / 2)
        inside = (cx + radius + 8, cy - th / 2) if hard else (cx - radius - 8 - tw, cy - th / 2)
        offsets = [above, below, outside, inside] if compact else [outside, above, below, inside]
        chosen = None
        for base_x, base_y in offsets:
            for nudge in (0, -20, 20, -40, 40, -60, 60):
                box = (base_x, base_y + nudge, base_x + tw, base_y + nudge + th)
                dot = (cx - radius, cy - radius, cx + radius, cy + radius)
                if box[0] < 4 or box[1] < 2 or box[2] > width - 4 or box[3] > height - 4:
                    continue
                if any(_hit(box, other, 6) for other in occupied) or _hit(box, dot, 3):
                    continue
                chosen = box
                break
            if chosen:
                break
        if not chosen:
            chosen = (max(4, min(cx - tw / 2, width - tw - 4)), max(2, cy + radius + 8), 0, 0)
            chosen = (chosen[0], chosen[1], chosen[0] + tw, chosen[1] + th)
        occupied.append(chosen)
        occupied.append((cx - radius, cy - radius, cx + radius, cy + radius))
        points.append({
            "id": item["id"], "title": item["title"], "short": label, "caption": caption,
            "x": round(cx, 1), "y": round(cy, 1), "r": round(radius, 1),
            "label_x": round(chosen[0], 1), "label_y": round(chosen[3] - 3, 1),
            "label_box": tuple(round(v, 1) for v in chosen),
            "posts": item["posts"], "comments": item["comments"],
            "solvability": item["solvability"], "severity": item["severity"],
            "mechanism": item["mechanism"], "impact": item["impact"],
            "quadrant": item["quadrant"], "priority": item["priority"],
        })
    return {
        "width": width, "height": height, "font": font,
        "x0": x0, "y0": y0, "x1": x1, "y1": y1,
        "center_x": center_x, "median_y": median_y, "median": median,
        "top": top, "sy": None,
        "ticks": [(count, sy(count)) for count in range(0, int(max(counts)) + 1)],
        "points": points, "marks": marks,
    }


def assign_quadrant(high_coverage, solvability, severity):
    """Within-sample rule. high_coverage is computed; the other two are judgments."""
    if high_coverage and solvability == "可解":
        return "高频可解", "P0 必做"
    if high_coverage and solvability == "难解":
        return "高频难解", "核心技术深水区"
    if severity == "高":
        return "低频高危", "信任与安全底线"
    return "低频难解", "人工兜底或暂缓"


def _linked(rows, refs, label):
    _require(refs, label + "缺少证据引用")
    evidence = []
    posts = set()
    comments = 0
    for ref in refs:
        row = _resolve(rows, ref)
        posts.add(row.get("post_id") or row["id"])
        if row["kind"] == "comment":
            comments += 1
        evidence.append(_public_evidence(row))
    return evidence, len(posts), comments


def _mark_problem_rows(rows, problems):
    by_ref = {row["ref"]: row for row in rows}
    for row in rows:
        row["problem_ids"] = []
    for problem in problems:
        for ref in problem["refs"]:
            by_ref[ref]["problem_ids"].append(problem["id"])


def _mark_solution_rows(rows, solutions):
    by_ref = {row["ref"]: row for row in rows}
    for row in rows:
        row["solution_ids"] = []
    for item in solutions:
        for ref in item.get("refs") or []:
            if ref in by_ref:
                by_ref[ref]["solution_ids"].append(item["id"])


def _build_study(narrative, rows):
    decisions = []
    for item in narrative.get("decisions") or narrative.get("findings") or []:
        evidence, posts, comments = _linked(rows, item.get("evidence_refs") or [], "结论")
        decisions.append({"title": item["title"], "claim": item.get("claim") or "", "posts": posts, "comments": comments, "evidence": evidence})
    segments = []
    for item in narrative.get("segments") or []:
        evidence, posts, comments = _linked(rows, item.get("evidence_refs") or [], "用户分层")
        segments.append({
            "name": item["name"], "situation": item.get("situation") or "", "job": item.get("job") or "",
            "alternative": item.get("alternative") or "", "stage": item.get("stage") or "",
            "stuck": item.get("stuck") or "", "now": item.get("now") or "",
            "posts": posts, "comments": comments, "evidence": evidence,
        })
    raw = list(narrative.get("problems") or [])
    coverages = []
    for item in raw:
        _require(item.get("mechanism") in MECHANISMS, "未知破坏机制：" + str(item.get("mechanism")))
        _require(item.get("severity") in SEVERITIES, "未知严重性：" + str(item.get("severity")))
        _require(item.get("solvability") in SOLVABILITIES, "未知可解决性：" + str(item.get("solvability")))
        _, posts, _ = _linked(rows, item.get("evidence_refs") or [], "问题")
        coverages.append(posts)
    median = statistics.median(coverages) if coverages else 0
    problems = []
    for item in raw:
        evidence, posts, comments = _linked(rows, item.get("evidence_refs") or [], "问题")
        high = posts >= median
        quadrant, priority = assign_quadrant(high, item["solvability"], item["severity"])
        problems.append({
            "id": item["id"], "title": item["title"], "short": item.get("short") or item["title"],
            "mechanism": item["mechanism"],
            "severity": item["severity"], "solvability": item["solvability"],
            "impact": item.get("impact") or "", "posts": posts, "comments": comments,
            "high_coverage": high, "quadrant": quadrant, "priority": priority,
            "refs": list(item["evidence_refs"]), "evidence": evidence,
        })
    solutions = []
    ids = {item["id"] for item in problems}
    for index, item in enumerate(narrative.get("solutions") or [], 1):
        for problem_id in item.get("problem_ids") or []:
            _require(problem_id in ids, "方案没有对应问题：" + str(problem_id))
        evidence, posts, comments = _linked(rows, item.get("evidence_refs") or [], "方案")
        solutions.append({
            "id": item.get("id") or ("s" + str(index)), "title": item["title"], "short": item.get("short") or item["title"],
            "mechanism": item.get("mechanism") or "",
            "problem_ids": list(item.get("problem_ids") or []), "refs": list(item.get("evidence_refs") or []),
            "posts": posts, "comments": comments, "evidence": evidence,
        })
    commercial_notes = []
    for item in narrative.get("commercial") or []:
        evidence, posts, comments = _linked(rows, item.get("evidence_refs") or [], "商业化")
        commercial_notes.append({
            "title": item["title"], "observed": item.get("observed") or "", "inference": item.get("inference") or "",
            "left": item.get("left") or "", "right": item.get("right") or "", "lean": item.get("lean") or "",
            "posts": posts, "comments": comments, "evidence": evidence,
        })
    quadrants = []
    for label, priority in QUADRANTS:
        quadrants.append({"label": label, "priority": priority, "problems": [item for item in problems if item["quadrant"] == label]})
    _mark_problem_rows(rows, problems)
    _mark_solution_rows(rows, solutions)
    stages = list((narrative.get("delegation") or {}).get("stages") or [])
    known = {stage.get("id") for stage in stages}
    for segment in segments:
        if segment["stage"]:
            _require(segment["stage"] in known, "用户分层指向了不存在的放手阶段：" + segment["stage"])
    return {
        "decisions": decisions, "segments": segments, "problems": problems, "solutions": solutions,
        "commercial_notes": commercial_notes, "quadrants": quadrants, "coverage_median": median,
        "delegation": stages,
        "heat_labels": dict(narrative.get("heat_labels") or {}),
    }


def _attach_narrative(doc, narrative, rows):
    for row in rows:
        row.setdefault("problem_ids", [])
    study = _build_study(narrative or {}, rows)
    doc.update(study)
    findings = []
    for index, item in enumerate(narrative.get("findings") or [], 1):
        evidence, _, _ = _linked(rows, item.get("evidence_refs") or [], "发现")
        findings.append({"id": f"{index:02d}", "title": item["title"], "claim": item.get("claim") or "", "counter": item.get("counter") or "", "evidence": evidence})
    opportunities = []
    for item in narrative.get("opportunities") or []:
        _require(item.get("hypothesis") is True, "任务机会必须标明研究假设")
        evidence, _, _ = _linked(rows, item.get("evidence_refs") or [], "任务机会")
        opportunities.append({
            "task": item["task"], "scene": item.get("scene") or "", "willingness": item.get("willingness") or "",
            "friction": item.get("friction") or "", "condition": item.get("condition") or "", "hypothesis": True, "evidence": evidence,
        })
    doc["title"] = narrative.get("title") or doc["title"]
    doc["eyebrow"] = narrative.get("eyebrow") or doc["eyebrow"]
    doc["question"] = narrative.get("question") or doc["question"]
    doc["lead"] = narrative.get("lead") or ""
    doc["lead_note"] = narrative.get("lead_note") or ""
    doc["findings"] = findings
    doc["opportunities"] = opportunities
    doc["scope_line"] = narrative.get("scope_line") or ""


def _public_evidence(row):
    return {
        "id": row["id"],
        "kind": row["kind"],
        "label": row["author"] or row["post_id"],
        "subreddit": row["subreddit"],
        "stance": row["stance"],
        "excerpt": row["stance_evidence"],
        "url": row["url"],
        "commercial": bool(row["commercial"]),
    }


def document_from_curated(evidence, coding, narrative):
    posts, quotes = evidence.get("posts") or [], evidence.get("quotes") or []
    _require(posts, "没有帖子")
    _require(quotes, "没有可引用评论")
    for post in posts:
        _validate_reddit_url(post.get("url"), post.get("id", ""))
        _require("score" in post and "num_comments" in post, "帖子缺少互动字段")
    for quote in quotes:
        _validate_reddit_url(quote.get("comment_url"), quote.get("author", ""))
        _validate_reddit_url(quote.get("post_url"), quote.get("post_id", ""))
    coded = _index_units(posts, quotes, coding)
    rows = _rows_from_curated(evidence, coded)
    scan = evidence.get("scan") or {}
    archive_comments = sum(p.get("num_comments") or 0 for p in posts)
    usable_comments = sum(p.get("usable_comments") or 0 for p in posts)
    if scan.get("selected_archive_comments") is not None:
        _require(scan["selected_archive_comments"] == archive_comments, "归档评论合计与帖子字段不一致")
    if scan.get("returned_usable_comments") is not None:
        _require(scan["returned_usable_comments"] == usable_comments, "可读评论合计与帖子字段不一致")
    if scan.get("selected_posts") is not None:
        _require(scan["selected_posts"] == len(posts), "审核帖数与列表不一致")
    truncated = sum(r["truncated"] for r in rows)
    commercial_posts = sum(bool(r["commercial"]) for r in rows if r["kind"] == "post")
    commercial_comments = sum(bool(r["commercial"]) for r in rows if r["kind"] == "comment")
    communities = sorted({r["subreddit"] for r in rows if r["kind"] == "post"})
    created = sorted(r["created"] for r in rows if r["kind"] == "post" and r["created"])
    kpis = [
        {"key": "reviewed_posts", "value": len(posts), "label": "人工审核讨论帖", "note": "evidence.posts 的条数，不是扫描到的全部帖子"},
        {"key": "quoted_comments", "value": len(quotes), "label": "纳入报告的原评论", "note": "有正文和永久链接的引用，不是评论树的全部"},
        {"key": "archive_comments", "value": archive_comments, "label": "归档评论数合计", "note": "各帖 num_comments 相加，不是去重人数"},
        {"key": "usable_comments", "value": usable_comments, "label": "评论树返回且可读", "note": "覆盖记录。这些正文没有全部入库，不能当作已分析文本"},
        {"key": "communities", "value": len(communities), "label": "重点样本社区", "note": "只计审核帖实际出现的社区"},
        {"key": "commercial_posts", "value": commercial_posts, "label": "帖子标了自荐或利益", "note": "另有引用评论中的披露，见证据卡，不计入这一个数字"},
    ]
    limitations = list(evidence.get("caveats") or [])
    limitations.append("话语分布只统计已保存的帖子文本和 " + str(len(quotes)) + " 条引用评论。评论树可读条数是覆盖记录，未逐条编码。")
    if truncated:
        limitations.append(str(truncated) + " 条帖子正文在入库时达到约 1100 字以上并在句中结束，词频和编码依据只覆盖保存下来的文本。")
    limitations.append("立场是人工主编码的言语行为，一条只记一个主要动作。0 表示这批材料里没有标成该类。")
    limitations.append("作者显示 Reddit 公开用户名，便于回查原评论；不补充真实姓名或其他身份信息。")
    doc = {
        "schema": SCHEMA,
        "mode": "curated",
        "mode_label": "人工审核样本",
        "title": evidence.get("chosen_topic") or "Reddit 用户洞察",
        "eyebrow": "Field Notes",
        "question": evidence.get("question") or "",
        "lead": "",
        "lead_note": "",
        "generated": evidence.get("generated") or "",
        "window_label": (scan.get("window") or (created[0] + " 至 " + created[-1] if created else "")),
        "sample_window": (created[0] + " 至 " + created[-1]) if created else "",
        "author_policy": "沿用 Reddit 公开用户名，只为回查原评论。",
        "kpis": kpis,
        "limitations": limitations,
        "commercial_comments": commercial_comments,
        "truncated_posts": truncated,
        "coding_method": coding.get("method") or "",
        "word_rules": _word_rules(len(rows), len(posts), len(quotes)),
        "rows": rows,
        "charts": _chart_bundle(rows, scan, evidence.get("topic_comparison") or []),
        "findings": [],
        "opportunities": [],
        "decisions": [],
        "segments": [],
        "problems": [],
        "solutions": [],
        "commercial_notes": [],
        "quadrants": [],
        "coverage_median": 0,
        "scope_line": "",
        "sources": sorted({r["source"] for r in rows if r["source"]}),
    }
    _attach_narrative(doc, narrative or {}, rows)
    _require(doc["decisions"] or doc["findings"], "报告需要至少一条带原文的结论")
    return doc


def _word_rules(units, posts, quotes):
    return (
        "语料是 " + str(posts) + " 条帖子的标题和已保存正文，加上 " + str(quotes) + " 条引用评论，共 "
        + str(units) + " 则文本。英文按字母边界切词，不词干化，不合并单复数；去掉 URL、长度小于 3 的词、纯数字和停用词。"
        "汉字连续片段原样保留。ai、agent、agents 标成检索词：样本因这个话题入选，它们的高频是抽样结果。"
        "频次是保存文本中的出现次数，不是人数、帖子占比或统计显著性。"
    )


def document_from_research(payload):
    posts = payload.get("posts") or []
    comments = payload.get("comments") or []
    meta = payload.get("meta") or {}
    rows = []
    for post in posts:
        blob = (post.get("title") or "") + "\n" + (post.get("body") or "")
        stance, evidence = preliminary_stance(blob)
        url = post.get("url") or ""
        if url:
            _validate_reddit_url(url, post.get("id", ""))
        themes = [part for part in str(post.get("themes") or "待人工分类").split(" | ") if part]
        rows.append({
            "id": "post-" + str(post.get("id")),
            "kind": "post",
            "ref": "post:" + str(post.get("id")),
            "post_id": post.get("id") or "",
            "subreddit": post.get("subreddit") or "",
            "title": post.get("title") or "",
            "text": post.get("body") or "",
            "note": post.get("relevance") or "",
            "url": url,
            "created": str(post.get("time") or "")[:10],
            "score": post.get("score"),
            "num_comments": post.get("num_comments") if isinstance(post.get("num_comments"), (int, float)) else None,
            "usable_comments": None,
            "theme": themes[0] if themes else "待人工分类",
            "stance": stance,
            "stance_evidence": evidence,
            "commercial": "",
            "source": post.get("source") or "Arctic Shift",
            "author": "",
            "truncated": False,
        })
    for comment in comments:
        stance, evidence = preliminary_stance(comment.get("body") or "")
        url = comment.get("url") or ""
        if url:
            _validate_reddit_url(url, comment.get("id", ""))
        categories = [part for part in str(comment.get("categories") or "待人工分类").split(" | ") if part]
        rows.append({
            "id": "comment-" + str(comment.get("id")),
            "kind": "comment",
            "ref": "comment:" + str(comment.get("id")),
            "post_id": comment.get("post_id") or "",
            "subreddit": comment.get("subreddit") or "",
            "title": categories[0] if categories else "待人工分类",
            "text": comment.get("body") or "",
            "note": comment.get("categories") or "",
            "url": url,
            "created": str(comment.get("time") or "")[:10],
            "score": comment.get("score"),
            "num_comments": None,
            "usable_comments": None,
            "theme": categories[0] if categories else "待人工分类",
            "stance": stance,
            "stance_evidence": evidence,
            "commercial": "",
            "source": comment.get("source") or "Arctic Shift",
            "author": "",
            "truncated": False,
        })
    baseline = payload.get("baseline") or []
    kpis = [
        {"key": "candidate_posts", "value": len(posts), "label": "关键词候选帖", "note": "命中检索词，尚未做语义审核"},
        {"key": "comments", "value": len(comments), "label": "取得的评论", "note": "只含研究窗口内、未删除的归档评论"},
        {"key": "communities", "value": len({p.get("subreddit") for p in posts}), "label": "候选涉及社区", "note": "按候选帖计数"},
        {"key": "baselines", "value": len(baseline), "label": "社区基线", "note": "无关键词的普通帖窗口，见 baseline.csv"},
    ]
    limitations = [
        meta.get("notes") or "关键词候选必须人工阅读标题和正文，不能称为已确认需求。",
        "下方立场和主题来自规则或配置里的正则，允许多标签来源被收成一个主要标签，只用于浏览，不是情绪比例。",
        "任务机会矩阵需要单独的人工叙事文件。自动采集报告不填写假设。",
    ]
    doc = {
        "schema": SCHEMA,
        "mode": "archive-candidates",
        "mode_label": "归档候选，待审核",
        "title": (meta.get("config") or {}).get("topic") or "Reddit 主题调研",
        "eyebrow": "Field Notes",
        "question": "这些公开讨论里，哪些只是关键词命中，哪些值得再读原文？",
        "lead": "这一页是采集底稿。数字回到 data.json、CSV 和 Reddit 链接；被规则点到的句子还不是研究结论。",
        "lead_note": "生成时间记在数据里：" + str(meta.get("generated") or "") + "。窗口截止：" + str(meta.get("cutoff") or "") + "。",
        "generated": str(meta.get("generated") or ""),
        "window_label": str((meta.get("config") or {}).get("start") or "") + " 至 " + str(meta.get("cutoff") or ""),
        "author_policy": "自动底稿不展示评论作者；原始字段仍在 data.json。",
        "kpis": kpis,
        "limitations": limitations,
        "commercial_comments": 0,
        "truncated_posts": 0,
        "coding_method": "规则初编：先看是否包含问号，再按反证、条件性采用、方案推荐、问题抱怨、正面经验的顺序匹配第一条例词。未命中记为其他。",
        "word_rules": _word_rules(len(rows), len(posts), len(comments)),
        "rows": rows,
        "charts": _chart_bundle(rows, {"baseline": baseline}, []),
        "findings": _candidate_findings(rows),
        "opportunities": [],
        "sources": sorted({r["source"] for r in rows if r["source"]}),
        "baseline": baseline,
    }
    for row in rows:
        row["problem_ids"] = []
        row["solution_ids"] = []
    doc["decisions"] = [{"title": item["title"], "claim": item["claim"], "evidence": item["evidence"], "posts": 0, "comments": 0} for item in doc["findings"]]
    doc["segments"] = []
    doc["problems"] = []
    doc["solutions"] = []
    doc["commercial_notes"] = []
    doc["quadrants"] = []
    doc["delegation"] = []
    doc["heat_labels"] = {}
    doc["coverage_median"] = 0
    doc["scope_line"] = "这是关键词候选底稿。主题和立场来自规则，还不是已确认的用户问题。"
    return doc


def _candidate_findings(rows):
    posts = [r for r in rows if r["kind"] == "post"]
    counts = Counter(r["theme"] for r in posts)
    findings = []
    for index, (label, count) in enumerate(counts.most_common(4), 1):
        evidence = [_public_evidence(r) for r in posts if r["theme"] == label][:2]
        findings.append({
            "id": f"{index:02d}",
            "title": "候选里较多出现「" + label + "」",
            "claim": "按配置的主题规则，" + str(count) + " 篇候选帖首先命中这一标签。这是规则计数，不是需求大小。",
            "counter": "同一帖子可能同时命中多个配置词。这里只保留列表中的第一个标签，原始多标签仍在 posts.csv。",
            "evidence": evidence,
        })
    if not findings:
        findings.append({
            "id": "01",
            "title": "这轮没有写入候选帖",
            "claim": "没有帖子就不会产生主题分布。失败的采集不能解释成零需求。",
            "counter": "",
            "evidence": [],
        })
    return findings


def cloud_layout(terms, limit=28, width=680, height=430):
    chosen = [term for term in terms if term["count"] >= 2 and not term["query_term"]][:limit]
    query = [term for term in terms if term["query_term"]][:3]
    words = chosen[:1] + query + chosen[1:]
    if not words:
        return []
    placed, boxes = [], []
    largest = max(item["count"] for item in words)
    for item in words:
        size = 15 + (item["count"] / largest) * 30
        box_w = max(36, len(item["term"]) * size * 0.78)
        box_h = size * 1.45
        angle = radius = 0
        found = None
        for _ in range(700):
            x = width / 2 + math.cos(angle) * radius - box_w / 2
            y = height / 2 + math.sin(angle) * radius - box_h / 2
            rect = (x, y, x + box_w, y + box_h)
            if 8 <= x and 8 <= y and rect[2] <= width - 8 and rect[3] <= height - 8 and not any(_overlap(rect, other) for other in boxes):
                found = rect
                break
            angle += 0.45
            radius += 0.42
        if not found:
            continue
        boxes.append(found)
        placed.append({**item, "x": round(found[0] + 2, 1), "y": round(found[3] - size * 0.28, 1), "size": round(size, 1), "width": round(box_w, 1), "top": round(found[1], 1)})
    return placed


def _overlap(a, b, gap=6):
    return not (a[2] + gap < b[0] or b[2] + gap < a[0] or a[3] + gap < b[1] or b[3] + gap < a[1])


COMMUNITY_COLORS = {
    "AI_Agents": "#547D39",
    "ClaudeAI": "#EFC103",
    "LocalLLaMA": "#80802D",
    "ChatGPT": "#BDD27E",
    "selfhosted": "#263B2B",
}


def community_color(name, index=0):
    if name in COMMUNITY_COLORS:
        return COMMUNITY_COLORS[name]
    palette = ["#547D39", "#80802D", "#EFC103", "#BDD27E", "#263B2B"]
    return palette[index % len(palette)]
