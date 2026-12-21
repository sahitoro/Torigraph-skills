# Torigraph-skills

Agent skills and a small Python library for producing publication-style scientific figures with
[ToriGraph](#about-torigraph), in two house styles:

| Style | Skill | Python API | Look |
|---|---|---|---|
| KaleidaGraph | [`torigraph-kaleida`](skills/torigraph-kaleida/SKILL.md) | `torigraph_skills.kaleida` | Arial 14 pt, 4-side box, black/red/blue palette, 298.6 x 238.5 px frame, Jablonski / energy-level diagrams |
| MATLAB | [`torigraph-matlab`](skills/torigraph-matlab/SKILL.md) | `torigraph_skills.matlab` | R2014b+ `colororder`, Helvetica/Arial 11 pt, subtle grid, 4:3 (560 x 420 px) |

| KaleidaGraph style | MATLAB style |
|---|---|
| ![kaleida](docs/kaleida-example.png) | ![matlab](docs/matlab-example.png) |

Each style writes **PNG, SVG and editable PowerPoint OLE (`.pptx`)**. When ToriGraph is not installed,
the same API falls back to matplotlib (PNG/SVG, and a static-image `.pptx` if `python-pptx` is present).

## Install

```bash
pip install "git+https://github.com/sahitoro/Torigraph-skills.git#egg=torigraph-skills[pptx]"
```

### Use as agent skills

Copy (or symlink) the folders under `skills/` into your agent's skills directory
(for example `~/.claude/skills/`, `~/.codex/skills/` or `~/.agents/skills/`).
The skills call the `torigraph_skills` package, so install it as above.

## Python API

```python
from torigraph_skills import plot_kaleida, plot_matlab, plot_energy_diagram

series = [{"label": "sin", "x": xs, "y": ys}]
plot_kaleida(series, xlabel="Wavelength (nm)", ylabel="Absorbance",
             png_path="fig.png", svg_path="fig.svg", pptx_path="fig.pptx")
plot_matlab(series, xlabel="Time (s)", ylabel="Amplitude (V)", png_path="fig_matlab.png")
```

`result["backend_used"]` is `"torigraph"` or `"matplotlib"`. Pass `backend="matplotlib"` to force the fallback.

## CLI

```bash
torigraph-kaleida job.json
torigraph-matlab  job.json
```

`job.json` accepts inline `series` or `csv` + `x` + `y`, axis labels/limits, `annotations`, `arrows`,
output paths and `backend`. See each `SKILL.md` for the full field list.

## About ToriGraph

ToriGraph (headless plotting app with an editable PowerPoint OLE server) is **not included** in this repository.
Point the library to an installation with `TORIGRAPH_HOME` (folder containing `app\ToriGraph.exe`),
or `TORIGRAPH_EXE` / `TORIGRAPH_SDK`. On Windows the OLE registration (`ToriGraph.Graph.1`) is also detected automatically.
PowerPoint OLE size normalization (`finalize_pptx=True`) additionally requires desktop PowerPoint and `pywin32`
(`pip install "torigraph-skills[powerpoint]"`).

## Development

```bash
pip install -e ".[test,pptx]"
pytest
```

## 概要（日本語）

ToriGraph で KaleidaGraph 風・MATLAB 風の論文向け図を作る 2 つのスキルと、共通の Python ライブラリです。
ToriGraph 本体は同梱していません。未導入の環境では matplotlib に自動でフォールバックします。
