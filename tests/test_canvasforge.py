"""Comprehensive unit tests for CanvasForge (stdlib unittest only)."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from canvasforge import (Canvas, CanvasError, Edge, Node, __version__,
                         dump, dumps, exporter, graph, is_valid, layout,
                         load, loads, validate)
from canvasforge.cli import main


SAMPLE = {
    "nodes": [
        {"id": "a", "type": "text", "x": 0, "y": 0, "width": 100, "height": 50, "text": "Hello"},
        {"id": "b", "type": "link", "x": 200, "y": 0, "width": 100, "height": 50, "url": "https://example.com"},
        {"id": "c", "type": "file", "x": 100, "y": 100, "width": 80, "height": 40, "file": "notes.md"},
        {"id": "g", "type": "group", "x": -10, "y": -10, "width": 400, "height": 200, "label": "All"},
    ],
    "edges": [
        {"id": "e1", "fromNode": "a", "toNode": "b", "toEnd": "arrow"},
        {"id": "e2", "fromNode": "b", "toNode": "c"},
    ],
}


def make_canvas() -> Canvas:
    return Canvas.from_dict(json.loads(json.dumps(SAMPLE)))


class TestModel(unittest.TestCase):
    def test_roundtrip(self):
        canvas = make_canvas()
        self.assertEqual(canvas.to_dict(), SAMPLE)

    def test_bbox(self):
        node = Node(id="n", type="text", x=5, y=7, width=10, height=20)
        self.assertEqual(node.bbox, (5, 7, 15, 27))

    def test_extra_preserved(self):
        raw = {"id": "n", "type": "text", "x": 0, "y": 0, "width": 1, "height": 1,
               "text": "x", "customField": 42}
        node = Node.from_dict(raw)
        self.assertEqual(node.extra, {"customField": 42})
        self.assertEqual(node.to_dict()["customField"], 42)

    def test_node_by_id(self):
        c = make_canvas()
        self.assertIsNotNone(c.node_by_id("b"))
        self.assertIsNone(c.node_by_id("missing"))


class TestParser(unittest.TestCase):
    def test_loads_and_dumps(self):
        canvas = loads(json.dumps(SAMPLE))
        text = dumps(canvas)
        self.assertEqual(loads(text).to_dict(), SAMPLE)

    def test_deterministic(self):
        canvas = make_canvas()
        self.assertEqual(dumps(canvas), dumps(canvas))

    def test_bad_json(self):
        with self.assertRaises(CanvasError):
            loads("{not json}")

    def test_bad_top_level(self):
        with self.assertRaises(CanvasError):
            loads("[]")

    def test_bad_nodes_type(self):
        with self.assertRaises(CanvasError):
            loads('{"nodes": 5}')

    def test_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "board.canvas")
            dump(path, make_canvas())
            self.assertEqual(load(path).to_dict(), SAMPLE)

    def test_unicode_preserved(self):
        raw = {"nodes": [{"id": "n", "type": "text", "x": 0, "y": 0, "width": 1,
                          "height": 1, "text": "中文节点"}], "edges": []}
        text = dumps(from_object(raw), ensure_ascii=False)
        self.assertIn("中文节点", text)


from canvasforge.parser import from_object  # noqa: E402


class TestValidator(unittest.TestCase):
    def test_valid_sample(self):
        report = validate(make_canvas())
        self.assertTrue(report.ok, [str(i) for i in report.issues])
        self.assertTrue(is_valid(make_canvas()))

    def test_empty_canvas_valid(self):
        self.assertTrue(validate(Canvas()).ok)

    def test_duplicate_node_id(self):
        c = make_canvas()
        c.nodes.append(Node(id="a", type="text", x=0, y=0, width=1, height=1, text="dup"))
        codes = [i.code for i in validate(c).errors]
        self.assertIn("E401", codes)

    def test_duplicate_edge_id(self):
        c = make_canvas()
        c.edges.append(Edge(id="e1", fromNode="a", toNode="c"))
        self.assertIn("E402", [i.code for i in validate(c).errors])

    def test_dangling_edge(self):
        c = make_canvas()
        c.edges.append(Edge(id="e3", fromNode="a", toNode="ghost"))
        self.assertIn("E404", [i.code for i in validate(c).errors])

    def test_invalid_type(self):
        c = make_canvas()
        c.nodes[0].type = "bubble"
        self.assertIn("E202", [i.code for i in validate(c).errors])

    def test_invalid_color(self):
        c = make_canvas()
        c.nodes[0].color = "red"
        self.assertIn("E204", [i.code for i in validate(c).errors])

    def test_valid_hex_color(self):
        c = make_canvas()
        c.nodes[0].color = "#FF00AA"
        self.assertTrue(validate(c).ok)

    def test_subpath_must_start_hash(self):
        c = Canvas(nodes=[Node(id="f", type="file", x=0, y=0, width=1, height=1,
                               file="a.md", subpath="heading")], edges=[])
        self.assertIn("E207", [i.code for i in validate(c).errors])

    def test_invalid_side(self):
        c = make_canvas()
        c.edges[0].fromSide = "diagonal"
        self.assertIn("E303", [i.code for i in validate(c).errors])

    def test_self_loop_warning(self):
        c = Canvas(nodes=[Node(id="a", type="text", x=0, y=0, width=1, height=1, text="x")],
                   edges=[Edge(id="e", fromNode="a", toNode="a")])
        report = validate(c)
        self.assertTrue(report.ok)
        self.assertIn("W506", [i.code for i in report.warnings])

    def test_bool_not_int(self):
        c = make_canvas()
        c.nodes[0].x = True  # type: ignore[assignment]
        self.assertIn("E203", [i.code for i in validate(c).errors])

    def test_report_dict(self):
        d = validate(make_canvas()).to_dict()
        self.assertTrue(d["ok"])
        self.assertEqual(d["error_count"], 0)


class TestGraph(unittest.TestCase):
    def test_adjacency(self):
        adj = graph.adjacency(make_canvas())
        self.assertEqual(adj["a"], ["b"])
        self.assertEqual(adj["c"], [])
        self.assertIn("g", adj)

    def test_degrees(self):
        deg = graph.degrees(make_canvas())
        self.assertEqual(deg["a"], (0, 1))
        self.assertEqual(deg["b"], (1, 1))
        self.assertEqual(deg["c"], (1, 0))

    def test_isolated(self):
        self.assertEqual(graph.isolated_nodes(make_canvas()), ["g"])

    def test_components(self):
        comps = graph.connected_components(make_canvas())
        self.assertEqual(len(comps), 2)  # {a,b,c} and {g}

    def test_shortest_path(self):
        self.assertEqual(graph.shortest_path(make_canvas(), "a", "c"), ["a", "b", "c"])
        self.assertIsNone(graph.shortest_path(make_canvas(), "c", "a"))

    def test_reachable(self):
        self.assertEqual(graph.reachable(make_canvas(), "a"), {"b", "c"})

    def test_cycle_detection(self):
        self.assertFalse(graph.has_cycle(make_canvas()))
        c = make_canvas()
        c.edges.append(Edge(id="e3", fromNode="c", toNode="a"))
        self.assertTrue(graph.has_cycle(c))
        self.assertTrue(graph.find_cycles(c))
        self.assertIsNone(graph.topological_order(c))

    def test_topological_order(self):
        order = graph.topological_order(make_canvas())
        self.assertIsNotNone(order)
        self.assertEqual(order.index("a"), 0)

    def test_dangling_edges(self):
        c = make_canvas()
        e = Edge(id="bad", fromNode="a", toNode="ghost")
        c.edges.append(e)
        self.assertEqual(graph.dangling_edges(c), [e])

    def test_subgraph(self):
        nodes, edges = graph.subgraph(make_canvas(), ["a", "b"])
        self.assertEqual(len(nodes), 2)
        self.assertEqual(len(edges), 1)

    def test_summary(self):
        s = graph.graph_summary(make_canvas())
        self.assertEqual(s["node_count"], 4)
        self.assertEqual(s["edge_count"], 2)
        self.assertEqual(s["component_count"], 2)


class TestLayout(unittest.TestCase):
    def test_bounds(self):
        # group node g spans (-10,-10)..(390,190), dominating the bbox
        self.assertEqual(layout.bounds(make_canvas()), (-10, -10, 390, 190))
        self.assertIsNone(layout.bounds(Canvas()))

    def test_translate_pure(self):
        c = make_canvas()
        moved = layout.translate(c, 10, 20)
        self.assertEqual(moved.nodes[0].x, 10)
        self.assertEqual(c.nodes[0].x, 0)  # original unchanged

    def test_scale(self):
        scaled = layout.scale(make_canvas(), 2.0)
        self.assertEqual(scaled.nodes[0].width, 200)
        with self.assertRaises(ValueError):
            layout.scale(make_canvas(), 0)

    def test_snap(self):
        c = Canvas(nodes=[Node(id="n", type="text", x=7, y=13, width=33, height=44)],
                   edges=[])
        snapped = layout.snap_to_grid(c, 10)
        self.assertEqual((snapped.nodes[0].x, snapped.nodes[0].y), (10, 10))
        self.assertEqual((snapped.nodes[0].width, snapped.nodes[0].height), (30, 40))

    def test_normalize_origin(self):
        norm = layout.normalize_origin(make_canvas())
        self.assertEqual(layout.bounds(norm)[:2], (0, 0))

    def test_auto_grid(self):
        gridded = layout.auto_layout_grid(make_canvas(), columns=2, gap=10)
        self.assertEqual([n.id for n in gridded.nodes], ["a", "b", "c", "g"])
        self.assertEqual(gridded.nodes[0].x, 0)

    def test_mirror(self):
        m = layout.mirror(make_canvas(), "x")
        # mirroring around bbox centre preserves the bounding box
        self.assertEqual(layout.bounds(m), layout.bounds(make_canvas()))
        # double mirror restores every original position
        for n1, n2 in zip(layout.mirror(m, "x").nodes, make_canvas().nodes):
            self.assertEqual((n1.x, n1.y, n1.width, n1.height),
                             (n2.x, n2.y, n2.width, n2.height))
        with self.assertRaises(ValueError):
            layout.mirror(make_canvas(), "z")

    def test_fit_view(self):
        fitted = layout.fit_view(make_canvas(), 400, 300)
        b = layout.bounds(fitted)
        self.assertLessEqual(b[2], 400)
        self.assertLessEqual(b[3], 300)

    def test_summary(self):
        s = layout.layout_summary(make_canvas())
        self.assertFalse(s["empty"])
        self.assertEqual(s["node_count"], 4)


class TestExporter(unittest.TestCase):
    def test_all_formats(self):
        c = make_canvas()
        for fmt in ["mermaid", "dot", "markdown", "outline", "csv"]:
            text = exporter.export(c, fmt)
            self.assertIsInstance(text, str)
            self.assertGreater(len(text), 0)

    def test_mermaid_content(self):
        text = exporter.to_mermaid(make_canvas())
        self.assertIn("flowchart LR", text)
        self.assertIn("-->", text)

    def test_dot_content(self):
        text = exporter.to_dot(make_canvas())
        self.assertIn("digraph canvas", text)
        self.assertIn("->", text)

    def test_unknown_format(self):
        with self.assertRaises(ValueError):
            exporter.export(make_canvas(), "png")

    def test_mermaid_skips_dangling(self):
        c = make_canvas()
        c.edges.append(Edge(id="bad", fromNode="a", toNode="ghost"))
        self.assertNotIn("ghost", exporter.to_mermaid(c))


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "board.canvas")
        dump(self.path, make_canvas())

    def tearDown(self):
        self.dir.cleanup()

    def run_cli(self, argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(argv)
        return code, out.getvalue()

    def test_version(self):
        with self.assertRaises(SystemExit):
            main(["--version"])

    def test_info(self):
        code, out = self.run_cli(["info", self.path])
        self.assertEqual(code, 0)
        self.assertIn("nodes : 4", out)

    def test_info_json(self):
        code, out = self.run_cli(["info", self.path, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["nodes"], 4)

    def test_validate_ok(self):
        code, out = self.run_cli(["validate", self.path])
        self.assertEqual(code, 0)
        self.assertIn("OK", out)

    def test_validate_fail(self):
        c = make_canvas()
        c.edges.append(Edge(id="e3", fromNode="a", toNode="ghost"))
        bad = os.path.join(self.dir.name, "bad.canvas")
        dump(bad, c)
        code, out = self.run_cli(["validate", bad])
        self.assertEqual(code, 1)
        self.assertIn("INVALID", out)

    def test_export(self):
        code, out = self.run_cli(["export", self.path, "-f", "mermaid"])
        self.assertEqual(code, 0)
        self.assertIn("flowchart", out)

    def test_graph_actions(self):
        for action in ["components", "isolated", "cycles", "dangling", "degrees", "topo"]:
            code, out = self.run_cli(["graph", self.path, "--action", action, "--json"])
            self.assertEqual(code, 0, f"{action} failed")

    def test_graph_path(self):
        code, out = self.run_cli(["graph", self.path, "--action", "path",
                                  "--source", "a", "--target", "c", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), ["a", "b", "c"])

    def test_layout_write(self):
        target = os.path.join(self.dir.name, "out.canvas")
        code, _ = self.run_cli(["layout", self.path, "--op", "translate",
                                "--dx", "5", "--dy", "5", "-o", target])
        self.assertEqual(code, 0)
        self.assertEqual(load(target).nodes[0].x, 5)

    def test_format(self):
        code, out = self.run_cli(["format", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(loads(out).to_dict(), SAMPLE)

    def test_bad_file(self):
        code, _ = self.run_cli(["info", os.path.join(self.dir.name, "nope.canvas")])
        self.assertEqual(code, 1)


class TestVersion(unittest.TestCase):
    def test_version_string(self):
        self.assertEqual(__version__, "1.0.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
