<div align="center">

<img src="assets/banner.zh-CN.svg" alt="DatelineBoxForge · 跨越 ±180° 的四个相邻查询框" width="100%">

**沿日期变更线拆分 WGS84 查询框，限制每次请求的面积，同时核对完整区域的总面积。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/DatelineBoxForge/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

接口每次只接受一个由西向东的查询框。从**东经 170° 到西经 170°**，将经度从小到大排序会选中 **340°**。保留输入顺序，便能查询原本的 **20°** 窄带。

## 一分钟上手 · 日期变更线两侧分别满足接口配额

输入 `[170, -5, -170, 5]`，再设 `max_query_area_km2: 700000`。日期变更线两侧的区域各分为两条，共需 **4 次请求**。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python datelineboxforge.py examples/query_budget.json --json
```

[完整输入](examples/query_budget.json) · [完整报告](examples/query_budget.report.json) · 退出码 `0` · `details.query_boxes`

```json
[
  [170.0, -5.0, 175.0, 5.0],
  [175.0, -5.0, 180.0, 5.0],
  [-180.0, -5.0, -175.0, 5.0],
  [-175.0, -5.0, -170.0, 5.0]
]
```

每个请求都须满足正数单次配额。`details.query_areas_km2` 与 `query_boxes` 一一对应。总面积门槛 `max_area_km2` 仍按原始范围判断。经度分条不改变纬度边界。超过 10000 个查询框或经度精度不足时拒绝生成计划。全部面积沿用同一球面近似。

<img src="assets/demo.zh-CN.svg" alt="query_budget.json 的终端结果及退出码 0" width="100%">

## 为什么用 DatelineBoxForge

- 小范围跨越日期变更线。
- 直接排序经度选中了长弧。
- 查询面积超出预算。

<img src="assets/concept.zh-CN.svg" alt="跨越 ±180° 的四个相邻查询框" width="100%">

中间的边界从 +180° 换成 −180°，两个坐标指向同一条经线。每条经度跨度为 5°，面积都低于 700000 平方千米。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python datelineboxforge.py examples/clean.json
python -m pip install .
datelineboxforge examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
datelineboxforge examples/flagged.json
```

## 工作原理

按 [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946.html) 第 5.2 节，东界经度小于西界经度表示跨越反子午线。在 ±180° 拆分区间并略去零宽片段。经度端点相同表示零宽，西界 −180°、东界 180° 表示覆盖全部经度。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "boxes": 2,
  "width_degrees": 20.0,
  "crosses_dateline": true,
  "area_km2": 2469731.705912736
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
datelineboxforge examples/clean.json --json > report.json
```

## 输入与输出

`bbox` 按 `[west, south, east, north]` 的顺序给出，单位为度。经度必须位于 [−180, 180]，纬度须满足 `−90 ≤ south ≤ north ≤ 90`。用非负的 `max_area_km2` 限制整个矩形的面积。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `bbox` | 数组 (4) | 数组 (4) |
| `max_area_km2` | `3000000` | `3000000` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `boxes` | `2` | `1` |
| `width_degrees` | `20.0` | `340.0` |
| `crosses_dateline` | `true` | `false` |
| `area_km2` | `2469731.705912736` | `41985439.00051651` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
datelineboxforge [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

面积按半径 6,371.0088 千米的球面近似计算经纬度矩形。用半角公式计算极区窄带。北纬 89.9999995° 至北极的整圈极冠面积约为 9.71 × 10⁻⁹ 平方千米，单次上限为 10⁻⁹ 平方千米时需发出十次请求。椭球精测或任意多边形面积计算需另用相应方法。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
