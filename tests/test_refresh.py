import copy
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from update_coding_stats import refresh
import update_coding_stats
from stats_render import atcoder_color, class_badge, readme_block, render_cards, tier_color


class RefreshTests(unittest.TestCase):
    def test_partial_failure_preserves_previous_values_and_timestamp(self):
        old = {
            "atcoder": {"rating": 123, "updated_at": "2026-10-18T00:00:00Z"},
            "solvedac": {"solved": 48, "updated_at": "2026-10-18T00:00:00Z"},
        }
        before = copy.deepcopy(old)
        def fail():
            raise ValueError("upstream schema changed")
        records, errors = refresh(old, {"atcoder": fail, "solvedac": lambda: {"solved": 52}}, "2026-10-19T00:00:00Z")
        self.assertEqual(records["atcoder"], old["atcoder"])
        self.assertEqual(records["solvedac"], {"solved": 52, "updated_at": "2026-10-19T00:00:00Z"})
        self.assertEqual(list(errors), ["atcoder"])
        self.assertEqual(old, before)

    def test_total_failure_does_not_publish_a_new_date(self):
        def fail():
            raise ConnectionError("unavailable")
        with self.assertRaisesRegex(RuntimeError, "left unchanged"):
            refresh({"atcoder": {}, "solvedac": {}}, {"atcoder": fail, "solvedac": fail}, "new date")

    def test_first_snapshot_requires_both_sources(self):
        def fail():
            raise ConnectionError("unavailable")
        with self.assertRaisesRegex(RuntimeError, "Initial"):
            refresh({}, {"atcoder": fail, "solvedac": lambda: {"solved": 0}}, "new date")

    def test_successful_zero_values_remain_real_zero_values(self):
        records, errors = refresh({}, {"atcoder": lambda: {"rating": 0}, "solvedac": lambda: {"solved": 0}}, "now")
        self.assertEqual(records["atcoder"]["rating"], 0)
        self.assertEqual(records["solvedac"]["solved"], 0)
        self.assertEqual(errors, {})

    def test_partial_refresh_is_published_but_returns_failure_status(self):
        old = {
            "atcoder": {"rating": 330, "updated_at": "2026-11-07T04:27:25Z"},
            "solvedac": {"solved": 48, "updated_at": "2026-11-07T04:27:25Z"},
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            (root / "data" / "coding-stats.json").write_text(
                json.dumps({"profiles": old}), encoding="utf-8"
            )
            with patch.object(update_coding_stats, "ROOT", root), \
                 patch.object(update_coding_stats, "fetch_atcoder", side_effect=ValueError("changed profile")), \
                 patch.object(update_coding_stats, "fetch_solvedac", return_value={"solved": 50}), \
                 patch.object(update_coding_stats, "write_outputs") as publish, \
                 patch.object(sys, "argv", ["update_coding_stats.py"]), \
                 contextlib.redirect_stdout(io.StringIO()), \
                 contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(update_coding_stats.main(), 1)
            published = publish.call_args.args[1]
            self.assertEqual(published["atcoder"], old["atcoder"])
            self.assertEqual(published["solvedac"]["solved"], 50)
            self.assertNotEqual(published["solvedac"]["updated_at"], old["solvedac"]["updated_at"])
            self.assertIn("retained the last successful values and date", errors.getvalue())

    def test_complete_refresh_returns_success_status(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(update_coding_stats, "ROOT", Path(directory)), \
                 patch.object(update_coding_stats, "fetch_atcoder", return_value={"rating": 543}), \
                 patch.object(update_coding_stats, "fetch_solvedac", return_value={"solved": 48}), \
                 patch.object(update_coding_stats, "write_outputs") as publish, \
                 patch.object(sys, "argv", ["update_coding_stats.py"]), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(update_coding_stats.main(), 0)
            self.assertEqual(publish.call_args.args[1]["atcoder"]["rating"], 543)

    def test_class_badge_and_card_rendering(self):
        self.assertEqual(class_badge(0), "None")
        self.assertEqual(class_badge(3, "+"), "CLASS 3+")
        self.assertEqual(class_badge(5, "++"), "CLASS 5++")
        sample = {
            "atcoder": {
                "username": "ParkDM",
                "profile_url": "https://atcoder.jp/users/ParkDM",
                "rating": 587,
                "highest_rating": 691,
                "rank": 29770,
                "rated_contests": 9,
                "provisional": True,
                "history": [{"date": "2026-11-21", "rating": 587, "contest": "ABC", "place": 100}],
                "updated_at": "2026-12-04T07:00:00Z",
            },
            "solvedac": {
                "username": "parkdm378",
                "profile_url": "https://solved.ac/u/parkdm378",
                "tier": 7,
                "tier_name": "Silver IV",
                "rating": 341,
                "solved": 48,
                "class": 0,
                "class_decoration": "",
                "current_streak": 12,
                "max_streak": 12,
                "top_rated_count": 48,
                "tier_counts": {
                    "Bronze": 13,
                    "Silver": 33,
                    "Gold": 2,
                    "Platinum": 4,
                    "Diamond": 1,
                    "Ruby": 0,
                },
                "updated_at": "2026-12-04T07:00:00Z",
            },
        }
        cards = render_cards(sample)
        self.assertIn("solvedac.svg", cards)
        self.assertIn("solvedac-tablet.svg", cards)
        self.assertIn("Silver IV", cards["solvedac.svg"])
        self.assertIn("Rating 341", cards["solvedac.svg"])
        self.assertIn("Bronze 13", cards["solvedac.svg"])
        self.assertIn("Platinum 4", cards["solvedac.svg"])
        self.assertIn("Diamond 1", cards["solvedac.svg"])
        self.assertIn("Ruby 0", cards["solvedac.svg"])
        self.assertIn('>B</tspan><tspan fill="#EEF4FC" font-weight="500"> 13</tspan>', cards["solvedac.svg"])
        self.assertIn('>P</tspan><tspan fill="#EEF4FC" font-weight="500"> 4</tspan>', cards["solvedac.svg"])
        self.assertIn('>D</tspan><tspan fill="#EEF4FC" font-weight="500"> 1</tspan>', cards["solvedac.svg"])
        self.assertIn('opacity="0.45"><tspan fill="#FF7EA0" font-weight="700">R</tspan><tspan fill="#B6C5D6" font-weight="400"> 0</tspan>', cards["solvedac.svg"])
        self.assertIn('>P</tspan><tspan fill="#EEF4FC" font-weight="500"> 4</tspan>', cards["coding-tablet.svg"])
        self.assertIn('fill="#C4D4E4" font-size="48" font-weight="600" text-anchor="start">Silver IV', cards["solvedac.svg"])
        self.assertNotIn("#FF9EA8", cards["solvedac.svg"])
        self.assertIn('fill="#D49160" font-size="52" font-weight="600" text-anchor="start">587', cards["atcoder.svg"])
        self.assertNotIn("#9EC5FF", cards["atcoder.svg"])
        sample["solvedac"]["updated_at"] = "2026-12-03T06:00:00Z"
        block = readme_block(sample)
        self.assertIn("atcoder.svg?v=20261204T070000Z-clean2", block)
        self.assertIn("solvedac.svg?v=20261203T060000Z-clean2", block)

    def test_atcoder_rating_color_mapping(self):
        self.assertEqual(atcoder_color(None), "#9AA8B8")
        self.assertEqual(atcoder_color(0), "#B0BEC5")
        self.assertEqual(atcoder_color(399), "#B0BEC5")
        self.assertEqual(atcoder_color(400), "#D49160")
        self.assertEqual(atcoder_color(610), "#D49160")
        self.assertEqual(atcoder_color(800), "#7CE09B")
        self.assertEqual(atcoder_color(1200), "#6CDCE8")
        self.assertEqual(atcoder_color(1600), "#8AB8FF")
        self.assertEqual(atcoder_color(2000), "#FFE580")
        self.assertEqual(atcoder_color(2400), "#FFB067")
        self.assertEqual(atcoder_color(2800), "#FF7E8A")

    def test_solvedac_tier_color_mapping(self):
        self.assertEqual(tier_color(0), "#9AA8B8")
        self.assertEqual(tier_color(1), "#E5A97C")
        self.assertEqual(tier_color(5), "#E5A97C")
        self.assertEqual(tier_color(6), "#C4D4E4")
        self.assertEqual(tier_color(7), "#C4D4E4")
        self.assertEqual(tier_color(11), "#FFE599")
        self.assertEqual(tier_color(16), "#7CECC4")
        self.assertEqual(tier_color(21), "#7AD7FF")
        self.assertEqual(tier_color(26), "#FF7EA0")
        self.assertEqual(tier_color(31), "#C9A3FF")

    def test_fetch_solvedac_uses_api_v4_when_credentials_configured(self):
        hist = [0, 1, 1, 2, 4, 5, 11, 14, 10, 9, 5, 4, 2] + [0] * 18
        api_json = json.dumps({
            "handle": "parkdm378",
            "tier": 9,
            "rating": 579,
            "solvedCount": 68,
            "class": 2,
            "classPlus": False,
            "classStar": False,
            "classStars": False,
            "currentStreak": 17,
            "maxStreak": 17,
            "ratingProblemsHistogram": hist,
        })
        with patch.dict("os.environ", {"SOLVEDAC_CLIENT_ID": "cid_123", "SOLVEDAC_CLIENT_SECRET": "csec_456"}, clear=False), \
             patch.object(update_coding_stats, "request", return_value=api_json) as mocked:
            result = update_coding_stats.fetch_solvedac()
        self.assertEqual(mocked.call_args.args[0], "https://solved.ac/api/v4/users/parkdm378")
        self.assertEqual(
            mocked.call_args.kwargs["extra_headers"],
            {"Accept": "application/json", "x-client-id": "cid_123", "x-client-secret": "csec_456"},
        )
        self.assertEqual(result["tier_name"], "Silver II")
        self.assertEqual(result["class"], 2)

        with patch.dict("os.environ", {"SOLVEDAC_CLIENT_ID": "cid_only", "SOLVEDAC_CLIENT_SECRET": ""}, clear=False):
            with self.assertRaisesRegex(ValueError, "must be set together"):
                update_coding_stats.fetch_solvedac()


if __name__ == "__main__":
    unittest.main()
