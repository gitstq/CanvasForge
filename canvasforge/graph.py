"""Graph analysis for canvas edge topology.

A canvas is a directed graph where nodes are vertices and edges are arcs.
This module offers deterministic, dependency-free algorithms for connectivity,
degree analysis, cycle detection, reachability, and subgraph extraction.
"""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .model import Canvas, Edge, Node

__all__ = [
    "adjacency", "degrees", "isolated_nodes", "connected_components",
    "weak_components", "has_cycle", "find_cycles", "reachable", "shortest_path",
    "subgraph", "dangling_edges", "topological_order", "graph_summary",
]


def adjacency(canvas: Canvas) -> Dict[str, List[str]]:
    """Return an adjacency map ``node_id -> [target ids]``.

    Both endpoints are guaranteed to appear as keys even when isolated.  Target
    lists are de-duplicated and sorted for deterministic output.
    """
    adj: Dict[str, Set[str]] = {n.id: set() for n in canvas.nodes if isinstance(n.id, str)}
    for edge in canvas.edges:
        if edge.fromNode in adj:
            adj[edge.fromNode].add(edge.toNode)
    return {k: sorted(v) for k, v in adj.items()}


def degrees(canvas: Canvas) -> Dict[str, Tuple[int, int]]:
    """Return ``node_id -> (in_degree, out_degree)``."""
    indeg: Dict[str, int] = defaultdict(int)
    outdeg: Dict[str, int] = defaultdict(int)
    for n in canvas.nodes:
        indeg.setdefault(n.id, 0)
        outdeg.setdefault(n.id, 0)
    for edge in canvas.edges:
        outdeg[edge.fromNode] += 1
        indeg[edge.toNode] += 1
    return {n.id: (indeg[n.id], outdeg[n.id]) for n in canvas.nodes}


def isolated_nodes(canvas: Canvas) -> List[str]:
    """Return sorted ids of nodes incident to no edge."""
    touched: Set[str] = set()
    for edge in canvas.edges:
        touched.add(edge.fromNode)
        touched.add(edge.toNode)
    return sorted(n.id for n in canvas.nodes if n.id not in touched)


def weak_components(canvas: Canvas) -> List[List[str]]:
    """Return weakly-connected components (direction ignored), sorted."""
    parent: Dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    for n in canvas.nodes:
        find(n.id)
    for edge in canvas.edges:
        if edge.fromNode in parent and edge.toNode in parent:
            union(edge.fromNode, edge.toNode)

    groups: Dict[str, List[str]] = defaultdict(list)
    for node_id in parent:
        groups[find(node_id)].append(node_id)

    result = [sorted(members) for members in groups.values()]
    result.sort(key=lambda c: (len(c), c))
    return result


def connected_components(canvas: Canvas) -> List[List[str]]:
    """Alias for :func:`weak_components` (the practical notion for canvases)."""
    return weak_components(canvas)


def has_cycle(canvas: Canvas) -> bool:
    """Return True if the directed graph contains at least one cycle."""
    adj = adjacency(canvas)
    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {n: WHITE for n in adj}

    def visit(start: str) -> bool:
        stack: List[Tuple[str, int]] = [(start, 0)]
        color[start] = GRAY
        while stack:
            node, idx = stack[-1]
            neighbours = adj[node]
            if idx < len(neighbours):
                nxt = neighbours[idx]
                stack[-1] = (node, idx + 1)
                if color.get(nxt, BLACK) == GRAY:
                    return True
                if color.get(nxt, BLACK) == WHITE:
                    color[nxt] = GRAY
                    stack.append((nxt, 0))
            else:
                color[node] = BLACK
                stack.pop()
        return False

    for node_id in adj:
        if color[node_id] == WHITE and visit(node_id):
            return True
    return False


