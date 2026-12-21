---
name: torigraph-matlab
description: "Create MATLAB R2014b+/R2024+ style publication and engineering plots (default 7-color colororder, Helvetica/Arial 11-12 pt typography, 4-side box frame, subtle #D9D9D9 grid, 1.5 pt curves, clean top-right framed legend, 4:3 / 560x420 px aspect ratio) using headless ToriGraph for PNG/SVG/editable PowerPoint OLE (.pptx) export, with seamless matplotlib fallback. Make sure to use this skill whenever the user asks for MATLAB-style figures, MATLAB colororder plots, gridded 4-side boxed engineering plots, or editable ToriGraph PPTX figures in MATLAB aesthetics."
---

# ToriGraph MATLAB-Style Plotting (`torigraph-matlab`)

Produce clean MATLAB R2014b+/R2024+ default-style figures via headless **ToriGraph** (PNG, SVG, and editable PowerPoint OLE `.pptx`) with automatic **matplotlib** fallback.

## Aesthetic Preset (`preset_matlab.json`, bundled in the package)

- **Color order (`colororder`)**: `["#0072BD", "#D95319", "#EDB120", "#7E2F8E", "#77AC30", "#4DBEEE", "#A2142F"]`
- **Typography**: `Helvetica` (with `Arial` fallback on Windows), `11 pt` tick/axis numbers, `12 pt` axis labels, `10 pt` legend
- **Aspect ratio & dimensions**: `4:3` (`560 x 420` px overall figure, `434.0 x 342.3` px plot frame)
- **Frame & Grid**: 4-sided box (`box on`, inward ticks, top/right tick labels hidden), subtle `#D9D9D9` major grid (`grid on`)
- **Curves & Legend**: `1.5 pt` curves, framed top-right legend (`legend(..., 'Location', 'northeast')`)

## Setup

```bash
pip install "torigraph-skills[pptx] @ git+https://github.com/sahitoro/Torigraph-skills.git"   # matplotlib fallback + static PPTX embedding
```

ToriGraph itself (the headless plotting app with native editable PowerPoint OLE export) is **not** bundled. To use it, point the library at your installation with one of:

- `TORIGRAPH_HOME` — folder containing `app\ToriGraph.exe` (and `scripts\ole_common.py` / `tgbridge.py` if available)
- `TORIGRAPH_EXE` / `TORIGRAPH_SDK` — explicit paths to `ToriGraph.exe` and its bundled `python` SDK folder

When ToriGraph cannot be found, `backend="auto"` falls back to matplotlib automatically (`result["backend_used"]` tells you which one ran).

## Quick Start with `torigraph_skills.matlab`

### 1. Python API

```python
import numpy as np
from torigraph_skills.matlab import plot_matlab

x = np.linspace(0, 10, 200)
result = plot_matlab(
    series=[
        {"label": "sin(x)", "x": x, "y": np.sin(x)},
        {"label": "cos(x)", "x": x, "y": np.cos(x)},
        {"label": "0.5 sin(2x)", "x": x, "y": 0.5 * np.sin(2 * x), "linestyle": "--"},
    ],
    xlabel="Time (s)",
    ylabel="Amplitude (V)",
    title="Damped Response",
    xlim=(0, 10),
    ylim=(-1.2, 1.2),
    grid=True,
    box=True,
    png_path="response_matlab.png",
    svg_path="response_matlab.svg",
    pptx_path="response_matlab.pptx",  # Editable ToriGraph OLE when ToriGraph runs
)
print(result["backend_used"], result["outputs"])
```

### 2. CLI Usage

```bash
torigraph-matlab job.json      # or: python -m torigraph_skills.matlab job.json
```

`job.json` supports either inline `series` or `csv` + `x` + `y`, plus `xlabel`, `ylabel`, `title`, `xlim`, `ylim`, `grid`, `box`, `legend_position`, `annotations`, `arrows`, `png_path`, `svg_path`, `pptx_path`, `backend` (`"auto"`, `"torigraph"`, or `"matplotlib"`), and `finalize_pptx`.

## ToriGraph Technical Notes

1. **96 dpi px vs pt (`pt * 4/3`)**: ToriGraph `set_curve_style` takes `line_width` and `ms` in 96 dpi pixels (`1.5 pt -> 2.0 px`). `torigraph_skills.matlab` converts automatically.
2. **Temporary Style Preset & `zoom=1.0` Reset**: Axis line width (`1 px`) and tick length (`5 px`) are applied through a temporary `app.save_style_preset` / `graph.apply_style_preset` / `app.delete_style_preset` sequence, immediately followed by `graph.set_page_size(..., unit="px", zoom=1.0, page_view=False)` and iterative frame fitting to `434.0 x 342.3` px (`4:3` frame) so PowerPoint OLE re-edits do not shrink the figure.
3. **`NaN` / `None` Breaks**: Missing values (`None` or `float("nan")`) break line segments in ToriGraph cleanly.
4. **PowerPoint OLE `finalize`**: First activation in desktop PowerPoint shrinks an SDK-embedded `ToriGraphOLE:` shape by ~4%. Pass `finalize_pptx=True` only when desktop PowerPoint COM normalization is desired and no other PowerPoint/KaleidaGraph GUI automation is running concurrently.
5. **Matplotlib Fallback**: When ToriGraph is unreachable or `backend="matplotlib"` is requested, `torigraph_skills.matlab` renders an exact `560 x 420` px (`4:3`) matplotlib figure at 300 dpi with the MATLAB 7-color `colororder`, `#D9D9D9` subtle grid, 4-side box frame, `1.5 pt` curves, and framed top-right legend (plus static PNG `.pptx` embedding if `python-pptx` is installed).
