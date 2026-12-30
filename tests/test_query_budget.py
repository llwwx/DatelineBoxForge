"""Regressions for query budget."""

import json
import unittest
from pathlib import Path

from datelineboxforge import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="query_budget"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class QueryBudgetTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("query_budget.report"))
        self.assertEqual(data, example())

    def test_strips_are_gapless_and_under_cap(self):
        got = analyze(example(), ROOT)
        boxes = got["details"]["query_boxes"]
        self.assertEqual(
            [(v[0], v[2]) for v in boxes], [(170, 175), (175, 180), (-180, -175), (-175, -170)]
        )
        areas = got["details"]["query_areas_km2"]
        self.assertLessEqual(max(areas), 700000)
        self.assertAlmostEqual(sum(areas), got["summary"]["area_km2"])

    def test_splitting_cannot_hide_global_overage(self):
        got = analyze(dict(example(), max_area_km2=1), ROOT)
        self.assertFalse(got["ok"])
        self.assertEqual(got["summary"]["boxes"], 4)

    def test_polar_and_degenerate_cases(self):
        for box in [[-180, 82, 180, 90], [180, 10, -165, 13], [20, 0, 20, 2], [1, 1, 10, 1]]:
            got = analyze(dict(example(), bbox=box), ROOT)
            self.assertAlmostEqual(
                sum(got["details"]["query_areas_km2"]), got["summary"]["area_km2"]
            )
            self.assertTrue(all(v[0] < v[2] for v in got["details"]["query_boxes"]))

    def test_invalid_or_unrealistic_limits(self):
        for cap in [0, 1e-310, False, "7"]:
            with self.assertRaises(ValueError):
                analyze(dict(example(), max_query_area_km2=cap), ROOT)
        with self.assertRaises(ValueError):
            analyze(dict(example(), bbox={}), ROOT)
