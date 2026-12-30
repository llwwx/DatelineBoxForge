"""Regressions for query budget."""

import json
import math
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

    def test_polar_caps_remain_nonzero_and_split_into_ten_queries(self):
        edge = 89.9999995
        radius = 6371.0088
        expected = 4 * math.pi * radius**2 * math.sin(math.radians(90 - edge) / 2) ** 2
        for south, north in [(edge, 90), (-90, -edge)]:
            with self.subTest(south=south):
                data = {
                    "bbox": [-180, south, 180, north],
                    "max_area_km2": 0,
                    "max_query_area_km2": 1e-9,
                }
                result = analyze(data, ROOT)
                self.assertFalse(result["ok"])
                self.assertTrue(
                    math.isclose(result["summary"]["area_km2"], expected, rel_tol=1e-13)
                )
                self.assertEqual(result["summary"]["boxes"], 10)
                pieces = result["details"]["query_boxes"]
                amounts = result["details"]["query_areas_km2"]
                self.assertEqual(pieces[0][0], -180)
                self.assertEqual(pieces[-1][2], 180)
                for i, piece in enumerate(pieces):
                    self.assertEqual(piece[1::2], [south, north])
                    self.assertLess(piece[0], piece[2])
                    if i:
                        self.assertEqual(pieces[i - 1][2], piece[0])
                self.assertTrue(all(0 < size <= 1e-9 for size in amounts))
                self.assertTrue(math.isclose(math.fsum(amounts), expected, rel_tol=1e-13))

    def test_exact_subdivision_at_inclusive_limits(self):
        for south, north in [(-5, 5), (89.9999995, 90), (-90, -89.9999995)]:
            data = {"bbox": [-180, south, 180, north], "max_area_km2": 1e10}
            area = analyze(data, ROOT)["summary"]["area_km2"]
            self.assertGreater(area, 0)
            cap = area / 10
            result = analyze(dict(data, max_query_area_km2=cap, max_area_km2=area), ROOT)
            self.assertTrue(result["ok"])
            self.assertEqual(result["summary"]["boxes"], 10)
            self.assertTrue(all(0 < s <= cap for s in result["details"]["query_areas_km2"]))

    def test_next_representable_latitude_is_distinct_from_the_pole(self):
        edge = math.nextafter(90.0, 0)
        data = {"bbox": [0, edge, 1, 90], "max_area_km2": 0}
        self.assertFalse(analyze(data, ROOT)["ok"])
        self.assertTrue(analyze(dict(data, bbox=[0, 90, 1, 90]), ROOT)["ok"])
