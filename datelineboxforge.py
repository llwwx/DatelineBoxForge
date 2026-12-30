"""Split WGS84 longitude/latitude bounding boxes for spatial queries."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "DatelineBoxForge"
TAGLINE = "Split WGS84 longitude/latitude bounding boxes for spatial queries."


def _area(width, south, north):
    # sin(north) - sin(south) loses thin polar bands to cancellation.
    # Measure the midpoint from the closer pole before averaging.
    pole = 90.0 if south + north >= 0 else -90.0
    colatitude = (abs(pole - south) + abs(pole - north)) / 2
    band = 2 * math.sin(math.radians((north - south) / 2)) * math.sin(math.radians(colatitude))
    return 6371.0088**2 * math.radians(width) * band


def _query_plan(boxes, limit):
    """Split each non-wrapping interval in longitude, sharing exact boundaries."""
    if limit <= 0:
        raise ValueError("max_query_area_km2 must be positive")
    plan = []
    areas = []
    for west, south, east, north in boxes:
        area = _area(east - west, south, north)
        ratio = area / limit
        if not math.isfinite(ratio):
            raise ValueError("query plan exceeds 10000 boxes")
        # Check the quotient directly so area / (area / n) rounding up
        # by one floating-point step does not force an extra request.
        count = max(1, math.floor(ratio))
        if area / count > limit:
            count += 1
        while len(plan) + count <= 10000:
            edges = [west + (east - west) * i / count for i in range(count)] + [east]
            widths = [b - a for a, b in zip(edges, edges[1:], strict=False)]
            if min(widths) <= 0:
                raise ValueError("query interval below longitude precision")
            if min(widths) == max(widths):
                pieces = [area / count] * count
            else:
                pieces = [_area(width, south, north) for width in widths]
            if max(pieces) <= limit:
                plan.extend([edges[i], south, edges[i + 1], north] for i in range(count))
                areas.extend(pieces)
                break
            # A rounded boundary can put one piece just over an exact limit.
            count += 1
        else:
            raise ValueError("query plan exceeds 10000 boxes")
    return plan, areas


def analyze(data, base_dir):
    if not isinstance(data["bbox"], list) or len(data["bbox"]) != 4:
        raise ValueError("bbox must contain west, south, east, north")
    w, s, e, n = map(num, data["bbox"])
    cap = num(data["max_area_km2"])
    if not (-180 <= w <= 180 and -180 <= e <= 180 and -90 <= s <= n <= 90 and cap >= 0):
        raise ValueError("invalid WGS84 bbox")
    cross = w > e
    boxes = [[w, s, 180.0, n], [-180.0, s, e, n]] if cross else [[w, s, e, n]]
    boxes = [b for b in boxes if b[2] > b[0]]
    width = sum(b[2] - b[0] for b in boxes)
    area = _area(width, s, n)
    details = {}
    if "max_query_area_km2" in data:
        boxes, areas = _query_plan(boxes, num(data["max_query_area_km2"]))
        details["query_areas_km2"] = areas
    details["query_boxes"] = boxes
    return report(
        area <= cap,
        {"boxes": len(boxes), "width_degrees": width, "crosses_dateline": cross, "area_km2": area},
        details,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
