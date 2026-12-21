"""ToriGraph が無くても動く matplotlib フォールバックの動作確認。"""

import json
import math

import pytest

from torigraph_skills import plot_energy_diagram, plot_kaleida, plot_matlab
from torigraph_skills import kaleida, matlab


def _series():
    xs = [i / 10 for i in range(50)]
    return [
        {"label": "a", "x": xs, "y": [math.sin(x) for x in xs]},
        {"label": "b", "x": xs, "y": [math.cos(x) for x in xs], "linestyle": "--"},
    ]


def test_presets_are_packaged():
    assert kaleida.load_preset()["frame_px"] == [298.6, 238.5]
    assert matlab.load_preset()["aspect_ratio"] == [4, 3]


def test_kaleida_matplotlib(tmp_path):
    res = plot_kaleida(
        _series(), xlabel="x", ylabel="y",
        png_path=tmp_path / "k.png", svg_path=tmp_path / "k.svg",
        backend="matplotlib",
    )
    assert res["backend_used"] == "matplotlib"
    assert (tmp_path / "k.png").stat().st_size > 0
    assert (tmp_path / "k.svg").stat().st_size > 0


def test_matlab_matplotlib(tmp_path):
    res = plot_matlab(
        _series(), xlabel="t", ylabel="v", title="t",
        png_path=tmp_path / "m.png", backend="matplotlib",
    )
    assert res["backend_used"] == "matplotlib"
    assert (tmp_path / "m.png").stat().st_size > 0


def test_energy_diagram_matplotlib(tmp_path):
    res = plot_energy_diagram(
        states=[
            {"name": "S0", "x": 0.0, "energy": 0.0, "width": 0.55},
            {"name": "S1", "x": 0.0, "energy": 2.85, "width": 0.55},
        ],
        transitions=[{"from": "S0", "to": "S1", "label": "Abs"}],
        png_path=tmp_path / "j.png", backend="matplotlib",
    )
    assert res["backend_used"] == "matplotlib"
    assert (tmp_path / "j.png").stat().st_size > 0


def test_cli_job_json(tmp_path):
    job = {"series": _series(), "png_path": "out.png", "backend": "matplotlib"}
    (tmp_path / "job.json").write_text(json.dumps(job), encoding="utf-8")
    assert kaleida.main([str(tmp_path / "job.json")]) == 0
    assert (tmp_path / "out.png").exists()
    assert matlab.main([str(tmp_path / "job.json")]) == 0
