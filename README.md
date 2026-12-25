# DatelineBoxForge

**Split WGS84 longitude/latitude bounding boxes for spatial queries.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Implement east-less-than-west antimeridian bounds, return non-wrapping boxes and rectangular spherical area. Reference RFC 7946 https://www.rfc-editor.org/rfc/rfc7946.html section 5.2.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
datelineboxforge examples/clean.json
datelineboxforge examples/flagged.json --json
```

Or run without installing: `python datelineboxforge.py examples/clean.json`.

## Input contract

bbox [west,south,east,north] in degrees, max_area_km2 >=0. Explicit 180/-180 endpoints. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from datelineboxforge import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
boxes: 2
width_degrees: 20.0
crosses_dateline: True
area_km2: 2469731.705912736
exit: 0
```
### Flagged fixture

```text
boxes: 1
width_degrees: 340.0
crosses_dateline: False
area_km2: 41985439.00051651
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Spherical approximation (radius 6371.0088 km), not ellipsoidal geodesic or polygon area. Equal endpoints interpreted zero width, [-180,180] global width.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
