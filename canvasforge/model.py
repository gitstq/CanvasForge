"""Data model for JSON Canvas 1.0 documents.

The model is intentionally dependency-free and strictly typed.  Every object
can be rebuilt from a plain dictionary (:meth:`Node.from_dict` / etc.) and
serialised back into a *deterministic* dictionary (:meth:`to_dict`), which is
the foundation for reproducible formatting in the rest of the toolkit.

Reference: JSON Canvas Spec 1.0 (2024-03-11) by Obsidian.  This is an
independent implementation; no code from the specification repository is used.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple

# --- Spec constants ---------------------------------------------------------

NODE_TYPES = frozenset({"text", "file", "link", "group"})
SIDES = frozenset({"top", "right", "bottom", "left"})
ENDS = frozenset({"none", "arrow"})
BACKGROUND_STYLES = frozenset({"cover", "ratio", "repeat"})
PRESET_COLORS = frozenset({"1", "2", "3", "4", "5", "6"})

# Field emission order for deterministic output (mirrors the spec layout).
_NODE_KEY_ORDER = (
    "id", "type", "x", "y", "width", "height", "text", "file", "subpath",
    "url", "label", "background", "backgroundStyle", "color",
)
_EDGE_KEY_ORDER = (
    "id", "fromNode", "fromSide", "fromEnd", "toNode", "toSide", "toEnd",
    "color", "label",
)


def _ordered(source: Dict[str, Any], order: Tuple[str, ...]) -> Dict[str, Any]:
    """Return ``source`` with known keys first in *order*, extras sorted last."""
    out: Dict[str, Any] = {}
    for key in order:
        if key in source and source[key] is not None:
            out[key] = source[key]
    for key in sorted(source):
        if key not in order and source[key] is not None:
            out[key] = source[key]
    return out


@dataclass
class Node:
    """A single canvas node (text / file / link / group)."""

    id: str
    type: str
    x: int
    y: int
    width: int
    height: int
    text: Optional[str] = None
    file: Optional[str] = None
    subpath: Optional[str] = None
    url: Optional[str] = None
    label: Optional[str] = None
    background: Optional[str] = None
    backgroundStyle: Optional[str] = None
    color: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Node":
        known = set(_NODE_KEY_ORDER)
        extra = {k: v for k, v in raw.items() if k not in known}
        return cls(
            id=raw.get("id"),                     # type: ignore[arg-type]
            type=raw.get("type"),                 # type: ignore[arg-type]
            x=raw.get("x"),                       # type: ignore[arg-type]
            y=raw.get("y"),                       # type: ignore[arg-type]
            width=raw.get("width"),               # type: ignore[arg-type]
            height=raw.get("height"),             # type: ignore[arg-type]
            text=raw.get("text"),
            file=raw.get("file"),
            subpath=raw.get("subpath"),
            url=raw.get("url"),
            label=raw.get("label"),
            background=raw.get("background"),
            backgroundStyle=raw.get("backgroundStyle"),
            color=raw.get("color"),
            extra=extra,
        )

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        raw.pop("extra", None)
        raw.update(self.extra)
        return _ordered(raw, _NODE_KEY_ORDER)

    @property
    def bbox(self) -> Tuple[int, int, int, int]:
        """Return ``(x, y, x + width, y + height)`` geometry."""
        return (self.x, self.y, self.x + self.width, self.y + self.height)

    def clone(self, **changes: Any) -> "Node":
        """Return a copy with *changes* applied, preserving ``extra`` fields."""
        fields = {
            name: getattr(self, name)
            for name in self.__dataclass_fields__ if name != "extra"
        }
        fields.update(changes)
        return Node(extra=dict(self.extra), **fields)


@dataclass
class Edge:
    """A directed connection between two nodes."""

    id: str
    fromNode: str
    toNode: str
    fromSide: Optional[str] = None
    fromEnd: Optional[str] = None
    toSide: Optional[str] = None
    toEnd: Optional[str] = None
    color: Optional[str] = None
    label: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Edge":
        known = set(_EDGE_KEY_ORDER)
        extra = {k: v for k, v in raw.items() if k not in known}
        return cls(
            id=raw.get("id"),                     # type: ignore[arg-type]
            fromNode=raw.get("fromNode"),         # type: ignore[arg-type]
            toNode=raw.get("toNode"),             # type: ignore[arg-type]
            fromSide=raw.get("fromSide"),
            fromEnd=raw.get("fromEnd"),
            toSide=raw.get("toSide"),
            toEnd=raw.get("toEnd"),
            color=raw.get("color"),
            label=raw.get("label"),
            extra=extra,
        )

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        raw.pop("extra", None)
        raw.update(self.extra)
        return _ordered(raw, _EDGE_KEY_ORDER)

    def clone(self, **changes: Any) -> "Edge":
        """Return a copy with *changes* applied, preserving ``extra`` fields."""
        fields = {
            name: getattr(self, name)
            for name in self.__dataclass_fields__ if name != "extra"
        }
        fields.update(changes)
        return Edge(extra=dict(self.extra), **fields)


@dataclass
class Canvas:
    """Top-level canvas document holding nodes and edges."""

    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Canvas":
        nodes_raw = raw.get("nodes", []) or []
        edges_raw = raw.get("edges", []) or []
        extra = {k: v for k, v in raw.items() if k not in ("nodes", "edges")}
        return cls(
            nodes=[Node.from_dict(n) for n in nodes_raw],
            edges=[Edge.from_dict(e) for e in edges_raw],
            extra=extra,
        )

    def to_dict(self) -> Dict[str, Any]:
        doc: Dict[str, Any] = dict(self.extra)
        doc["nodes"] = [n.to_dict() for n in self.nodes]
        doc["edges"] = [e.to_dict() for e in self.edges]
        # Spec order: nodes then edges, extra keys last (sorted).
        ordered: Dict[str, Any] = {}
        for key in ("nodes", "edges"):
            if key in doc:
                ordered[key] = doc.pop(key)
        ordered.update({k: doc[k] for k in sorted(doc)})
        return ordered

    # -- convenience lookups -------------------------------------------------

    def node_by_id(self, node_id: str) -> Optional[Node]:
        """Return the first node whose id equals *node_id*, else ``None``."""
        return next((n for n in self.nodes if n.id == node_id), None)

    @property
    def node_ids(self) -> List[str]:
        return [n.id for n in self.nodes]

    @property
    def edge_ids(self) -> List[str]:
        return [e.id for e in self.edges]
