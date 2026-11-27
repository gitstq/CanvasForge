"""Deterministic layout transforms for canvas documents.

All transforms return **new** Canvas objects and never mutate the input.  This
functional style makes operations composable and easy to test.  Node/edge
cloning goes through :meth:`Node.clone` so unknown ``extra`` fields survive.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .model import Canvas, Edge, Node

__all__ = [
    "bounds", "translate", "scale", "snap_to_grid", "auto_layout_grid",
    "normalize_origin", "fit_view", "mirror", "layout_summary",
]


def _rebuild(canvas: Canvas, nodes: List[Node]) -> Canvas:
    """Assemble a new canvas keeping edges and top-level extras intact."""
    return Canvas(nodes=nodes, edges=[e.clone() for e in canvas.edges],
                  extra=dict(canvas.extra))


def bounds(canvas: Canvas) -> Optional[Tuple[int, int, int, int]]:
    """Return the axis-aligned bounding box ``(min_x, min_y, max_x, max_y)``.

    Returns ``None`` for an empty canvas.  Group nodes are included because
    they occupy real screen space.
    """
    if not canvas.nodes:
        return None
    xs = [n.x for n in canvas.nodes]
    ys = [n.y for n in canvas.nodes]
    xe = [n.x + n.width for n in canvas.nodes]
    ye = [n.y + n.height for n in canvas.nodes]
    return (min(xs), min(ys), max(xe), max(ye))


def translate(canvas: Canvas, dx: int, dy: int) -> Canvas:
    """Shift every node by ``(dx, dy)``."""
    return _rebuild(canvas, [n.clone(x=n.x + dx, y=n.y + dy) for n in canvas.nodes])


def scale(canvas: Canvas, factor: float, origin: Tuple[int, int] = (0, 0)) -> Canvas:
    """Uniformly scale positions and sizes around *origin*.

    Coordinates are rounded to the nearest integer, keeping the model valid.
    A non-positive factor raises ``ValueError``.
    """
    if factor <= 0:
        raise ValueError("scale factor must be positive")
    ox, oy = origin
    nodes = [
        n.clone(
            x=int(round(ox + (n.x - ox) * factor)),
            y=int(round(oy + (n.y - oy) * factor)),
            width=max(1, int(round(n.width * factor))),
            height=max(1, int(round(n.height * factor))),
        )
        for n in canvas.nodes
    ]
    return _rebuild(canvas, nodes)


def snap_to_grid(canvas: Canvas, grid: int = 20) -> Canvas:
    """Snap node positions and sizes to the nearest multiple of *grid*."""
    if grid <= 0:
        raise ValueError("grid size must be positive")

    def snap(value: int) -> int:
        return int(round(value / grid) * grid)

    nodes = [
        n.clone(
            x=snap(n.x),
            y=snap(n.y),
            width=max(grid, snap(n.width)),
            height=max(grid, snap(n.height)),
        )
        for n in canvas.nodes
    ]
    return _rebuild(canvas, nodes)


def auto_layout_grid(canvas: Canvas, columns: int = 3, gap: int = 40,
                     origin: Tuple[int, int] = (0, 0)) -> Canvas:
    """Arrange non-group nodes on a uniform grid, preserving array order.

    Group nodes are laid out last in their own cells so they remain visible.
    """
    if columns <= 0:
        raise ValueError("columns must be positive")
    ox, oy = origin
    regular = [n for n in canvas.nodes if n.type != "group"]
    groups = [n for n in canvas.nodes if n.type == "group"]
    ordered = regular + groups

    max_w = max((n.width for n in regular), default=0)
    max_h = max((n.height for n in regular), default=0)
    cell_w, cell_h = max_w + gap, max_h + gap

    nodes: List[Node] = []
    for idx, n in enumerate(ordered):
        col, row = idx % columns, idx // columns
        nodes.append(n.clone(x=ox + col * cell_w, y=oy + row * cell_h))
    return _rebuild(canvas, nodes)


def normalize_origin(canvas: Canvas, margin: int = 0) -> Canvas:
    """Translate the canvas so its bounding box starts at ``(margin, margin)``."""
    box = bounds(canvas)
    if box is None:
        return Canvas(extra=dict(canvas.extra))
    return translate(canvas, margin - box[0], margin - box[1])


def fit_view(canvas: Canvas, width: int, height: int, padding: int = 20) -> Canvas:
    """Scale the canvas uniformly to fit inside a viewport of given size."""
    if width <= 0 or height <= 0:
        raise ValueError("viewport dimensions must be positive")
    box = bounds(canvas)
    if box is None:
        return Canvas(extra=dict(canvas.extra))
    cw, ch = box[2] - box[0], box[3] - box[1]
    if cw <= 0 or ch <= 0:
        return normalize_origin(canvas, padding)
    factor = max(min((width - 2 * padding) / cw, (height - 2 * padding) / ch), 0.01)
    return normalize_origin(scale(canvas, factor, origin=(box[0], box[1])), padding)


def mirror(canvas: Canvas, axis: str = "x") -> Canvas:
    """Mirror nodes horizontally (``axis='x'``) or vertically (``axis='y'``)."""
    if axis not in ("x", "y"):
        raise ValueError("axis must be 'x' or 'y'")
    box = bounds(canvas)
    if box is None:
        return Canvas(extra=dict(canvas.extra))
    min_x, min_y, max_x, max_y = box
    nodes = [
        n.clone(x=min_x + max_x - (n.x + n.width)) if axis == "x"
        else n.clone(y=min_y + max_y - (n.y + n.height))
        for n in canvas.nodes
    ]
    return _rebuild(canvas, nodes)


def layout_summary(canvas: Canvas) -> dict:
    """Return deterministic geometry statistics for the canvas."""
    box = bounds(canvas)
    if box is None:
        return {"empty": True}
    total_area = sum(n.width * n.height for n in canvas.nodes if n.type != "group")
    bbox_area = (box[2] - box[0]) * (box[3] - box[1])
    return {
        "empty": False,
        "bounds": list(box),
        "width": box[2] - box[0],
        "height": box[3] - box[1],
        "node_count": len(canvas.nodes),
        "group_count": sum(1 for n in canvas.nodes if n.type == "group"),
        "total_node_area": total_area,
        "bbox_area": bbox_area,
        "density": round(total_area / bbox_area, 4) if bbox_area else 0.0,
    }
