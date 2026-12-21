"""Reusable KaleidaGraph-style scientific plotting helper via ToriGraph + matplotlib fallback."""

from __future__ import annotations

import csv
import json
import math
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

PX_PER_PT = 96.0 / 72.0  # ToriGraph line_width and ms use 96 dpi pixels
PACKAGE_DIR = Path(__file__).resolve().parent
DEFAULT_PRESET_PATH = PACKAGE_DIR / "presets" / "preset_kg.json"
# ToriGraph の配置先は環境変数 TORIGRAPH_HOME（app/ToriGraph.exe と scripts/ を含むフォルダ）で指定する。
# 未設定の場合は TORIGRAPH_EXE / TORIGRAPH_SDK、PATH、Windows レジストリの順に探索する。
_TORIGRAPH_HOME = os.environ.get("TORIGRAPH_HOME")
DEFAULT_TGBRIDGE_DIR = Path(_TORIGRAPH_HOME) if _TORIGRAPH_HOME else Path("<TORIGRAPH_HOME-unset>")
DEFAULT_TORIGRAPH_EXE = DEFAULT_TGBRIDGE_DIR / "app" / "ToriGraph.exe"


def load_preset(preset_path: Optional[Union[str, os.PathLike[str]]] = None) -> Dict[str, Any]:
    """Load the KaleidaGraph preset JSON."""
    path = Path(preset_path) if preset_path else DEFAULT_PRESET_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def _read_registry_torigraph_exe() -> Optional[Path]:
    if sys.platform != "win32":
        return None
    try:
        import winreg
    except ImportError:
        return None
    clsid = "{8E6B9541-3C74-4D28-A915-7D84E5A12001}"
    subkeys = (
        f"Software\\Classes\\CLSID\\{clsid}\\LocalServer32",
        f"Software\\Classes\\CLSID\\{clsid}\\ServerExecutable",
    )
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for subkey in subkeys:
            try:
                with winreg.OpenKey(root, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, None)
            except OSError:
                continue
            raw = str(val).strip().strip('"').split('"')[0]
            if raw.lower().endswith(".exe") and Path(raw).is_file():
                return Path(raw)
    return None


def discover_torigraph(
    exe_path: Optional[Union[str, os.PathLike[str]]] = None,
    sdk_path: Optional[Union[str, os.PathLike[str]]] = None,
) -> Tuple[Optional[Path], Optional[Path]]:
    """Locate ``ToriGraph.exe`` and its bundled Python SDK directory."""
    exe: Optional[Path] = None
    candidates: List[Optional[Union[str, os.PathLike[str]]]] = [
        exe_path,
        os.environ.get("TORIGRAPH_EXE"),
        shutil.which("ToriGraph.exe"),
        _read_registry_torigraph_exe(),
        DEFAULT_TORIGRAPH_EXE,
    ]
    for cand in candidates:
        if not cand:
            continue
        p = Path(cand).expanduser()
        if p.is_file():
            exe = p.resolve()
            break

    sdk: Optional[Path] = None
    sdk_candidates: List[Optional[Union[str, os.PathLike[str]]]] = [
        sdk_path,
        os.environ.get("TORIGRAPH_SDK"),
        (exe.parent / "python") if exe else None,
        DEFAULT_TORIGRAPH_EXE.parent / "python",
    ]
    for cand in sdk_candidates:
        if not cand:
            continue
        p = Path(cand).expanduser()
        if (p / "torigraph").is_dir():
            sdk = p.resolve()
            break

    return exe, sdk


def _ensure_torigraph_sdk(sdk_path: Optional[Path]) -> Any:
    if sdk_path is not None and str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
    import torigraph as tg

    return tg


def _sanitize_values(seq: Sequence[Any]) -> List[Optional[float]]:
    """Convert NaN/Inf/None entries to ``None`` so ToriGraph breaks segments cleanly."""
    out: List[Optional[float]] = []
    for item in seq:
        if item is None or item == "":
            out.append(None)
            continue
        try:
            val = float(item)
        except (TypeError, ValueError):
            out.append(None)
            continue
        out.append(val if math.isfinite(val) else None)
    return out


def _clean_name(text: str, fallback: str = "kg_plot") -> str:
    cleaned = re.sub(r"\W+", "_", text).strip("_")
    return (cleaned or fallback)[:30]


