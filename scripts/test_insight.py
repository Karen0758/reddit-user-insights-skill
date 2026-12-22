import json
import tempfile
import unittest
from pathlib import Path

import insight_model as model
import insight_report
import research

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "personal-agent"


def load(name):
    return json.loads((EXAMPLE / name).read_text(encoding="utf-8"))


class Words(unittest.TestCase):
    def test_tokens_keep_plural_and_drop_stopwords(self):
        stats = model.word_stats(["Agent agents email email email. I would not use https://example.com/a"])
        counts = {item["term"]: item["count"] for item in stats["terms"]}
        self.assertEqual(counts["email"], 3)
        self.assertEqual(counts["agent"], 1)
        self.assertEqual(counts["agents"], 1)
        self.assertNotIn("would", counts)
        self.assertNotIn("example", counts)
        self.assertTrue(counts["agent"] and model.QUERY_TERMS)

    def test_query_terms_are_marked_on_real_sample(self):
        doc = model.document_from_curated(load("evidence.json"), load("coding.json"), load("narrative.json"))
        marked = {item["term"] for item in doc["charts"]["words"]["terms"] if item["query_term"]}
        self.assertIn("agent", marked)
        self.assertNotIn("email", marked)


class CuratedDocument(unittest.TestCase):
    def setUp(self):
        self.evidence = load("evidence.json")
        self.doc = model.document_from_curated(self.evidence, load("coding.json"), load("narrative.json"))

    def test_counts_match_source_fields(self):
        posts = self.evidence["posts"]
        quotes = self.evidence["quotes"]
        values = {item["key"]: item["value"] for item in self.doc["kpis"]}
        self.assertEqual(values["reviewed_posts"], len(posts))
        self.assertEqual(values["quoted_comments"], len(quotes))
        self.assertEqual(values["archive_comments"], sum(p["num_comments"] for p in posts))
        self.assertEqual(values["usable_comments"], sum(p["usable_comments"] for p in posts))
        self.assertEqual(values["archive_comments"], 763)
        self.assertEqual(values["usable_comments"], 618)
        self.assertEqual(values["reviewed_posts"], 25)
        self.assertEqual(values["quoted_comments"], 29)
        self.assertEqual(values["commercial_posts"], sum(bool(p.get("commercial")) for p in posts))

    def test_every_code_is_a_substring_and_every_link_is_reddit(self):
        blobs = {}
        for post in self.evidence["posts"]:
            blobs["post:" + post["id"]] = post["title"] + "\n" + post["selftext"]
        for quote in self.evidence["quotes"]:
            blobs["comment:" + quote["comment_url"]] = quote["body"]
        for row in self.doc["rows"]:
            self.assertIn(row["stance_evidence"], blobs[row["ref"]])
            self.assertTrue(row["url"].startswith("https://www.reddit.com/"))
            if row["kind"] == "comment":
                self.assertTrue(row["post_url"].startswith("https://www.reddit.com/"))

    def test_stance_and_theme_totals_reconcile(self):
        posts = [r for r in self.doc["rows"] if r["kind"] == "post"]
        comments = [r for r in self.doc["rows"] if r["kind"] == "comment"]
        self.assertEqual(sum(item["count"] for item in self.doc["charts"]["stances"]["posts"]), len(posts))
        self.assertEqual(sum(item["count"] for item in self.doc["charts"]["stances"]["comments"]), len(comments))
        self.assertEqual(sum(item["posts"] for item in self.doc["charts"]["themes"]), len(posts))
        cells = [n for row in self.doc["charts"]["matrix"]["rows"] for n in row["cells"]]
        self.assertEqual(sum(cells), len(posts))
        for bubble, post in zip(sorted(self.doc["charts"]["bubbles"], key=lambda item: item["post_id"]), sorted(posts, key=lambda item: item["post_id"])):
            self.assertEqual(bubble["score"], post["score"])
            self.assertEqual(bubble["num_comments"], post["num_comments"])

    def test_narrative_refs_resolve_and_hypotheses_are_marked(self):
        self.assertGreaterEqual(len(self.doc["decisions"]), 4)
        self.assertGreaterEqual(len(self.doc["segments"]), 3)
        self.assertGreaterEqual(len(self.doc["problems"]), 5)
        self.assertEqual({item["label"] for item in self.doc["quadrants"] if item["problems"]}, {"高频可解", "高频难解", "低频高危", "低频难解"})
        for item in self.doc["opportunities"]:
            self.assertTrue(item["hypothesis"])
            self.assertTrue(item["evidence"])
        for problem in self.doc["problems"]:
            refs = problem["refs"]
            posts = set()
            comments = 0
            for ref in refs:
                if ref.startswith("comment:"):
                    comments += 1
                    posts.add(next(row["post_id"] for row in self.doc["rows"] if row["ref"] == ref))
                else:
                    posts.add(ref.split(":", 1)[1])
            self.assertEqual(problem["posts"], len(posts))
            self.assertEqual(problem["comments"], comments)
            self.assertEqual(
                (problem["quadrant"], problem["priority"]),
                model.assign_quadrant(problem["high_coverage"], problem["solvability"], problem["severity"]),
            )
        for item in self.doc["commercial_notes"]:
            self.assertTrue(item["observed"])
            self.assertTrue(item["inference"])
            self.assertTrue(item["evidence"])
        for compact in (False, True):
            layout = model.layout_priority(self.doc["problems"], self.doc["coverage_median"], compact=compact)
            boxes = [point["label_box"] for point in layout["points"]] + [mark["box"] for mark in layout["marks"]]
            for index, box in enumerate(boxes):
                self.assertGreaterEqual(box[0], 0)
                self.assertGreaterEqual(box[1], 0)
                self.assertLessEqual(box[2], layout["width"])
                self.assertLessEqual(box[3], layout["height"])
                for other in boxes[index + 1:]:
                    self.assertFalse(model._hit(box, other, 2), (compact, box, other))
            band = (layout["x0"], layout["median_y"] - 6, layout["x1"], layout["median_y"] + 6)
            spine = (layout["center_x"] - 10, layout["y0"], layout["center_x"] + 10, layout["y1"])
            for box in (point["label_box"] for point in layout["points"]):
                self.assertFalse(model._hit(box, band, 0), (compact, box))
                self.assertFalse(model._hit(box, spine, 0), (compact, box))
            ordered = sorted(layout["points"], key=lambda point: point["posts"])
            self.assertLess(ordered[-1]["y"], ordered[0]["y"])
            for point in layout["points"]:
                if point["solvability"] == "难解":
                    self.assertLess(point["x"], layout["center_x"])
                else:
                    self.assertGreater(point["x"], layout["center_x"])
        self.assertEqual([stage["id"] for stage in self.doc["delegation"]], ["release", "check", "gate", "line"])
        self.assertEqual([item["stage"] for item in self.doc["segments"]], ["gate", "check", "line"])
        linked = {(item["id"], pid) for item in self.doc["solutions"] for pid in item["problem_ids"]}
        self.assertIn(("gate", "money"), linked)
        self.assertIn(("gate", "permission"), linked)
        self.assertTrue(all(len(item["claim"]) < 40 for item in self.doc["decisions"]))
        self.assertEqual([item["lean"] for item in self.doc["commercial_notes"]], ["left", "both", "right"])

    def test_word_counts_are_recomputed_from_saved_text(self):
        texts = [(r["title"] + "\n" + r["text"]) if r["kind"] == "post" else r["text"] for r in self.doc["rows"]]
        again = model.word_stats(texts)
        self.assertEqual(again["terms"], self.doc["charts"]["words"]["terms"])
        self.assertLess(self.doc["truncated_posts"], len(self.evidence["posts"]))
        self.assertGreater(self.doc["truncated_posts"], 0)

    def test_missing_or_fake_evidence_is_rejected(self):
        coding = load("coding.json")
        broken = json.loads(json.dumps(coding))
        broken["units"][0]["evidence"] = "这段话不在原文里"
        with self.assertRaises(ValueError):
            model.document_from_curated(self.evidence, broken, load("narrative.json"))


