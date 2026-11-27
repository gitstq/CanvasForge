"""Spec-compliance validator for JSON Canvas 1.0 documents.

Every problem is reported as a structured :class:`Issue` carrying a stable
error code, severity, and a JSON-path-like location.  The validator never
mutates the document; it is safe to run on untrusted input.

Error code families:

* ``E1xx`` – top-level / structural errors
* ``E2xx`` – node errors
* ``E3xx`` – edge errors
* ``E4xx`` – cross-reference errors
* ``W5xx`` – warnings (valid but suspicious)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from .model import (
    BACKGROUND_STYLES,
    ENDS,
    NODE_TYPES,
    PRESET_COLORS,
    SIDES,
    Canvas,
    Edge,
    Node,
)

__all__ = ["Issue", "ValidationReport", "validate", "is_valid"]

_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclass(frozen=True)
class Issue:
    """A single validation finding."""

    code: str
    severity: str          # "error" | "warning"
    path: str
    message: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.path}: {self.message}"


@dataclass
class ValidationReport:
    """Aggregated result of a validation run."""

    issues: List[Issue] = field(default_factory=list)

    @property
    def errors(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        """True when there are no errors (warnings are tolerated)."""
        return not self.errors

    def to_dict(self) -> Dict[str, object]:
        return {
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [i.__dict__ for i in self.issues],
        }


def _is_int(value: object) -> bool:
    # bool is a subclass of int in Python; reject it explicitly.
    return isinstance(value, int) and not isinstance(value, bool)


def _is_color(value: object) -> bool:
    return isinstance(value, str) and (
        value in PRESET_COLORS or bool(_HEX_COLOR.match(value))
    )


def _check_node(node: Node, index: int, issues: List[Issue]) -> None:
    base = f"nodes[{index}]"

    if not isinstance(node.id, str) or not node.id:
        issues.append(Issue("E201", "error", f"{base}.id", "must be a non-empty string"))
    if node.type not in NODE_TYPES:
        issues.append(Issue("E202", "error", f"{base}.type",
                            f"invalid node type {node.type!r}; expected one of {sorted(NODE_TYPES)}"))
    for attr in ("x", "y", "width", "height"):
        value = getattr(node, attr)
        if not _is_int(value):
            issues.append(Issue("E203", "error", f"{base}.{attr}", "must be an integer"))
    if _is_int(node.width) and node.width <= 0:
        issues.append(Issue("W501", "warning", f"{base}.width", "width should be positive"))
    if _is_int(node.height) and node.height <= 0:
        issues.append(Issue("W502", "warning", f"{base}.height", "height should be positive"))
    if node.color is not None and not _is_color(node.color):
        issues.append(Issue("E204", "error", f"{base}.color",
                            "must be a preset '1'..'6' or a #RRGGBB hex string"))

    # Type-specific required attributes.
    if node.type == "text" and not isinstance(node.text, str):
        issues.append(Issue("E205", "error", f"{base}.text", "text nodes require a string 'text'"))
    if node.type == "file":
        if not isinstance(node.file, str) or not node.file:
            issues.append(Issue("E206", "error", f"{base}.file", "file nodes require a non-empty 'file' path"))
        if node.subpath is not None and (not isinstance(node.subpath, str) or not node.subpath.startswith("#")):
            issues.append(Issue("E207", "error", f"{base}.subpath", "subpath must start with '#'"))
    if node.type == "link" and (not isinstance(node.url, str) or not node.url):
        issues.append(Issue("E208", "error", f"{base}.url", "link nodes require a non-empty 'url'"))
    if node.backgroundStyle is not None and node.backgroundStyle not in BACKGROUND_STYLES:
        issues.append(Issue("E209", "error", f"{base}.backgroundStyle",
                            f"expected one of {sorted(BACKGROUND_STYLES)}"))
    if node.backgroundStyle is not None and node.background is None:
        issues.append(Issue("W503", "warning", f"{base}.backgroundStyle",
                            "set without a 'background' image"))
    if node.extra:
        issues.append(Issue("W504", "warning", base,
                            f"unknown field(s) will be preserved: {sorted(node.extra)}"))


def _check_edge(edge: Edge, index: int, issues: List[Issue]) -> None:
    base = f"edges[{index}]"
    if not isinstance(edge.id, str) or not edge.id:
        issues.append(Issue("E301", "error", f"{base}.id", "must be a non-empty string"))
    for attr in ("fromNode", "toNode"):
        if not isinstance(getattr(edge, attr), str) or not getattr(edge, attr):
            issues.append(Issue("E302", "error", f"{base}.{attr}", "must be a non-empty node id"))
    for attr in ("fromSide", "toSide"):
        value = getattr(edge, attr)
        if value is not None and value not in SIDES:
            issues.append(Issue("E303", "error", f"{base}.{attr}",
                                f"expected one of {sorted(SIDES)}"))
    for attr in ("fromEnd", "toEnd"):
        value = getattr(edge, attr)
        if value is not None and value not in ENDS:
            issues.append(Issue("E304", "error", f"{base}.{attr}",
                                f"expected one of {sorted(ENDS)}"))
    if edge.color is not None and not _is_color(edge.color):
        issues.append(Issue("E305", "error", f"{base}.color",
                            "must be a preset '1'..'6' or a #RRGGBB hex string"))
    if edge.extra:
        issues.append(Issue("W505", "warning", base,
                            f"unknown field(s) will be preserved: {sorted(edge.extra)}"))


def validate(canvas: Canvas) -> ValidationReport:
    """Run all spec checks over *canvas* and return a :class:`ValidationReport`."""
    report = ValidationReport()
    issues = report.issues

    if not isinstance(canvas.nodes, list) or not isinstance(canvas.edges, list):
        issues.append(Issue("E101", "error", "$", "'nodes' and 'edges' must be arrays"))
        return report

    for i, node in enumerate(canvas.nodes):
        _check_node(node, i, issues)
    for i, edge in enumerate(canvas.edges):
        _check_edge(edge, i, issues)

    # Duplicate node ids.
    seen_nodes: Dict[str, int] = {}
    for i, node in enumerate(canvas.nodes):
        if isinstance(node.id, str) and node.id:
            if node.id in seen_nodes:
                issues.append(Issue("E401", "error", f"nodes[{i}].id",
                                    f"duplicate node id {node.id!r} (first at nodes[{seen_nodes[node.id]}])"))
            else:
                seen_nodes[node.id] = i

    # Duplicate edge ids.
    seen_edges: Dict[str, int] = {}
    for i, edge in enumerate(canvas.edges):
        if isinstance(edge.id, str) and edge.id:
            if edge.id in seen_edges:
                issues.append(Issue("E402", "error", f"edges[{i}].id",
                                    f"duplicate edge id {edge.id!r} (first at edges[{seen_edges[edge.id]}])"))
            else:
                seen_edges[edge.id] = i

    # Cross references.
    known: Set[str] = set(seen_nodes)
    for i, edge in enumerate(canvas.edges):
        if isinstance(edge.fromNode, str) and edge.fromNode and edge.fromNode not in known:
            issues.append(Issue("E403", "error", f"edges[{i}].fromNode",
                                f"references unknown node {edge.fromNode!r}"))
        if isinstance(edge.toNode, str) and edge.toNode and edge.toNode not in known:
            issues.append(Issue("E404", "error", f"edges[{i}].toNode",
                                f"references unknown node {edge.toNode!r}"))
        if edge.fromNode and edge.fromNode == edge.toNode:
            issues.append(Issue("W506", "warning", f"edges[{i}]",
                                "self-loop edge (fromNode == toNode)"))

    return report


def is_valid(canvas: Canvas) -> bool:
    """Convenience predicate: ``True`` when the document has no errors."""
    return validate(canvas).ok
