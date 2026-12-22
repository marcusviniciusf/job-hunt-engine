import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import collect_ats
import discover_public as feeds
from review_jobs import merge


class GeneralSearchTests(unittest.TestCase):
    def setUp(self):
        self.design = dict(title="Product Designer", url="https://example.org/a")
        self.finance = dict(title="Analista Financeiro", url="https://example.org/b")
        self.ops = dict(title="Operations", description="Hiring for Customer Success", url="https://example.org/c")

    def test_default_feed_does_not_restrict_profession_or_category(self):
        with patch.object(feeds, "read_feed", return_value=[self.design, self.finance]) as read, \
                patch.object(feeds, "remotar_rows", return_value=([], {})):
            result = feeds.discover(1)
        self.assertEqual(len(result["leads"]), 2 * read.call_count)
        for call in read.call_args_list:
            self.assertNotIn("software-dev", call.args[1])
            self.assertNotIn("react-native", call.args[1])

    def test_feed_keyword_alternatives(self):
        keywords = ["customer success", "product designer"]
        self.assertEqual(feeds.as_lead("Test", self.design, keywords=keywords)["signal"], "title_match")
        self.assertEqual(feeds.as_lead("Test", self.ops, keywords=keywords)["signal"], "description_match")
        self.assertIsNone(feeds.as_lead("Test", self.finance, keywords=keywords))
        self.assertEqual(feeds.remotar_lead(dict(self.finance, id=1), keywords=["financeiro"])["signal"], "title_match")

    def test_title_only_ignores_mentions_in_unrelated_roles(self):
        opts = dict(keywords=["customer success", "designer"], title_only=True)
        self.assertIsNone(feeds.as_lead("Test", self.ops, **opts))
        self.assertIsNotNone(feeds.as_lead("Test", self.design, **opts))
        self.assertIsNone(feeds.remotar_lead(dict(self.ops, id=19), **opts))
        self.assertEqual(collect_ats.keyword_signal("Sales", "Marketing", ["marketing"], True), "no_match")

    def test_boundary_and_literal_tech_names(self):
        self.assertEqual(collect_ats.keyword_signal("JavaScript developer", "", ["Java"]), "no_match")
        self.assertEqual(collect_ats.keyword_signal("C++ engineer", "", ["C++"]), "title_match")
        self.assertEqual(collect_ats.keyword_signal("Product-Designer", "", ["product designer"]), "title_match")

    def test_ats_keeps_non_matches_and_all_roles(self):
        rows = [dict(title=r['title'], descriptionPlain=r.get('description', ''), jobUrl=r['url'])
                for r in [self.finance, self.ops]]
        sources = [dict(company="Test", board_url="https://jobs.ashbyhq.com/test")]
        with patch.object(collect_ats, "collect_board", return_value=rows):
            all_jobs = collect_ats.collect_sources(sources, 1, "today")["jobs"]
            jobs = collect_ats.collect_sources(sources, 1, "today", keywords=["customer success"])["jobs"]
        self.assertEqual([j["triage_level"] for j in all_jobs], ["unfiltered", "unfiltered"])
        self.assertNotIn("rn_candidate", all_jobs[0])
        self.assertEqual([j["triage_level"] for j in jobs], ["no_match", "description_match"])

    def test_specialized_mode_is_opt_in(self):
        job = dict(self.design, title="React Native Engineer")
        self.assertIsNone(feeds.as_lead("Test", self.design, profile="react-native"))
        self.assertEqual(feeds.as_lead("Test", job, profile="react-native")["signal"], "react_native_mention")

    def test_generic_eligibility_and_legacy_ledger(self):
        row = dict(self.finance, company="Example", status="active", fit="core", evidence="Lisboa",
                   source="Board", eligible="yes")
        h = {}
        merge(h, [row], "1")
        item = next(iter(h.values()))
        self.assertNotIn("br", item)
        self.assertEqual(item["eligible"], "yes")
        merge(h, [row, dict(row, eligible="no", source="Page")], "2")
        self.assertEqual(next(iter(h.values()))["status"], "pending")
        old = dict(item, br="yes")
        del old["eligible"]
        h = {next(iter(h)): old}
        merge(h, [dict(row, eligible="no")], "3")
        self.assertEqual(next(iter(h.values()))["br"], "no")
