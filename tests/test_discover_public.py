import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import discover_public


class DiscoveryTests(unittest.TestCase):
    def test_bad_feed_and_bad_record_do_not_hide_a_valid_lead(self):
        good = {"title": "Senior Mobile Engineer", "description": "<p>React Native</p>",
                "link": "https://example.com/job"}
        with patch.dict(discover_public.SOURCES, {"First": "https://example.org/first",
                                                 "Second": "https://example.org/second"}, clear=True):
            with patch.object(discover_public, "read_feed", side_effect=[URLError("timeout"), [None, good, good]]):
                result = discover_public.discover(1)
        self.assertEqual([row["status"] for row in result["sources"]], ["error", "partial"])
        self.assertEqual(len(result["leads"]), 1)
        self.assertEqual(result["leads"][0]["status"], "unverified")
        self.assertEqual(result["leads"][0]["source_url"], good["link"])

    def test_schema_failure_is_distinct_from_valid_empty_feed(self):
        with patch.object(discover_public, "fetch_json", side_effect=[{"unexpected": []}, {"jobs": []}]):
            with self.assertRaises(ValueError):
                discover_public.read_feed("Jobicy", "https://example.com", 1)
            self.assertEqual(discover_public.read_feed("Jobicy", "https://example.com", 1), [])

    def test_remotar_filters_locally_and_keeps_first_page_on_failure(self):
        source = discover_public.SOURCES["Remotar"]
        job = {"id": 17, "title": "Software Engineer",
               "description": "<p>Build with React Native</p>",
               "externalLink": "https://careers.example/jobs/17",
               "company": {"name": "Example"}, "country": {"name": "Brasil"}}
        page = {"data": [job, job, {"id": 18, "title": "Backend Java/Kotlin Engineer"}],
                "meta": {"current_page": 1, "last_page": 9}}
        with patch.dict(discover_public.SOURCES, {"Remotar": source}, clear=True):
            with patch.object(discover_public, "fetch_json", side_effect=[page, URLError("timeout")]) as fetch:
                result = discover_public.discover(1, profile="react-native")
        status = result["sources"][0]
        self.assertEqual((status["status"], status["pages_checked"], status["rows"]), ("partial", 1, 3))
        self.assertIn("page=2", fetch.call_args.args[0])
        self.assertNotIn("&q=", fetch.call_args.args[0])
        lead, = result["leads"]
        self.assertEqual(lead["source_url"], job["externalLink"])
        self.assertEqual(lead["portal_url"], "https://remotar.com.br/job/17")
        self.assertEqual(lead["location_hint"], "Brasil")
        self.assertEqual(lead["status"], "unverified")

    def test_remotar_bounds_pagination_and_preserves_portal_link(self):
        url = discover_public.SOURCES["Remotar"]
        pages = [{"data": [{"id": i, "title": "Mobile Engineer", "externalLink": "javascript:no"}],
                  "meta": {"current_page": i, "last_page": 100}}
                 for i in range(1, discover_public.REMOTAR_MAX_PAGES + 1)]
        with patch.object(discover_public, "fetch_json", side_effect=pages) as fetch:
            rows, coverage = discover_public.remotar_rows(url, 1)
        self.assertEqual(fetch.call_count, discover_public.REMOTAR_MAX_PAGES)
        self.assertEqual(coverage["pages_available"], 100)
        self.assertEqual(discover_public.remotar_lead(rows[0])["source_url"], "https://remotar.com.br/job/1")

    def test_remotar_invalid_first_page_is_an_error(self):
        with patch.dict(discover_public.SOURCES, {"Remotar": discover_public.SOURCES["Remotar"]}, clear=True):
            with patch.object(discover_public, "fetch_json", return_value={"data": [], "meta": {"current_page": 2}}):
                result = discover_public.discover(1)
        self.assertEqual(result["sources"][0]["status"], "error")
        self.assertEqual(result["leads"], [])