def _normalize_series(
    series: Sequence[Mapping[str, Any]],
    preset: Mapping[str, Any],
) -> List[Dict[str, Any]]:
    if not series:
        raise ValueError("At least one series is required.")
    colors = list(preset["colors"])
    normalized: List[Dict[str, Any]] = []
    for idx, item in enumerate(series):
        xs = _sanitize_values(item["x"])
        ys = _sanitize_values(item["y"])
        if len(xs) != len(ys):
            raise ValueError(f"Series {idx} has mismatched x ({len(xs)}) and y ({len(ys)}) lengths.")
        marker = item.get("marker")
        default_ls = "none" if marker else preset["linestyle"]
        normalized.append(
            {
                "label": str(item.get("label") or f"Series_{idx + 1}"),
                "x": xs,
                "y": ys,
                "color": str(item.get("color") or colors[idx % len(colors)]),
                "linewidth_pt": float(item.get("linewidth", item.get("linewidth_pt", preset["linewidth_pt"]))),
                "linestyle": str(item.get("linestyle", default_ls)),
                "marker": marker,
                "markersize_pt": float(item.get("markersize", item.get("markersize_pt", preset["markersize_pt"]))),
                "symbol_hollow": bool(item.get("symbol_hollow", True)),
            }
        )
    return normalized


