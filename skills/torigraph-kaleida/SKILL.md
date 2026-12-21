---
name: torigraph-kaleida
description: "Create KaleidaGraph-style publication scientific plots (XY curves, scatter plots, UV-Vis/PL/XRD spectra, and NaN-broken Jablonski/energy diagrams with annotations and arrows) using headless ToriGraph with editable PowerPoint OLE (.pptx), PNG, and SVG export—or clean matplotlib fallback when ToriGraph is unavailable. Make sure to use this skill whenever the user asks for KaleidaGraph-style figures, ToriGraph plotting, editable PowerPoint OLE graph embedding, tgbridge.py workflows, or Jablonski/energy-level diagrams in the lab's KaleidaGraph preset."
---

# ToriGraph KaleidaGraph-Style Plotting (`torigraph-kaleida`)

Produce KaleidaGraph 4.5J-matched scientific figures via headless **ToriGraph** (with native editable PowerPoint OLE `.pptx`, 300 dpi PNG, and SVG export) and automatic **matplotlib** fallback when ToriGraph is unavailable.

## Setup

```bash
pip install "torigraph-skills[pptx] @ git+https://github.com/sahitoro/Torigraph-skills.git"   # matplotlib fallback + static PPTX embedding
```

ToriGraph itself (the headless plotting app with native editable PowerPoint OLE export) is **not** bundled. To use it, point the library at your installation with one of:

- `TORIGRAPH_HOME` — folder containing `app\ToriGraph.exe` (and `scripts\ole_common.py` / `tgbridge.py` if available)
- `TORIGRAPH_EXE` / `TORIGRAPH_SDK` — explicit paths to `ToriGraph.exe` and its bundled `python` SDK folder

When ToriGraph cannot be found, `backend="auto"` falls back to matplotlib automatically (`result["backend_used"]` tells you which one ran).

## Adopted Preset (`preset_kg.json`, bundled in the package)

- **Frame size**: `298.6 x 238.5` px (`3.103 x 2.477` in at 96 dpi + 2 px canvas offset)
- **Typography**: `Arial` (Japanese text maps to `MS UI Gothic`; Greek letters and superscripts render directly), `14 pt`
- **Curves**: `1.44 pt` line width, `8.1 pt` hollow markers, solid `"-"` default linestyle
- **Colors**: `["#000000", "#ff0705", "#206bff", "#008011", "#f0660f", "#9816d4"]`
- **Frame & Ticks**: 4-sided box (`box_inward`), `axis_line_px = 1`, `major_tick_px = 6`, `minor_ticks = 0`, top/right ticks and labels hidden

## Quick Start with `torigraph_skills.kaleida`

### 1. XY / Spectral Plot (PNG, SVG, and Editable PowerPoint `.pptx`)

```python
from torigraph_skills.kaleida import plot_kaleida

result = plot_kaleida(
    series=[
        {"label": "Complex 1", "x": wavelengths, "y": abs1, "color": "#000000", "linestyle": "-"},
        {"label": "Complex 2", "x": wavelengths, "y": abs2, "color": "#ff0705", "linestyle": "--"},
    ],
    xlabel="Wavelength (nm)",
    ylabel="Absorbance",
    xlim=(350, 750),
    ylim=(0, 1.2),
    annotations=[{"text": "λ_max = 520 nm", "x": 520, "y": 1.02}],
    arrows=[{"x1": 520, "y1": 0.99, "x2": 520, "y2": 0.95}],
    png_path="spectrum.png",
    svg_path="spectrum.svg",
    pptx_path="spectrum.pptx",   # Editable ToriGraph OLE object when ToriGraph runs
    finalize_pptx=False,       # Set True only when desktop PowerPoint COM normalization is safe
)
print(result["backend_used"], result["outputs"])
```

### 2. Energy / Jablonski Diagram (`NaN`-Broken Segments)

Missing values (`None` / `float("nan")`) break line segments in ToriGraph. Use `plot_energy_diagram()` to draw horizontal electronic state levels and dashed/arrowed transitions in one figure:

```python
from torigraph_skills.kaleida import plot_energy_diagram

result = plot_energy_diagram(
    states=[
        {"name": "S0", "x": 0.0, "energy": 0.00, "width": 0.55, "color": "#000000", "label": "S₀ (0.00 eV)"},
        {"name": "S1", "x": 0.0, "energy": 2.85, "width": 0.55, "color": "#206bff", "label": "S₁ (2.85 eV)"},
        {"name": "T1", "x": 1.2, "energy": 1.92, "width": 0.55, "color": "#ff0705", "label": "T₁ (1.92 eV)"},
    ],
    transitions=[
        {"from": "S0", "to": "S1", "label": "Abs", "color": "#206bff", "linestyle": "-"},
        {"from": "S1", "to": "T1", "label": "ISC", "color": "#008011", "linestyle": "--"},
    ],
    ylabel="Energy (eV)",
    ylim=(-0.3, 3.3),
    png_path="jablonski.png",
    pptx_path="jablonski.pptx",
)
```

