"""Command-line interface for CanvasForge.

Usage examples::

    python -m canvasforge info board.canvas
    python -m canvasforge validate board.canvas --strict
    python -m canvasforge export board.canvas -f mermaid -o board.mmd
    python -m canvasforge layout board.canvas --op snap --grid 20 -o out.canvas
    python -m canvasforge graph board.canvas --action cycles
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, List, Optional, Sequence, TextIO

from . import __version__, exporter, graph, layout
from .model import Canvas
from .parser import CanvasError, dump, load
from .validator import validate

__all__ = ["main", "build_parser"]


def _read(path: str) -> Canvas:
    return load(path)


def _write(canvas: Canvas, output: Optional[str]) -> None:
    if output:
        dump(output, canvas)
    else:
        sys.stdout.write(_dumps(canvas))


def _dumps(canvas: Canvas) -> str:
    from .parser import dumps
    return dumps(canvas)


def _json_print(data: Any) -> None:
    sys.stdout.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


# --- subcommand handlers ----------------------------------------------------

def cmd_info(args: argparse.Namespace) -> int:
    canvas = _read(args.file)
    info = {
        "version": __version__,
        "nodes": len(canvas.nodes),
        "edges": len(canvas.edges),
        "node_types": _count(n.type for n in canvas.nodes),
        "graph": graph.graph_summary(canvas),
        "layout": layout.layout_summary(canvas),
    }
    if args.json:
        _json_print(info)
    else:
        print(f"CanvasForge {__version__}")
        print(f"  nodes : {info['nodes']}")
        print(f"  edges : {info['edges']}")
        print(f"  types : {info['node_types']}")
        print(f"  bounds: {info['layout'].get('bounds', 'empty')}")
        print(f"  components: {info['graph']['component_count']}")
        print(f"  cycles: {info['graph']['has_cycle']}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    canvas = _read(args.file)
    report = validate(canvas)
    if args.json:
        _json_print(report.to_dict())
    else:
        for issue in report.issues:
            print(issue)
        verdict = "OK" if report.ok else "INVALID"
        print(f"{verdict}: {len(report.errors)} error(s), {len(report.warnings)} warning(s)")
    return 0 if report.ok else 1


def cmd_export(args: argparse.Namespace) -> int:
    canvas = _read(args.file)
    try:
        text = exporter.export(canvas, args.format)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)
    return 0


def cmd_graph(args: argparse.Namespace) -> int:
    canvas = _read(args.file)
    action = args.action
    if action == "components":
        data: Any = graph.connected_components(canvas)
    elif action == "isolated":
        data = graph.isolated_nodes(canvas)
    elif action == "cycles":
        data = graph.find_cycles(canvas)
    elif action == "dangling":
        data = [[e.id, e.fromNode, e.toNode] for e in graph.dangling_edges(canvas)]
    elif action == "degrees":
        data = {k: list(v) for k, v in graph.degrees(canvas).items()}
    elif action == "topo":
        order = graph.topological_order(canvas)
        data = order if order is not None else {"error": "graph contains a cycle"}
    elif action == "path":
        if not args.source or not args.target:
            print("path action requires --source and --target", file=sys.stderr)
            return 2
        data = graph.shortest_path(canvas, args.source, args.target)
    else:  # pragma: no cover - argparse restricts choices
        data = None
    if args.json or isinstance(data, (dict, list)):
        _json_print(data)
    else:
        print(data)
    return 0


def cmd_layout(args: argparse.Namespace) -> int:
    canvas = _read(args.file)
    op = args.op
    if op == "translate":
        result = layout.translate(canvas, args.dx, args.dy)
    elif op == "scale":
        result = layout.scale(canvas, args.factor)
    elif op == "snap":
        result = layout.snap_to_grid(canvas, args.grid)
    elif op == "grid":
        result = layout.auto_layout_grid(canvas, args.columns, args.gap)
    elif op == "origin":
        result = layout.normalize_origin(canvas, args.margin)
    elif op == "fit":
        result = layout.fit_view(canvas, args.width, args.height, args.padding)
    elif op == "mirror":
        result = layout.mirror(canvas, args.axis)
    else:  # pragma: no cover
        result = canvas
    _write(result, args.output)
    return 0


def cmd_format(args: argparse.Namespace) -> int:
    canvas = _read(args.file)
    text = _dumps(canvas).replace("  ", " " * args.indent, 1) if args.indent != 2 else _dumps(canvas)
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)
    return 0


def _count(values: Any) -> dict:
    counts: dict = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


# --- parser -----------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="canvasforge",
        description="Zero-dependency JSON Canvas 1.0 toolkit",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_info = sub.add_parser("info", help="summarise a canvas")
    p_info.add_argument("file")
    p_info.add_argument("--json", action="store_true")
    p_info.set_defaults(func=cmd_info)

    p_val = sub.add_parser("validate", help="validate against spec 1.0")
    p_val.add_argument("file")
    p_val.add_argument("--json", action="store_true")
    p_val.add_argument("--strict", action="store_true", help="treat warnings as errors")
    p_val.set_defaults(func=cmd_validate)

    p_exp = sub.add_parser("export", help="export to another format")
    p_exp.add_argument("file")
    p_exp.add_argument("-f", "--format", required=True,
                       choices=["mermaid", "dot", "markdown", "outline", "csv"])
    p_exp.add_argument("-o", "--output")
    p_exp.set_defaults(func=cmd_export)

    p_graph = sub.add_parser("graph", help="graph topology analysis")
    p_graph.add_argument("file")
    p_graph.add_argument("--action", required=True,
                         choices=["components", "isolated", "cycles", "dangling",
                                  "degrees", "topo", "path"])
    p_graph.add_argument("--json", action="store_true")
    p_graph.add_argument("--source", help="path action: source node id")
    p_graph.add_argument("--target", help="path action: target node id")
    p_graph.set_defaults(func=cmd_graph)

    p_layout = sub.add_parser("layout", help="deterministic layout transforms")
    p_layout.add_argument("file")
    p_layout.add_argument("--op", required=True,
                          choices=["translate", "scale", "snap", "grid", "origin", "fit", "mirror"])
    p_layout.add_argument("--dx", type=int, default=0)
    p_layout.add_argument("--dy", type=int, default=0)
    p_layout.add_argument("--factor", type=float, default=1.0)
    p_layout.add_argument("--grid", type=int, default=20)
    p_layout.add_argument("--columns", type=int, default=3)
    p_layout.add_argument("--gap", type=int, default=40)
    p_layout.add_argument("--margin", type=int, default=0)
    p_layout.add_argument("--width", type=int, default=800)
    p_layout.add_argument("--height", type=int, default=600)
    p_layout.add_argument("--padding", type=int, default=20)
    p_layout.add_argument("--axis", choices=["x", "y"], default="x")
    p_layout.add_argument("-o", "--output")
    p_layout.set_defaults(func=cmd_layout)

    p_fmt = sub.add_parser("format", help="normalise JSON formatting")
    p_fmt.add_argument("file")
    p_fmt.add_argument("--indent", type=int, default=2)
    p_fmt.add_argument("-o", "--output")
    p_fmt.set_defaults(func=cmd_format)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (CanvasError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
