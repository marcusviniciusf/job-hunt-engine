import sys
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import collect_ats


def ashby_row(title, description, **extra):
    return {
        "title": title,
        "descriptionPlain": description,
        "jobUrl": "https://jobs.ashbyhq.com/example/job-1",
        "applyUrl": "https://jobs.ashbyhq.com/example/job-1",
        **extra,
    }


class ClassificationTests(unittest.TestCase):
    def test_generic_senior_mobile_title_with_rn_implementation_is_rn(self):
        result = collect_ats.classify_job(
            "Senior Mobile Engineer",
            "Implement and maintain customer apps using React Native.",
        )
        self.assertEqual(result[0], "react_native")
        self.assertEqual(result[1], "high")

    def test_legacy_candidate_boolean_remains_while_new_triage_flags_weak_signal(self):
        rows = [ashby_row("Expo Coordinator", "Plan the annual expo.")]
        with patch.object(collect_ats, "collect_board", return_value=rows):
            result = collect_ats.collect_sources(
                [{"company": "Example", "board_url": "https://jobs.ashbyhq.com/example"}],
                1, "2026-11-29T12:00:00+00:00", profile="react-native",
            )
        self.assertTrue(result["jobs"][0]["rn_candidate"])
        self.assertEqual(result["jobs"][0]["triage_level"], "low_signal")

    def test_quality_platform_with_native_test_stack_is_adjacent(self):
        result = collect_ats.classify_job(
            "Quality Platform Engineer",
            "Builds mobile test infrastructure for applications written in Kotlin and Swift.",
        )
        self.assertEqual(result[0], "mobile_adjacent")

    def test_support_and_data_roles_with_only_rn_mention_are_low_signal(self):
        for title, description in (
            ("Developer Support Engineer", "Help customers build apps with React Native."),
            ("Data Infrastructure Engineer", "Our team builds React Native apps. This role owns the data pipelines."),
        ):
            with self.subTest(title=title):
                self.assertEqual(collect_ats.classify_job(title, description)[0], "low_signal")

    def test_common_expo_name_outside_mobile_context_does_not_promote(self):
        self.assertEqual(collect_ats.classify_job("Expo Coordinator", "Coordinate the annual expo.")[0], "low_signal")

    def test_hyphenated_react_native_title_is_kept(self):
        self.assertEqual(collect_ats.classify_job("Senior React-Native Engineer", "")[0], "react_native")


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.checked_at = "2026-11-29T12:00:00+00:00"

    def test_legacy_source_and_manual_source_are_supported_without_manual_fetch(self):
        sources = [
            {"company": "Legacy", "board_url": "https://jobs.ashbyhq.com/legacy"},
            {"company": "Manual", "mode": "manual", "careers_url": "https://example.org/careers"},
        ]
        with patch.object(collect_ats, "collect_board", return_value=[]):
            result = collect_ats.collect_sources(sources, 1, self.checked_at)
        self.assertEqual(result["sources"][0]["status"], "ok")
        self.assertEqual(result["sources"][0]["count"], 0)
        self.assertEqual(result["sources"][1]["status"], "not_consulted_manual")
        self.assertEqual(result["sources"][1]["careers_url"], "https://example.org/careers")

    def test_manual_catalog_schema_error_is_distinct_from_not_consulted(self):
        result = collect_ats.collect_sources(
            [{"company": "Bad Manual", "mode": "manual", "careers_url": "http://example.org"}],
            1, self.checked_at,
        )
        self.assertEqual(result["sources"][0]["status"], "error")

    def test_mixed_valid_and_invalid_records_are_partial_and_keep_valid_row(self):
        rows = [
            ashby_row("Senior React Native Engineer", "Build mobile apps."),
            {"jobUrl": "https://jobs.ashbyhq.com/example/no-title"},
        ]
        with patch.object(collect_ats, "collect_board", return_value=rows):
            result = collect_ats.collect_sources(
                [{"company": "Example", "board_url": "https://jobs.ashbyhq.com/example"}],
                1, self.checked_at, profile="react-native",
            )
        status = result["sources"][0]
        self.assertEqual(status["status"], "partial")
        self.assertEqual((status["valid_count"], status["invalid_count"]), (1, 1))
        self.assertEqual(len(result["jobs"]), 1)
        self.assertTrue(result["jobs"][0]["rn_candidate"])
        self.assertEqual(result["jobs"][0]["triage_level"], "react_native")

    def test_invalid_only_payload_is_error_not_empty_ok(self):
        with patch.object(collect_ats, "collect_board", return_value=[{"title": "No URL"}]):
            result = collect_ats.collect_sources(
                [{"company": "Bad", "board_url": "https://jobs.ashbyhq.com/bad"}],
                1, self.checked_at,
            )
        self.assertEqual(result["sources"][0]["status"], "error")
        self.assertEqual(result["sources"][0]["invalid_count"], 1)

    def test_valid_empty_payload_is_ok_zero(self):
        with patch.object(collect_ats, "collect_board", return_value=[]):
            result = collect_ats.collect_sources(
                [{"company": "Empty", "board_url": "https://jobs.ashbyhq.com/empty"}],
                1, self.checked_at,
            )
        self.assertEqual(result["sources"][0]["status"], "ok")
        self.assertEqual(result["sources"][0]["count"], 0)

    def test_one_source_failure_does_not_drop_another_source_snapshot(self):
        def collect(ats, board, timeout):
            if board == "broken":
                raise ValueError("bad payload")
            return [ashby_row("React Native Engineer", "Build React Native apps.")]

        sources = [
            {"company": "Good", "board_url": "https://jobs.ashbyhq.com/good"},
            {"company": "Broken", "board_url": "https://jobs.ashbyhq.com/broken"},
        ]
        with patch.object(collect_ats, "collect_board", side_effect=collect):
            result = collect_ats.collect_sources(sources, 1, self.checked_at)
        self.assertEqual([item["status"] for item in result["sources"]], ["ok", "error"])
        self.assertEqual(len(result["jobs"]), 1)

    def test_ashby_unlisted_false_is_excluded_and_remote_country_preserved(self):
        rows = [
            ashby_row("React Native Engineer", "Build React Native apps.", isListed=False),
            ashby_row(
                "Senior Mobile Engineer",
                "Implement apps using React Native.",
                isListed=True,
                isRemote=False,
                countryCode="BR",
            ),
        ]
        with patch.object(collect_ats, "collect_board", return_value=rows):
            result = collect_ats.collect_sources(
                [{"company": "Example", "board_url": "https://jobs.ashbyhq.com/example"}],
                1, self.checked_at,
            )
        self.assertEqual(result["sources"][0]["unlisted_count"], 1)
        job = result["jobs"][0]
        self.assertIs(job["isRemote"], False)
        self.assertEqual(job["country_code"], "BR")
        self.assertEqual(len(result["jobs"]), 1)

    def test_ashby_keeps_countries_for_primary_and_secondary_locations(self):
        row = ashby_row(
            "Mobile SDK Engineer",
            "Build the SDK using Swift.",
            location="United States",
            address={"postalAddress": {"addressCountry": "USA"}},
            secondaryLocations=[
                {"location": "LATAM", "address": {"addressCountry": "Brazil"}},
                {"location": "Europe", "address": {"postalAddress": {"addressCountry": "France"}}},
            ],
        )
        job = collect_ats.normalize_row("ashby", row)
        self.assertEqual(job["locations"], ["United States", "LATAM", "Europe"])
        self.assertEqual(job["location_details"], [
            {"location": "United States", "country": "USA"},
            {"location": "LATAM", "country": "Brazil"},
            {"location": "Europe", "country": "France"},
        ])

    def test_unusable_payload_is_source_error(self):
        with patch.object(collect_ats, "fetch_json", return_value={"unexpected": []}):
            with self.assertRaisesRegex(ValueError, "unexpected Ashby response"):
                collect_ats.collect_board("ashby", "board", 1)

    def test_lever_pagination_reads_until_short_page(self):
        rows = [{"id": str(index)} for index in range(100)]
        calls = []

        def fetch(url, timeout):
            calls.append(url)
            return rows if "skip=0" in url else [{"id": "last"}]

        with patch.object(collect_ats, "fetch_json", side_effect=fetch):
            collected = collect_ats.collect_board("lever", "board", 1)
        self.assertEqual(len(collected), 101)
        self.assertEqual(len(calls), 2)
        self.assertIn("skip=100", calls[1])


if __name__ == "__main__":
    unittest.main()
