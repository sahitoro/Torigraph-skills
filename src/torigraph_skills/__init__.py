"""ToriGraph plotting helpers: KaleidaGraph style and MATLAB style, with matplotlib fallback."""

from .kaleida import plot_energy_diagram, plot_kaleida
from .matlab import plot_matlab

__all__ = ["plot_kaleida", "plot_energy_diagram", "plot_matlab"]
__version__ = "0.1.0"
