<div align="center">

<img src="assets/banner.svg" alt="DatelineBoxForge · Four adjacent strips across ±180°" width="100%">

**Split WGS84 boxes at the dateline and fit each request under an area cap without losing the total-area check.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/DatelineBoxForge/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

Your API takes one west-to-east box per request. For a swath from **170°E to 170°W**, sorting the two longitudes would cover **340°**. Keep them in order to query the intended **20°**.

## One minute · Fit an API limit on both sides of the dateline

Pass `[170, -5, -170, 5]` with `max_query_area_km2: 700000`. Two halves at the dateline become **four requests**.

Run from the checkout with Python 3.11+. No install needed.

```bash
python datelineboxforge.py examples/query_budget.json --json
```

[Input](examples/query_budget.json) · [Full report](examples/query_budget.report.json) · Exit `0` · `details.query_boxes`

```json
[
  [170.0, -5.0, 175.0, 5.0],
  [175.0, -5.0, 180.0, 5.0],
  [-180.0, -5.0, -175.0, 5.0],
  [-175.0, -5.0, -170.0, 5.0]
]
```

Each request stays within the positive per-query cap. `details.query_areas_km2` aligns with `query_boxes`. The total-area policy `max_area_km2` still applies to the original footprint. Longitude strips preserve latitude limits. Plans over 10000 boxes or below representable longitude resolution are rejected. Areas use the same spherical approximation throughout.

<img src="assets/demo.svg" alt="query_budget.json · DatelineBoxForge terminal output and exit 0" width="100%">

## Why DatelineBoxForge?

- A narrow box spans the dateline.
- Sorting longitudes selects the long arc.
- A query area exceeds its budget.

<img src="assets/concept.svg" alt="Four adjacent strips across ±180°" width="100%">

The middle edge changes from +180° to −180°. Both coordinates mark the same meridian. Each 5° strip stays below 700000 km².

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python datelineboxforge.py examples/clean.json
python -m pip install .
datelineboxforge examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
datelineboxforge examples/flagged.json
```

## How it works

Following [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946.html) section 5.2, an eastern longitude smaller than the western one signals an antimeridian crossing. Split the interval at ±180° and omit zero-width pieces. Equal endpoints have zero width, while west −180° and east 180° span all longitudes.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from datelineboxforge import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_area_km2"] = 0
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "boxes": 2,
  "width_degrees": 20.0,
  "crosses_dateline": true,
  "area_km2": 2469731.705912736
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
datelineboxforge examples/clean.json --json > report.json
```

## Input and output

Provide `bbox` as `[west, south, east, north]` in degrees. Longitudes must lie in [−180, 180] and latitudes must satisfy `−90 ≤ south ≤ north ≤ 90`. Set a nonnegative `max_area_km2` for the whole rectangle.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `bbox` | array (4) | array (4) |
| `max_area_km2` | `3000000` | `3000000` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `boxes` | `2` | `1` |
| `width_degrees` | `20.0` | `340.0` |
| `crosses_dateline` | `true` | `false` |
| `area_km2` | `2469731.705912736` | `41985439.00051651` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
datelineboxforge [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Areas approximate a longitude–latitude rectangle on a sphere of radius 6,371.0088 km. A half-angle formula keeps narrow polar caps measurable. From 89.9999995°N to the North Pole, the full 360° cap covers about 9.71 × 10⁻⁹ km² and requires ten requests at 10⁻⁹ km² each. Use a separate method for ellipsoidal geodesy or arbitrary polygon areas.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