### 3. CLI Usage

```bash
torigraph-kaleida job.json      # or: python -m torigraph_skills.kaleida job.json
```

Where `job.json` accepts either `series` (inline arrays or `csv` + `x` + `y`) or `states` + `transitions`, plus `xlabel`, `ylabel`, `xlim`, `ylim`, `annotations`, `arrows`, `png_path`, `svg_path`, `pptx_path`, `backend` (`"auto"`, `"torigraph"`, or `"matplotlib"`), and `finalize_pptx`.

### 4. Using `tgbridge.py` Directly for CSV Decks & Existing-Deck Updates

When working with CSV tables or updating a single named shape inside an existing `.pptx` deck without touching other slides:

```bash
python "%TORIGRAPH_HOME%\tgbridge.py" job.json
```

Example `job.json` for `tgbridge.py`:

```json
{
  "output": "report_v2.pptx",
  "backend": "torigraph",
  "update": {"deck": "report.pptx", "slide": 4, "shape": "Spectrum"},
  "figures": [
    {
      "csv": "data.csv",
      "x": "Wavelength",
      "y": ["Complex 1", "Complex 2"],
      "xlim": [400, 850],
      "styles": [
        {"color": "#000000", "linewidth": 1.44, "linestyle": "-"},
        {"color": "#ff0705", "linewidth": 1.44, "linestyle": "--", "marker": "o", "markersize": 8.1}
      ]
    }
  ]
}
```

`tgbridge.py` never overwrites existing `.pptx` outputs or mutates input decks, verifies curve counts/point counts/axis limits, and supports `{"qpc": "plot.qpc"}` with `"backend": "kaleidagraph"` for KaleidaGraph Bridge passthrough.

## Critical ToriGraph Gotchas (Must Preserve)

1. **96 dpi px vs pt (`pt * 4/3`)**: ToriGraph `set_curve_style` expects `line_width` and `ms` in **96 dpi pixels**, not points. Always convert with `round(pt * 4 / 3, 2)`. For hollow symbols (`symbol_hollow=True`), pass `ms=round((markersize_pt - 1.3) * 4 / 3)` to match KaleidaGraph's effective outer size.
2. **Temporary Style Preset for Axis Line & Tick Length**: `axis_line_px` (`1`) and `major_tick_px` (`6`) are not exposed on `graph.set_axis`. Register a temporary preset via `session.call("app.save_style_preset", ...)`, apply it with `graph.apply_style_preset(...)`, and delete it in a `finally` block via `session.call("app.delete_style_preset", ...)`.
3. **Mandatory `zoom=1.0` Reset & Frame Fitting**: `apply_style_preset` leaves a `1.6x` page zoom and millimeter units behind. Immediately reset with:
   ```python
   session.call("graph.set_page_size", graph=graph.name, width=520, height=520, unit="px", zoom=1.0, page_view=False)
   ```
   If `zoom=1.0` is omitted, OLE re-editing shrinks the figure again. Also call `graph.set_aspect_ratio(w / h, keep=False)` before iteratively fitting `canvas_rect_px` to `preset_kg.json`'s `frame_px` (`[298.6, 238.5]`), and place the legend (`avoid_data` / `top_right`) *after* frame fitting.
4. **`NaN` / `None` Line Breaks**: Missing values (`None` or `float("nan")`) break curve lines cleanly in ToriGraph. Never drop `None` separators when building discontinuous segments or Jablonski levels.
5. **PowerPoint OLE `finalize` Step**: When PowerPoint first activates an SDK-embedded `ToriGraphOLE:` shape, PowerPoint adopts the server extent and shrinks the shape by ~4% around its center. Calling `finalize(pptx)` (via `win32com.client` + `%TORIGRAPH_HOME%\scripts\ole_common.normalize`) briefly opens and closes each OLE editor window (no keyboard/mouse input) and restores `Left`/`Top`/`Width`/`Height` so future edits keep exact size. Skip (`finalize=False`) when desktop PowerPoint is unavailable or another GUI automation task is active.
6. **Known Residual Differences vs KaleidaGraph (300 dpi)**: Axis-to-tick-label gap (`8 -> 33` px), hollow marker stroke (`1 -> 6` px; `line_width` does not change marker outline width), integer tick formatting (`1 -> 1.0`), and dash spacing cannot be matched further. Preset targets KaleidaGraph PNG export (note that KaleidaGraph slide OLE objects look slightly thinner than PNG).
7. **Font Substitution**: Latin characters render as `Arial`, Japanese characters as `MS UI Gothic`; Greek symbols and superscripts render properly.