def load_csv_series(
    csv_path: Union[str, os.PathLike[str]],
    x_col: str,
    y_cols: Sequence[str],
    styles: Optional[Sequence[Mapping[str, Any]]] = None,
    encoding: str = "utf-8-sig",
) -> List[Dict[str, Any]]:
    """Load CSV columns into a ``series`` list compatible with :func:`plot_kaleida`."""
    path = Path(csv_path).resolve(strict=True)
    with path.open("r", encoding=encoding, newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    if not rows:
        raise ValueError(f"CSV file has no data rows: {path}")
    xs = [row[x_col] for row in rows]
    style_list = list(styles) if styles else [{} for _ in y_cols]
    if len(style_list) != len(y_cols):
        raise ValueError("Length of styles must match y_cols.")
    out: List[Dict[str, Any]] = []
    for y_col, st in zip(y_cols, style_list):
        entry = {"label": y_col, "x": xs, "y": [row[y_col] for row in rows]}
        entry.update(st)
        out.append(entry)
    return out


def _apply_temporary_kg_preset(session: Any, graph: Any, preset: Mapping[str, Any]) -> None:
    ident = "kg_skill_temporary"
    size = float(preset["font_size"])
    session.call(
        "app.save_style_preset",
        id=ident,
        name=ident,
        frame_preset=0,
        axis_line_width=int(preset["axis_line_px"]),
        major_tick_len=int(preset["major_tick_px"]),
        minor_tick_len=int(preset["major_tick_px"]) // 2,
        font_family=preset["font_family"],
        axis_title_pt=size,
        tick_label_pt=size,
        legend_pt=size,
        format_isij_unit_slash=False,
        large_slide_layout=False,
    )
    try:
        graph.apply_style_preset(ident)
    finally:
        session.call("app.delete_style_preset", id=ident)
    # Mandatory zoom=1.0 reset so OLE re-edits do not shrink the object
    session.call(
        "graph.set_page_size",
        graph=graph.name,
        width=520,
        height=520,
        unit="px",
        zoom=1.0,
        page_view=False,
    )


def _fit_frame(graph: Any, target_px: Sequence[float], tries: int = 6) -> None:
    for _ in range(tries):
        info = graph.inspect()
        page = info["page"]
        zoom = page.get("zoom") or 1.0
        frame = [v / zoom for v in info["layers"][0]["canvas_rect_px"][2:]]
        error = [want - got for want, got in zip(target_px, frame)]
        if max(abs(e) for e in error) <= 0.6:
            return
        graph.set_page_size(page["width"] + error[0], page["height"] + error[1], unit="px")
        graph.fit_layers_to_page()


def finalize_pptx(
    pptx_path: Union[str, os.PathLike[str]],
    targets: Optional[set] = None,
) -> List[Tuple[str, float, float]]:
    """Open and close embedded ToriGraph OLE objects once via PowerPoint COM to lock size."""
    import win32com.client

    scripts_dir = DEFAULT_TGBRIDGE_DIR / "scripts"
    if scripts_dir.is_dir() and str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from ole_common import normalize

    app = win32com.client.Dispatch("PowerPoint.Application")
    deck = app.Presentations.Open(str(Path(pptx_path).resolve()), ReadOnly=0, WithWindow=-1)
    sizes: List[Tuple[str, float, float]] = []
    try:
        deck.Windows.Item(1).Activate()
        for slide in deck.Slides:
            for shape in slide.Shapes:
                wanted = (
                    (slide.SlideIndex, shape.Name) in targets
                    if targets is not None
                    else shape.Name.startswith("ToriGraphOLE:")
                )
                if wanted:
                    deck.Windows.Item(1).View.GotoSlide(slide.SlideIndex)
                    normalize(shape)
                    sizes.append((shape.Name, round(shape.Width, 1), round(shape.Height, 1)))
        deck.Save()
    finally:
        deck.Close()
    return sizes


def _build_torigraph_table_and_graph(
    session: Any,
    series: Sequence[Dict[str, Any]],
    graph_name: str,
    xlabel: str,
    ylabel: str,
) -> Any:
    shared_x = all(s["x"] == series[0]["x"] for s in series[1:])
    if shared_x:
        x_col = xlabel or "X"
        data: Dict[str, List[Optional[float]]] = {x_col: series[0]["x"]}
        y_cols: List[str] = []
        for idx, s in enumerate(series):
            cname = s["label"] if s["label"] != x_col and s["label"] not in data else f"Y{idx + 1}_{s['label']}"
            data[cname] = s["y"]
            y_cols.append(cname)
        table = session.create_table(
            data=data,
            name=f"{graph_name}_data",
            designations=["X"] + ["Y"] * len(y_cols),
        )
        return session.plot_xy(
            table,
            x_col,
            y_cols,
            graph_name=graph_name,
            style="scatter" if series[0]["marker"] else "line",
            xlabel=xlabel,
            ylabel=ylabel,
        )

    data = {}
    designations: List[str] = []
    pairs: List[Tuple[str, str]] = []
    for idx, s in enumerate(series):
        xc = f"X{idx + 1}"
        yc = s["label"] if s["label"] not in data else f"Y{idx + 1}_{s['label']}"
        data[xc] = s["x"]
        data[yc] = s["y"]
        designations.extend(["X", "Y"])
        pairs.append((xc, yc))
    table = session.create_table(data=data, name=f"{graph_name}_data", designations=designations)
    first_x, first_y = pairs[0]
    graph = session.plot_xy(
        table,
        first_x,
        [first_y],
        graph_name=graph_name,
        style="scatter" if series[0]["marker"] else "line",
        xlabel=xlabel,
        ylabel=ylabel,
    )
    for (xc, yc), s in zip(pairs[1:], series[1:]):
        graph.add_curve(table, y_col=yc, x_col=xc, style="scatter" if s["marker"] else "line")
    return graph


def _render_torigraph(
    *,
    exe: Path,
    sdk: Path,
    series: Sequence[Dict[str, Any]],
    preset: Mapping[str, Any],
    xlabel: str,
    ylabel: str,
    xlim: Optional[Tuple[float, float]],
    ylim: Optional[Tuple[float, float]],
    xstep: Optional[float],
    ystep: Optional[float],
    xscale: Optional[str],
    yscale: Optional[str],
    show_legend: Optional[bool],
    legend_position: str,
    annotations: Sequence[Mapping[str, Any]],
    arrows: Sequence[Mapping[str, Any]],
    graph_name: str,
    png_path: Optional[Path],
    svg_path: Optional[Path],
    pptx_path: Optional[Path],
    overwrite: bool,
    finalize_pptx_flag: bool,
    timeout: float,
) -> Dict[str, Any]:
    tg = _ensure_torigraph_sdk(sdk)
    outputs: Dict[str, str] = {}
    with tg.launch(exe_path=exe, headless=True, timeout=timeout) as session:
        graph = _build_torigraph_table_and_graph(session, series, graph_name, xlabel, ylabel)
        _apply_temporary_kg_preset(session, graph, preset)
        graph.apply_frame_preset("box_inward")

        for idx, s in enumerate(series):
            options: Dict[str, Any] = {
                "color": s["color"],
                "line_width": round(s["linewidth_pt"] * PX_PER_PT, 2),
                "line_style": s["linestyle"],
                "label": s["label"],
            }
            if s["marker"]:
                options.update(
                    marker=s["marker"],
                    symbol_hollow=s["symbol_hollow"],
                    ms=max(1, round((s["markersize_pt"] - 1.3) * PX_PER_PT)),
                )
            graph.set_curve_style(idx, **options)

        size = float(preset["font_size"])
        for axis_name, lim, step, scale in (
            ("x", xlim, xstep, xscale),
            ("y", ylim, ystep, yscale),
        ):
            axis_opts: Dict[str, Any] = {
                "minor_ticks": 0,
                "font_family": preset["font_family"],
                "title_font_size": size,
                "numbers_font_size": size,
                "ticks_inward": True,
            }
            if lim is not None:
                axis_opts["lim"] = [float(lim[0]), float(lim[1])]
            if step is not None:
                axis_opts["step"] = float(step)
            if scale is not None:
                axis_opts["scale"] = scale
            graph.set_axis(axis_name, **axis_opts)

        for axis_name in ("top", "right"):
            graph.set_axis(axis_name, show_ticks=False, show_labels=False)

        use_legend = (len(series) > 1) if show_legend is None else bool(show_legend)
        if use_legend:
            graph.set_legend(frame=True, font_size=size)
        else:
            graph.set_legend(visible=False)

        frame_px = preset["frame_px"]
        graph.set_aspect_ratio(frame_px[0] / frame_px[1], keep=False)
        _fit_frame(graph, frame_px)

        if use_legend:
            graph.set_legend(position=legend_position)

        for ann in annotations:
            ann_kw = {k: v for k, v in ann.items() if k not in ("text", "x", "y")}
            graph.add_text(str(ann["text"]), x=ann.get("x"), y=ann.get("y"), **ann_kw)

        for arr in arrows:
            arr_kw = {k: v for k, v in arr.items() if k not in ("x1", "y1", "x2", "y2")}
            graph.add_arrow(
                float(arr["x1"]),
                float(arr["y1"]),
                float(arr["x2"]),
                float(arr["y2"]),
                **arr_kw,
            )

        if png_path:
            png_path.parent.mkdir(parents=True, exist_ok=True)
            graph.export(png_path, dpi=300)
            outputs["png"] = str(png_path)
        if svg_path:
            svg_path.parent.mkdir(parents=True, exist_ok=True)
            graph.export(svg_path)
            outputs["svg"] = str(svg_path)
        if pptx_path:
            pptx_path.parent.mkdir(parents=True, exist_ok=True)
            if pptx_path.exists() and not overwrite:
                raise FileExistsError(f"Output PPTX already exists (set overwrite=True): {pptx_path}")
            written = session.to_pptx(pptx_path, [graph], scale=1.0, overwrite=overwrite)
            with zipfile.ZipFile(pptx_path) as archive:
                embedded = sum(1 for n in archive.namelist() if n.startswith("ppt/embeddings/"))
            if embedded < 1 or written.get("static_fallback_count"):
                raise RuntimeError(f"PPTX embedding failed or fell back to static image: {written}")
            if finalize_pptx_flag:
                finalize_pptx(pptx_path)
            outputs["pptx"] = str(pptx_path)

        info = graph.inspect()
    return {"backend_used": "torigraph", "outputs": outputs, "inspect": info}


def _render_matplotlib(
    *,
    series: Sequence[Dict[str, Any]],
    preset: Mapping[str, Any],
    xlabel: str,
    ylabel: str,
    xlim: Optional[Tuple[float, float]],
    ylim: Optional[Tuple[float, float]],
    xstep: Optional[float],
    ystep: Optional[float],
    xscale: Optional[str],
    yscale: Optional[str],
    show_legend: Optional[bool],
    legend_position: str,
    annotations: Sequence[Mapping[str, Any]],
    arrows: Sequence[Mapping[str, Any]],
    png_path: Optional[Path],
    svg_path: Optional[Path],
    pptx_path: Optional[Path],
    overwrite: bool,
) -> Dict[str, Any]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator

    frame_w, frame_h = preset["frame_px"]
    axes_w_in = frame_w / 96.0
    axes_h_in = frame_h / 96.0
    fig_w = axes_w_in / 0.775
    fig_h = axes_h_in / 0.77
    fontsize = float(preset["font_size"])

    rc = {
        "font.family": "sans-serif",
        "font.sans-serif": [preset["font_family"], "Arial", "DejaVu Sans"],
        "font.size": fontsize,
        "axes.linewidth": float(preset["axis_line_px"]) * 0.75,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.size": float(preset["major_tick_px"]) * 0.75,
        "ytick.major.size": float(preset["major_tick_px"]) * 0.75,
        "xtick.top": False,
        "ytick.right": False,
    }
    outputs: Dict[str, str] = {}
    with plt.rc_context(rc):
        fig, ax = plt.subplots(figsize=(fig_w, fig_h))
        for s in series:
            xs = [float("nan") if v is None else v for v in s["x"]]
            ys = [float("nan") if v is None else v for v in s["y"]]
            ls = "None" if s["linestyle"] == "none" else s["linestyle"]
            plot_kw: Dict[str, Any] = {
                "color": s["color"],
                "linewidth": s["linewidth_pt"],
                "linestyle": ls,
                "label": s["label"],
            }
            if s["marker"]:
                plot_kw.update(
                    marker=s["marker"],
                    markersize=s["markersize_pt"],
                    markerfacecolor="none" if s["symbol_hollow"] else s["color"],
                    markeredgecolor=s["color"],
                )
            ax.plot(xs, ys, **plot_kw)

        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        if xscale:
            ax.set_xscale(xscale)
        if yscale:
            ax.set_yscale(yscale)
        if xlim is not None:
            ax.set_xlim(xlim[0], xlim[1])
        if ylim is not None:
            ax.set_ylim(ylim[0], ylim[1])
        if xstep:
            ax.xaxis.set_major_locator(MultipleLocator(xstep))
        if ystep:
            ax.yaxis.set_major_locator(MultipleLocator(ystep))

        use_legend = (len(series) > 1) if show_legend is None else bool(show_legend)
        if use_legend:
            loc_map = {
                "avoid_data": "best",
                "top_right": "upper right",
                "top_left": "upper left",
                "bottom_right": "lower right",
                "bottom_left": "lower left",
            }
            leg = ax.legend(
                loc=loc_map.get(legend_position, "best"),
                frameon=True,
                edgecolor="#000000",
                fancybox=False,
                fontsize=fontsize,
            )
            leg.get_frame().set_linewidth(0.75)

        for ann in annotations:
            ax.text(
                float(ann["x"]),
                float(ann["y"]),
                str(ann["text"]),
                fontsize=float(ann.get("font_size", fontsize * 0.9)),
                color=ann.get("color", "#000000"),
                ha=ann.get("ha", "center"),
                va=ann.get("va", "center"),
            )

        for arr in arrows:
            ax.annotate(
                "",
                xy=(float(arr["x2"]), float(arr["y2"])),
                xytext=(float(arr["x1"]), float(arr["y1"])),
                arrowprops={
                    "arrowstyle": "->",
                    "color": arr.get("color", "#000000"),
                    "lw": float(arr.get("linewidth", preset["linewidth_pt"])),
                },
            )

        fig.tight_layout()
        if png_path:
            png_path.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(png_path, dpi=300)
            outputs["png"] = str(png_path)
        if svg_path:
            svg_path.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(svg_path)
            outputs["svg"] = str(svg_path)
        if pptx_path:
            import tempfile
            from pptx import Presentation
            from pptx.util import Inches

            if pptx_path.exists() and not overwrite:
                raise FileExistsError(f"Output PPTX already exists (set overwrite=True): {pptx_path}")
            pptx_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp_png = Path(tmp.name)
            try:
                fig.savefig(tmp_png, dpi=300)
                prs = Presentation()
                prs.slide_width = Inches(13.333)
                prs.slide_height = Inches(7.5)
                slide = prs.slides.add_slide(prs.slide_layouts[6])
                slide.shapes.add_picture(str(tmp_png), Inches(2.0), Inches(1.2), width=Inches(6.0))
                prs.save(str(pptx_path))
                outputs["pptx"] = str(pptx_path)
                outputs["pptx_note"] = "static_png_fallback"
            finally:
                tmp_png.unlink(missing_ok=True)
        plt.close(fig)

    return {"backend_used": "matplotlib", "outputs": outputs}


def plot_kaleida(
    series: Sequence[Mapping[str, Any]],
    *,
    xlabel: str = "X",
    ylabel: str = "Y",
    xlim: Optional[Tuple[float, float]] = None,
    ylim: Optional[Tuple[float, float]] = None,
    xstep: Optional[float] = None,
    ystep: Optional[float] = None,
    xscale: Optional[str] = None,
    yscale: Optional[str] = None,
    show_legend: Optional[bool] = None,
    legend_position: str = "avoid_data",
    annotations: Sequence[Mapping[str, Any]] = (),
    arrows: Sequence[Mapping[str, Any]] = (),
    graph_name: str = "kaleida_plot",
    png_path: Optional[Union[str, os.PathLike[str]]] = None,
    svg_path: Optional[Union[str, os.PathLike[str]]] = None,
    pptx_path: Optional[Union[str, os.PathLike[str]]] = None,
    overwrite: bool = False,
    finalize_pptx: bool = False,
    backend: str = "auto",
    preset_path: Optional[Union[str, os.PathLike[str]]] = None,
    exe_path: Optional[Union[str, os.PathLike[str]]] = None,
    sdk_path: Optional[Union[str, os.PathLike[str]]] = None,
    timeout: float = 90.0,
) -> Dict[str, Any]:
    """Render a KaleidaGraph-style figure via ToriGraph or matplotlib fallback."""
    if backend not in ("auto", "torigraph", "matplotlib"):
        raise ValueError("backend must be 'auto', 'torigraph', or 'matplotlib'")
    preset = load_preset(preset_path)
    norm_series = _normalize_series(series, preset)
    png_out = Path(png_path).resolve() if png_path else None
    svg_out = Path(svg_path).resolve() if svg_path else None
    pptx_out = Path(pptx_path).resolve() if pptx_path else None

    exe, sdk = discover_torigraph(exe_path=exe_path, sdk_path=sdk_path)
    if backend in ("auto", "torigraph"):
        if exe and sdk:
            try:
                return _render_torigraph(
                    exe=exe,
                    sdk=sdk,
                    series=norm_series,
                    preset=preset,
                    xlabel=xlabel,
                    ylabel=ylabel,
                    xlim=xlim,
                    ylim=ylim,
                    xstep=xstep,
                    ystep=ystep,
                    xscale=xscale,
                    yscale=yscale,
                    show_legend=show_legend,
                    legend_position=legend_position,
                    annotations=annotations,
                    arrows=arrows,
                    graph_name=_clean_name(graph_name),
                    png_path=png_out,
                    svg_path=svg_out,
                    pptx_path=pptx_out,
                    overwrite=overwrite,
                    finalize_pptx_flag=finalize_pptx,
                    timeout=timeout,
                )
            except Exception as exc:
                if backend == "torigraph":
                    raise
                fallback_reason = str(exc)
        else:
            if backend == "torigraph":
                raise FileNotFoundError(f"ToriGraph executable or SDK not found (exe={exe}, sdk={sdk})")
            fallback_reason = "ToriGraph executable or SDK not found"
    else:
        fallback_reason = "matplotlib explicitly requested"

    result = _render_matplotlib(
        series=norm_series,
        preset=preset,
        xlabel=xlabel,
        ylabel=ylabel,
        xlim=xlim,
        ylim=ylim,
        xstep=xstep,
        ystep=ystep,
        xscale=xscale,
        yscale=yscale,
        show_legend=show_legend,
        legend_position=legend_position,
        annotations=annotations,
        arrows=arrows,
        png_path=png_out,
        svg_path=svg_out,
        pptx_path=pptx_out,
        overwrite=overwrite,
    )
    result["fallback_reason"] = fallback_reason
    return result


def build_energy_diagram_spec(
    states: Sequence[Mapping[str, Any]],
    transitions: Sequence[Mapping[str, Any]] = (),
) -> Dict[str, Any]:
    """Convert state levels and transitions into NaN-broken curve segments, annotations, and arrows."""
    state_map = {str(s["name"]): s for s in states}
    grouped: Dict[Tuple[str, float, str], Dict[str, List[Optional[float]]]] = {}
    annotations: List[Dict[str, Any]] = []
    arrows: List[Dict[str, Any]] = []

    for s in states:
        cx = float(s["x"])
        e = float(s["energy"])
        half_w = float(s.get("width", 0.5)) / 2.0
        color = str(s.get("color", "#000000"))
        lw = float(s.get("linewidth", 2.0))
        ls = str(s.get("linestyle", "-"))
        key = (color, lw, ls)
        bucket = grouped.setdefault(key, {"x": [], "y": []})
        bucket["x"].extend([cx - half_w, cx + half_w, None])
        bucket["y"].extend([e, e, None])
        label = s.get("label")
        if label:
            annotations.append(
                {
                    "text": str(label),
                    "x": cx,
                    "y": e + float(s.get("label_dy", 0.12)),
                    "color": color,
                }
            )

    for tr in transitions:
        src = state_map[str(tr["from"])]
        dst = state_map[str(tr["to"])]
        x1, y1 = float(src["x"]), float(src["energy"])
        x2, y2 = float(dst["x"]), float(dst["energy"])
        color = str(tr.get("color", "#206bff"))
        lw = float(tr.get("linewidth", 1.2))
        ls = str(tr.get("linestyle", "--"))
        if tr.get("arrow", True):
            arrows.append({"x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": color, "linewidth": lw})
        else:
            key = (color, lw, ls)
            bucket = grouped.setdefault(key, {"x": [], "y": []})
            bucket["x"].extend([x1, x2, None])
            bucket["y"].extend([y1, y2, None])
        if tr.get("label"):
            annotations.append(
                {
                    "text": str(tr["label"]),
                    "x": 0.5 * (x1 + x2) + float(tr.get("label_dx", 0.08)),
                    "y": 0.5 * (y1 + y2) + float(tr.get("label_dy", 0.0)),
                    "color": color,
                }
            )

    series = [
        {
            "label": f"seg_{idx + 1}",
            "x": bucket["x"],
            "y": bucket["y"],
            "color": color,
            "linewidth": lw,
            "linestyle": ls,
        }
        for idx, ((color, lw, ls), bucket) in enumerate(grouped.items())
    ]
    return {"series": series, "annotations": annotations, "arrows": arrows}


def plot_energy_diagram(
    states: Sequence[Mapping[str, Any]],
    transitions: Sequence[Mapping[str, Any]] = (),
    *,
    xlabel: str = "",
    ylabel: str = "Energy (eV)",
    xlim: Optional[Tuple[float, float]] = None,
    ylim: Optional[Tuple[float, float]] = None,
    show_legend: bool = False,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Plot a Jablonski / energy-level diagram with NaN-broken segments and transition arrows."""
    spec = build_energy_diagram_spec(states, transitions)
    return plot_kaleida(
        spec["series"],
        xlabel=xlabel,
        ylabel=ylabel,
        xlim=xlim,
        ylim=ylim,
        show_legend=show_legend,
        annotations=list(spec["annotations"]) + list(kwargs.pop("annotations", ())),
        arrows=list(spec["arrows"]) + list(kwargs.pop("arrows", ())),
        **kwargs,
    )


def main(argv: Sequence[str]) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print("Usage: torigraph-kaleida <job.json>")
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    job_path = Path(argv[0]).resolve(strict=True)
    job = json.loads(job_path.read_text(encoding="utf-8"))
    base = job_path.parent

    def _rel(key: str) -> Optional[Path]:
        return (base / job[key]) if job.get(key) else None

    common = {
        "xlabel": job.get("xlabel", "X"),
        "ylabel": job.get("ylabel", "Y"),
        "xlim": tuple(job["xlim"]) if job.get("xlim") else None,
        "ylim": tuple(job["ylim"]) if job.get("ylim") else None,
        "xstep": job.get("xstep"),
        "ystep": job.get("ystep"),
        "xscale": job.get("xscale"),
        "yscale": job.get("yscale"),
        "show_legend": job.get("show_legend"),
        "legend_position": job.get("legend_position", "avoid_data"),
        "annotations": job.get("annotations", ()),
        "arrows": job.get("arrows", ()),
        "graph_name": job.get("graph_name", job_path.stem),
        "png_path": _rel("png_path"),
        "svg_path": _rel("svg_path"),
        "pptx_path": _rel("pptx_path"),
        "overwrite": bool(job.get("overwrite", False)),
        "finalize_pptx": bool(job.get("finalize_pptx", False)),
        "backend": job.get("backend", "auto"),
    }
    if "states" in job:
        res = plot_energy_diagram(job["states"], job.get("transitions", ()), **common)
    else:
        if "csv" in job:
            series = load_csv_series(
                base / job["csv"],
                job["x"],
                job["y"],
                styles=job.get("styles"),
                encoding=job.get("encoding", "utf-8-sig"),
            )
        else:
            series = job["series"]
        res = plot_kaleida(series, **common)
    print(json.dumps({"backend_used": res["backend_used"], "outputs": res["outputs"]}, ensure_ascii=False, indent=2))
    return 0


def cli() -> None:
    raise SystemExit(main(sys.argv[1:]))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