def find_cycles(canvas: Canvas, limit: int = 64) -> List[List[str]]:
    """Enumerate simple directed cycles (up to *limit*) as sorted id lists."""
    adj = adjacency(canvas)
    cycles: Set[Tuple[str, ...]] = set()

    def dfs(start: str, current: str, visited: Set[str], path: List[str]) -> None:
        if len(cycles) >= limit:
            return
        for nxt in adj.get(current, []):
            if nxt == start and len(path) >= 1:
                cycles.add(tuple(sorted(path)))
            elif nxt not in visited and nxt > start:  # canonical: start is min
                visited.add(nxt)
                path.append(nxt)
                dfs(start, nxt, visited, path)
                path.pop()
                visited.remove(nxt)

    for node_id in sorted(adj):
        dfs(node_id, node_id, {node_id}, [node_id])
    return [list(c) for c in sorted(cycles)]


def reachable(canvas: Canvas, start: str) -> Set[str]:
    """Return all node ids reachable from *start* (excluding *start* itself)."""
    adj = adjacency(canvas)
    if start not in adj:
        return set()
    seen: Set[str] = set()
    queue = deque(adj[start])
    while queue:
        nxt = queue.popleft()
        if nxt in seen:
            continue
        seen.add(nxt)
        queue.extend(adj.get(nxt, []))
    seen.discard(start)
    return seen


def shortest_path(canvas: Canvas, source: str, target: str) -> Optional[List[str]]:
    """Return the shortest directed path from *source* to *target*, or None."""
    if source == target:
        return [source]
    adj = adjacency(canvas)
    if source not in adj or target not in adj:
        return None
    prev: Dict[str, Optional[str]] = {source: None}
    queue = deque([source])
    while queue:
        node = queue.popleft()
        for nxt in adj.get(node, []):
            if nxt not in prev:
                prev[nxt] = node
                if nxt == target:
                    path: List[str] = []
                    cur: Optional[str] = target
                    while cur is not None:
                        path.append(cur)
                        cur = prev[cur]
                    return list(reversed(path))
                queue.append(nxt)
    return None


def subgraph(canvas: Canvas, node_ids: Iterable[str]) -> Tuple[List[Node], List[Edge]]:
    """Extract nodes whose ids are in *node_ids* plus edges fully inside them."""
    keep = set(node_ids)
    nodes = [n for n in canvas.nodes if n.id in keep]
    edges = [e for e in canvas.edges if e.fromNode in keep and e.toNode in keep]
    return nodes, edges


def dangling_edges(canvas: Canvas) -> List[Edge]:
    """Return edges that reference at least one non-existent node."""
    known = {n.id for n in canvas.nodes}
    return [e for e in canvas.edges if e.fromNode not in known or e.toNode not in known]


def topological_order(canvas: Canvas) -> Optional[List[str]]:
    """Kahn's algorithm; returns None if a cycle prevents a full ordering."""
    indeg: Dict[str, int] = {n.id: 0 for n in canvas.nodes}
    out: Dict[str, List[str]] = {n.id: [] for n in canvas.nodes}
    for edge in canvas.edges:
        if edge.fromNode in indeg and edge.toNode in indeg:
            indeg[edge.toNode] += 1
            out[edge.fromNode].append(edge.toNode)
    queue = deque(sorted(k for k, v in indeg.items() if v == 0))
    order: List[str] = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for nxt in sorted(out[node]):
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)
    if len(order) != len(indeg):
        return None
    return order


def graph_summary(canvas: Canvas) -> Dict[str, object]:
    """Return a deterministic dictionary summarizing the graph topology."""
    deg = degrees(canvas)
    return {
        "node_count": len(canvas.nodes),
        "edge_count": len(canvas.edges),
        "isolated_nodes": isolated_nodes(canvas),
        "component_count": len(weak_components(canvas)),
        "components": weak_components(canvas),
        "has_cycle": has_cycle(canvas),
        "dangling_edge_count": len(dangling_edges(canvas)),
        "max_in_degree": max((v[0] for v in deg.values()), default=0),
        "max_out_degree": max((v[1] for v in deg.values()), default=0),
    }
