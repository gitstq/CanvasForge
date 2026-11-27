"""Export canvases into human- and machine-readable formats.

Supported targets:

* ``mermaid`` – Mermaid flowchart (great for documentation)
* ``dot`` – Graphviz DOT source
* ``markdown`` – Markdown outline with node contents
* ``outline`` – plain-text indented outline
* ``csv`` – node/edge inventory as CSV

Exports are deterministic: node order follows the canvas array order and labels
are escaped consistently.
"""

from __future__ import annotations

import csv
import io
from typing import Dict, List

from .model import Canvas, Edge, Node

__all__ = ["to_mermaid", "to_dot", "to_markdown", "to_outline", "to_csv", "export"]

# Preset colors mapped to Mermaid-friendly hues (1..6 = red..purple).
_PRESET_HEX = {
    "1": "#E55353", "2": "#F39C12", "3": "#F1C40F",
    "4": "#2ECC71", "5": "#1ABC9C", "6": "#9B59B6",
}


def _safe_label(text: str, fallback: str) -> str:
    value = (text or "").replace("\r", " ").strip() or fallback
    return value.replace('"', "'").replace("\n", " ")


def _node_title(node: Node) -> str:
    if node.type == "text":
        first = (node.text or "").strip().splitlines()
        return first[0][:60] if first else "text"
    if node.type == "file":
        return node.file or "file"
    if node.type == "link":
        return node.url or "link"
    return node.label or "group"


def _short_id(node_id: str) -> str:
    return node_id.split("-")[-1][:8] if node_id else "n"


def to_mermaid(canvas: Canvas, direction: str = "LR") -> str:
    """Render the canvas as a Mermaid ``flowchart``."""
    lines: List[str] = [f"flowchart {direction}"]
    node_ids: Dict[str, str] = {}
    for i, node in enumerate(canvas.nodes):
        var = f"n{i}"
        node_ids[node.id] = var
        title = _safe_label(_node_title(node), node.type)
        shape_open, shape_close = {
            "text": ("[", "]"),
            "file": ("[(", ")]"),
            "link": ("([", "])"),
            "group": ("[[", "]]"),
        }.get(node.type, ("[", "]"))
        lines.append(f'  {var}{shape_open}"{title}"{shape_close}')
    for j, edge in enumerate(canvas.edges):
        src = node_ids.get(edge.fromNode)
        dst = node_ids.get(edge.toNode)
        if src is None or dst is None:
            continue
        arrow = "-->" if edge.toEnd != "none" else "---"
        label = ""
        if edge.label:
            label = f'|"{_safe_label(edge.label, "")}"|'
        lines.append(f"  {src} {arrow}{label} {dst}")
    return "\n".join(lines) + "\n"


def to_dot(canvas: Canvas) -> str:
    """Render the canvas as Graphviz DOT source."""
    lines: List[str] = ["digraph canvas {", "  rankdir=LR;", '  node [shape=box];']
    node_ids: Dict[str, str] = {}
    for i, node in enumerate(canvas.nodes):
        var = f"n{i}"
        node_ids[node.id] = var
        label = _safe_label(_node_title(node), node.type)
        shape = {"text": "box", "file": "note", "link": "ellipse", "group": "folder"}.get(node.type, "box")
        fill = ""
        if node.color:
            hexval = _PRESET_HEX.get(node.color, node.color if node.color.startswith("#") else None)
            if hexval:
                fill = f', style=filled, fillcolor="{hexval}"'
        lines.append(f'  {var} [label="{label}", shape={shape}{fill}];')
    for edge in canvas.edges:
        src, dst = node_ids.get(edge.fromNode), node_ids.get(edge.toNode)
        if src is None or dst is None:
            continue
        attrs: List[str] = []
        if edge.label:
            attrs.append(f'label="{_safe_label(edge.label, "")}"')
        if edge.fromEnd == "none" and edge.toEnd == "none":
            attrs.append("dir=none")
        suffix = f" [{', '.join(attrs)}]" if attrs else ""
        lines.append(f"  {src} -> {dst}{suffix};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def to_markdown(canvas: Canvas) -> str:
    """Render the canvas as a tidy Markdown document."""
    lines: List[str] = ["# Canvas Export", ""]
    lines.append(f"- Nodes: {len(canvas.nodes)}")
    lines.append(f"- Edges: {len(canvas.edges)}")
    lines.append("")
    for node in canvas.nodes:
        title = _node_title(node)
        lines.append(f"## {title}")
        lines.append("")
        lines.append(f"> type: `{node.type}` · id: `{_short_id(node.id)}` · position: ({node.x}, {node.y})")
        lines.append("")
        if node.type == "text":
            lines.append(node.text or "")
        elif node.type == "file":
            lines.append(f"File: `{node.file}`" + (f" {node.subpath}" if node.subpath else ""))
        elif node.type == "link":
            lines.append(f"Link: <{node.url}>")
        else:
            if node.label:
                lines.append(f"Group label: {node.label}")
        lines.append("")
    if canvas.edges:
        lines.append("## Connections")
        lines.append("")
        for edge in canvas.edges:
            src = _short_id(edge.fromNode)
            dst = _short_id(edge.toNode)
            label = f" — {edge.label}" if edge.label else ""
            lines.append(f"- `{src}` → `{dst}`{label}")
        lines.append("")
    return "\n".join(lines)


def to_outline(canvas: Canvas) -> str:
    """Render a plain-text indented outline of node titles and connections."""
    lines: List[str] = []
    for node in canvas.nodes:
        indent = "  " if node.type == "group" else ""
        lines.append(f"{indent}[{node.type}] {_node_title(node)}")
    if canvas.edges:
        lines.append("")
        lines.append("Connections:")
        for edge in canvas.edges:
            lines.append(f"  {_short_id(edge.fromNode)} -> {_short_id(edge.toNode)}")
    return "\n".join(lines) + "\n"


def to_csv(canvas: Canvas) -> str:
    """Render node and edge inventories as CSV sections."""
    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    writer.writerow(["SECTION", "NODES"])
    writer.writerow(["id", "type", "x", "y", "width", "height", "color", "label"])
    for n in canvas.nodes:
        writer.writerow([n.id, n.type, n.x, n.y, n.width, n.height, n.color or "",
                         _node_title(n)])
    writer.writerow([])
    writer.writerow(["SECTION", "EDGES"])
    writer.writerow(["id", "fromNode", "toNode", "fromSide", "toSide", "label"])
    for e in canvas.edges:
        writer.writerow([e.id, e.fromNode, e.toNode, e.fromSide or "", e.toSide or "",
                         e.label or ""])
    return buf.getvalue()


def export(canvas: Canvas, fmt: str) -> str:
    """Dispatch to an exporter by format name."""
    renderers = {
        "mermaid": to_mermaid,
        "dot": to_dot,
        "markdown": to_markdown,
        "outline": to_outline,
        "csv": to_csv,
    }
    if fmt not in renderers:
        raise ValueError(f"Unknown export format {fmt!r}; choose from {sorted(renderers)}")
    return renderers[fmt](canvas)
