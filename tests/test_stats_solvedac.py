"""Contract tests using an official public solved.ac SSR profile snapshot observed 2026-12-04."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from stats_solvedac import parse_solvedac, parse_solvedac_api_v4, tier_name


def _make_html(
    *,
    handle="parkdm378",
    tier=7,
    rating=341,
    solved=48,
    user_class=0,
    class_plus="!1",
    class_stars="!1",
    current_streak=12,
    max_streak=12,
    histogram=None,
    meta_desc="parkdm378 사용자는 Silver IV, 레이팅 341이며 문제 48개를 풀었습니다.",
):
    if histogram is None:
        histogram = [0, 1, 1, 2, 4, 5, 11, 10, 5, 6, 1, 1, 1] + [0] * 18
    hist_js = ",".join(str(x) for x in histogram)
    meta = f'<meta name="description" content="{meta_desc}"/>' if meta_desc is not None else ""
    return (
        f'<!DOCTYPE html><html lang="ko"><head>{meta}</head><body>'
        '<script class="$tsr" id="$tsr-stream-barrier" type="text/javascript">'
        '$_TSR.router=($R=>$R[0]={matches:$R[1]=[$R[2]={l:$R[22]={'
        f'id:456680,handle:"{handle}",tier:{tier},'
        f'class:{user_class},classPlus:{class_plus},classStar:{class_stars},classStars:{class_stars},'
        f'bio:"hello \\"world\\"",rating:{rating},ratingProblemsHistogram:$R[28]=[{hist_js}],'
        f'solvedCount:{solved},maxStreak:{max_streak},currentStreak:{current_streak}'
        '}}]})($R["tsr"]);</script></body></html>'
    )


class SolvedAcParserTests(unittest.TestCase):
    def test_official_snapshot_parses_all_fields_accurately(self):
        html = _make_html()
        self.assertEqual(
            parse_solvedac(html, "parkdm378"),
            {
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
                    "Platinum": 0,
                    "Diamond": 0,
                    "Ruby": 0,
                },
            },
        )

    def test_tier_name_boundaries(self):
        self.assertEqual(tier_name(0), "Unrated")
        self.assertEqual(tier_name(1), "Bronze V")
        self.assertEqual(tier_name(5), "Bronze I")
        self.assertEqual(tier_name(7), "Silver IV")
        self.assertEqual(tier_name(11), "Gold V")
        self.assertEqual(tier_name(16), "Platinum V")
        self.assertEqual(tier_name(25), "Diamond I")
        self.assertEqual(tier_name(30), "Ruby I")
        self.assertEqual(tier_name(31), "Master")
        for bad in (-1, 32, True, "7", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tier_name(bad)

    def test_class_decorations_and_high_tier_counts(self):
        hist = [0] * 31
        hist[1] = 10
        hist[6] = 20
        hist[11] = 30
        hist[16] = 5
        hist[21] = 3
        hist[26] = 1
        html = _make_html(
            tier=16,
            rating=1600,
            solved=120,
            user_class=4,
            class_plus="!0",
            class_stars="!1",
            current_streak=20,
            max_streak=45,
            histogram=hist,
            meta_desc="parkdm378 사용자는 Platinum V, 레이팅 1,600이며 문제 120개를 풀었습니다.",
        )
        result = parse_solvedac(html, "parkdm378")
        self.assertEqual(result["tier_name"], "Platinum V")
        self.assertEqual(result["class"], 4)
        self.assertEqual(result["class_decoration"], "+")
        self.assertEqual(
            result["tier_counts"],
            {"Bronze": 10, "Silver": 20, "Gold": 30, "Platinum": 5, "Diamond": 3, "Ruby": 1},
        )
        self.assertEqual(result["top_rated_count"], 69)

        html_stars = _make_html(
            tier=16,
            rating=1600,
            solved=120,
            user_class=4,
            class_plus="!0",
            class_stars="!0",
            histogram=hist,
            meta_desc=None,
        )
        self.assertEqual(parse_solvedac(html_stars, "parkdm378")["class_decoration"], "++")

    def test_zero_values_remain_explicit_zero(self):
        html = _make_html(
            tier=0,
            rating=0,
            solved=0,
            user_class=0,
            current_streak=0,
            max_streak=0,
            histogram=[0] * 31,
            meta_desc="parkdm378 사용자는 Unrated, 레이팅 0이며 문제 0개를 풀었습니다.",
        )
        result = parse_solvedac(html, "parkdm378")
        self.assertEqual(result["tier"], 0)
        self.assertEqual(result["tier_name"], "Unrated")
        self.assertEqual(result["rating"], 0)
        self.assertEqual(result["solved"], 0)
        self.assertEqual(result["current_streak"], 0)

    def test_invalid_handle_missing_barrier_and_conflicts_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_solvedac(_make_html(), "other_user")
        with self.assertRaises(ValueError):
            parse_solvedac("<html><body>no barrier</body></html>", "parkdm378")
        with self.assertRaises(ValueError):
            parse_solvedac(_make_html(current_streak=15, max_streak=10, meta_desc=None), "parkdm378")
        with self.assertRaises(ValueError):
            parse_solvedac(_make_html(solved=10, meta_desc=None), "parkdm378")  # histogram sum 48 > 10
        with self.assertRaises(ValueError):
            parse_solvedac(_make_html(histogram=[0] * 10, meta_desc=None), "parkdm378")
        with self.assertRaises(ValueError):
            parse_solvedac(
                _make_html(meta_desc="parkdm378 사용자는 Gold V, 레이팅 999이며 문제 48개를 풀었습니다."),
                "parkdm378",
            )

    def test_api_v4_json_payload_and_null_tier(self):
        hist = [0, 1, 1, 2, 4, 5, 11, 14, 10, 9, 5, 4, 2] + [0] * 18
        payload = {
            "id": 456680,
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
        }
        self.assertEqual(
            parse_solvedac_api_v4(payload, "parkdm378"),
            {
                "tier": 9,
                "tier_name": "Silver II",
                "rating": 579,
                "solved": 68,
                "class": 2,
                "class_decoration": "",
                "current_streak": 17,
                "max_streak": 17,
                "top_rated_count": 68,
                "tier_counts": {
                    "Bronze": 13,
                    "Silver": 49,
                    "Gold": 6,
                    "Platinum": 0,
                    "Diamond": 0,
                    "Ruby": 0,
                },
            },
        )
        unrated = {**payload, "tier": None, "rating": 0, "solvedCount": 0, "class": 0, "currentStreak": 0, "maxStreak": 0, "ratingProblemsHistogram": [0] * 31}
        self.assertEqual(parse_solvedac_api_v4(unrated, "parkdm378")["tier_name"], "Unrated")
        with self.assertRaises(ValueError):
            parse_solvedac_api_v4(["not", "a", "dict"], "parkdm378")
        with self.assertRaises(ValueError):
            parse_solvedac_api_v4({**payload, "handle": "wrong"}, "parkdm378")


if __name__ == "__main__":
    unittest.main()
