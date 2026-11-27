"""Parsing and serialisation for JSON Canvas documents.

Design goals:

* **Offline** – only the Python standard library is used.
* **Deterministic** – serialisation always emits the same byte stream for the
  same document, thanks to ordered dictionaries and a fixed indent.
* **Safe** – parsing never executes code; malformed input raises a documented
  exception instead of failing with an opaque traceback.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Union

from .model import Canvas, Edge, Node

__all__ = ["CanvasError", "loads", "load", "dumps", "dump", "from_object"]


class CanvasError(ValueError):
    """Raised when input is not a valid JSON Canvas structure."""


def from_object(obj: Dict[str, Any]) -> Canvas:
    """Build a :class:`Canvas` from an already-decoded JSON object.

    Only a shallow structural check is performed here; full spec validation is
    the responsibility of :mod:`canvasforge.validator`.
    """
    if not isinstance(obj, dict):
        raise CanvasError("Top-level JSON value must be an object")
    nodes = obj.get("nodes", [])
    edges = obj.get("edges", [])
    if not isinstance(nodes, list):
        raise CanvasError("'nodes' must be an array")
    if not isinstance(edges, list):
        raise CanvasError("'edges' must be an array")
    for i, n in enumerate(nodes):
        if not isinstance(n, dict):
            raise CanvasError(f"nodes[{i}] must be an object")
    for i, e in enumerate(edges):
        if not isinstance(e, dict):
            raise CanvasError(f"edges[{i}] must be an object")
    return Canvas.from_dict(obj)


def loads(text: str) -> Canvas:
    """Parse a JSON Canvas document from a string."""
    if not isinstance(text, str):
        raise CanvasError("Input must be a string")
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CanvasError(f"Invalid JSON at line {exc.lineno} column {exc.colno}: {exc.msg}") from exc
    return from_object(obj)


def load(path: Union[str, os.PathLike]) -> Canvas:
    """Parse a JSON Canvas document from a UTF-8 file path."""
    with open(path, "r", encoding="utf-8") as fh:
        return loads(fh.read())


def dumps(canvas: Canvas, indent: int = 2, sort_keys: bool = False,
          ensure_ascii: bool = False) -> str:
    """Serialise *canvas* deterministically.

    ``sort_keys=False`` is the default because field order is already fixed by
    the model; setting it to ``True`` gives an alphabetically sorted variant,
    which is also fully deterministic.
    """
    text = json.dumps(
        canvas.to_dict(),
        indent=indent,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
    )
    return text + "\n"


def dump(path: Union[str, os.PathLike], canvas: Canvas, **kwargs: Any) -> None:
    """Write *canvas* to *path* using :func:`dumps`."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dumps(canvas, **kwargs))
