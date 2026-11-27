"""CanvasForge — a zero-dependency, offline-first JSON Canvas 1.0 toolkit.

Quick start::

    from canvasforge import load, validate, graph_summary

    canvas = load("board.canvas")
    report = validate(canvas)
    if report.ok:
        print(graph_summary(canvas))

The public API is intentionally small and stable.  See :mod:`canvasforge.cli`
for the command-line interface.
"""

from .model import Canvas, Edge, Node
from .parser import CanvasError, dump, dumps, load, loads, from_object
from .validator import Issue, ValidationReport, is_valid, validate
from . import graph, layout, exporter

__version__ = "1.0.0"
__all__ = [
    "Canvas", "Node", "Edge",
    "load", "loads", "dump", "dumps", "from_object", "CanvasError",
    "validate", "is_valid", "ValidationReport", "Issue",
    "graph", "layout", "exporter",
    "__version__",
]