class Render(unittest.TestCase):
    def test_flagship_html_is_reproducible_and_offline(self):
        doc = model.document_from_curated(load("evidence.json"), load("coding.json"), load("narrative.json"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            insight_report.emit(doc, out, ["report.html", "insight.json"])
            html = (out / "report.html").read_text(encoding="utf-8")
            again = insight_report.render_html(doc, ["report.html", "insight.json"])
            self.assertEqual(html, again)
            for needle in ["#FCFBF5", "#EFC103", "#547D39", "#263B2B", 'data-kpi="reviewed_posts"', 'data-value="25"', 'data-value="763"', "高频可解", "Iowan Old Style", "PingFang SC", "tabular-nums", "Noto Serif CJK SC", 'class="idx">01', "<code>readOnlyHint</code>", "Field Notes · User Insights"]:
                self.assertIn(needle, html)
            self.assertNotIn("mountainsofchristmas", html)
            self.assertNotIn("香萃刻宋", html)
            self.assertNotIn("Mountains of Christmas", html)
            self.assertNotIn("@font-face", html)
            self.assertNotIn('data-count="0"', html)
            self.assertNotIn("可以带着走的阅读", html)
            self.assertNotIn('class="quad"', html)
            self.assertIn("plot-wide", html)
            self.assertIn("无法核对", html)
            self.assertIn("完全放手", html)
            self.assertIn("map-line", html)
            self.assertIn("days-chart", html)
            self.assertIn('class="callout"', html)
            self.assertIn("本地自控", html)
            self.assertNotIn("cdn.", html.lower())
            self.assertNotIn("/Users/", html)
            self.assertNotIn("sample-report", html)
            self.assertNotIn("futurebeyondscars", html)
            self.assertNotIn("backdrop-filter", html)
            self.assertIn("https://www.reddit.com/r/AI_Agents/comments/1ym2z7l/", html)
            self.assertNotIn("<code>AI</code>", html)
            self.assertIn("<code>r/AI_Agents</code>", html)
            self.assertTrue((out / "assets" / "yangtao-cat.png").exists())
            saved = json.loads((out / "insight.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["kpis"], doc["kpis"])

    def test_research_report_stays_a_candidate_draft(self):
        payload = {
            "posts": [{
                "id": "abc", "subreddit": "AI_Agents", "time": "2026-12-16T10:00:00+08:00",
                "title": "What should an agent remember?", "score": 3, "num_comments": 4,
                "themes": "记忆 | 交接", "relevance": "关键词候选，待语义审核", "source": "Arctic Shift",
                "url": "https://www.reddit.com/r/AI_Agents/comments/abc/",
                "body": "I would start with email. Did it fail?",
            }],
            "comments": [{
                "id": "c1", "post_id": "abc", "subreddit": "AI_Agents", "time": "2026-12-16T11:00:00+08:00",
                "score": 1, "categories": "实践", "source": "Arctic Shift",
                "url": "https://www.reddit.com/r/AI_Agents/comments/abc/_/c1/",
                "body": "I still prefer a human review before anything gets sent.",
            }],
            "baseline": [{"subreddit": "AI_Agents", "posts": 10, "comments_median": 2, "coverage": "归档分页完成，Reddit覆盖率未知"}],
            "meta": {"config": {"topic": "测试话题", "start": "2026-12-01"}, "cutoff": "2026-12-17", "generated": "2026-12-22", "notes": "候选须人工审核。"},
        }
        doc = model.document_from_research(payload)
        self.assertEqual(doc["mode"], "archive-candidates")
        self.assertEqual(doc["rows"][0]["theme"], "记忆")
        self.assertEqual(doc["rows"][0]["stance"], "提问求证")
        self.assertEqual(doc["rows"][1]["stance"], "条件性采用")
        self.assertEqual(doc["opportunities"], [])
        with tempfile.TemporaryDirectory() as tmp:
            research.report(tmp, payload["posts"], payload["comments"], payload["baseline"], payload["meta"])
            html = Path(tmp, "report.html").read_text(encoding="utf-8")
            self.assertIn("关键词候选", html)
            self.assertIn("#FCFBF5", html)
            self.assertTrue((Path(tmp) / "data.json").exists())
            self.assertTrue((Path(tmp) / "word-frequencies.csv").exists())


class RepoBoundary(unittest.TestCase):
    def test_public_tree_has_one_flagship_case(self):
        examples = ROOT / "examples"
        self.assertFalse((examples / "sample-report").exists())
        self.assertFalse((examples / "creator-support.md").exists())
        self.assertTrue((examples / "personal-agent" / "report.html").exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("sample-report", readme)
        self.assertNotIn("creator-support", readme)
        self.assertIn("personal-agent/report.html", readme)


if __name__ == "__main__":
    unittest.main()
