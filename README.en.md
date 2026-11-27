<div align="center">

# CanvasForge 🧵

A **zero-dependency, offline-first, deterministic** toolkit for JSON Canvas 1.0 — parsing, validation, graph analysis, layout transforms and multi-format export in one library.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#-features)

🌐 Language: **English** · [简体中文](README.md) · [繁體中文](README.zh-TW.md)

</div>

---

## 🎉 Introduction

[Obsidian Canvas](https://obsidian.md/canvas) stores nodes and connections on an infinite canvas using an open file format called **JSON Canvas** (`.canvas`). Version 1.0 of the spec defines four node types — text, file, link and group — plus directed edges carrying sides, colors and labels.

**CanvasForge** is an independent Python implementation covering the full JSON Canvas 1.0 specification. It grew from a simple belief: **working with canvas files should not require a heavy graphics stack or a network connection**. Built on the standard library alone, it runs reliably in any offline environment — CI pipelines, scripts, embedded tools and LLM workflows — and always produces the same output for the same input. That **determinism** makes it safe for automated testing and version control.

> This project is an independent implementation of an open specification, written from scratch. No code from existing projects is copied.

---

## ✨ Features

- 🧩 **Complete model**: typed `Node` / `Edge` / `Canvas` dataclasses, deterministic serialization, lossless preservation of unknown fields.
- 🔍 **Strict validation**: structural, type, color and reference checks from spec 1.0, with stable error codes (`E401` duplicate ID, `E403` dangling edge, …).
- 🕸️ **Graph analysis**: adjacency, in/out degrees, connected components, isolated nodes, cycle detection, shortest paths, topological order and subgraph extraction.
- 📐 **Layout transforms**: translate, scale, grid snap, auto-grid, normalize origin, fit view and mirror — all **pure functions** that never mutate their input.
- 🔄 **Multi-format export**: Mermaid flowchart, Graphviz DOT, Markdown outline, plain-text outline and CSV inventory.
- 🖥️ **Dual entry points**: usable as a Python library and through a full-featured CLI.
- 🪶 **Zero dependencies**: standard library only, no network, no version conflicts, ready out of the box.
- 🎯 **Deterministic**: identical input always yields identical bytes — friendly to tests and Git.
- 🧪 **High coverage**: 61 unit tests covering every module and every CLI subcommand.

---

## 🚀 Quick Start

Requires Python 3.8+, with no third-party dependencies.

```bash
git clone https://github.com/gitstq/CanvasForge.git
cd CanvasForge
python3 -m canvasforge info examples/project-board.canvas
```

Or install it as a library:

```bash
pip install .
canvasforge info examples/project-board.canvas
```

---

## 📖 Usage Guide

### 🧰 As a Python library

```python
from canvasforge import load, validate, graph_summary, exporter, layout

# Load a canvas (offline, purely local)
canvas = load("board.canvas")

# 1) Check spec compliance
report = validate(canvas)
if not report.ok:
    for issue in report.errors:
        print(issue)          # [E403] edges[2].toNode: references unknown node ...

# 2) Graph analysis
print(graph_summary(canvas))
# {'node_count': 6, 'edge_count': 4, 'has_cycle': False, ...}

# 3) Layout transforms (return new objects, input untouched)
snapped = layout.snap_to_grid(canvas, grid=20)
normalized = layout.normalize_origin(snapped, margin=40)

# 4) Export to Mermaid for your docs
with open("board.mmd", "w", encoding="utf-8") as f:
    f.write(exporter.to_mermaid(normalized))
```

### ⌨️ Command-line interface

| Command | Purpose | Example |
|---------|---------|---------|
| `info` | Summarise nodes, edges and topology | `canvasforge info board.canvas` |
| `validate` | Spec validation; `--json` emits a report | `canvasforge validate board.canvas` |
| `export` | Export to mermaid/dot/markdown/outline/csv | `canvasforge export board.canvas -f mermaid -o board.mmd` |
| `graph` | Topology: components/isolated/cycles/dangling/degrees/topo/path | `canvasforge graph board.canvas --action path --source a --target c` |
| `layout` | Transforms: translate/scale/snap/grid/origin/fit/mirror | `canvasforge layout board.canvas --op snap --grid 20 -o out.canvas` |
| `format` | Normalise JSON indentation | `canvasforge format board.canvas -o pretty.canvas` |

Full help:

```bash
python3 -m canvasforge --help
python3 -m canvasforge graph --help
```

### 🧪 Running tests

```bash
python3 -m unittest discover -s tests -v
```

---

## 💡 Design & Iteration

The design balances three goals — **correctness, purity and determinism**:

| Area | Decision | Rationale |
|------|----------|-----------|
| Dependencies | Standard library only | Guarantees offline use, no conflicts, easy embedding |
| Data model | Typed dataclasses + `extra` field | Strict spec compliance while staying forward-compatible |
| Validation output | Structured `Issue` + stable codes | Easy CI parsing and automated gates |
| Transform semantics | All return new objects (pure) | Composable, testable, no hidden side effects |
| Serialisation | Fixed field order + uniform indent | Byte-level determinism, clean Git diffs |
| Graph algorithms | Iterative DFS over recursion | Avoids recursion-depth limits on large canvases |
| Export formats | Shared neighbour map for all renderers | Consistent, reproducible node ordering |

> Compatibility scope: the current implementation targets JSON Canvas **1.0**; future spec revisions will keep the API backward-compatible.

---

## 📦 Packaging & Deployment

One command runs the tests, builds an sdist + wheel and writes SHA256 checksums:

```bash
./build.sh
```

Artifacts land in `dist/`:

```text
canvasforge-1.0.0-py3-none-any.whl
canvasforge-1.0.0.tar.gz
SHA256SUMS.txt
```

Verify a download:

```bash
sha256sum -c SHA256SUMS.txt
```

CanvasForge is a **library**, so by convention it publishes no binary Release; see *Usage Guide* for integration examples. The library runs on **Windows / macOS / Linux** anywhere Python 3.8+ is available.

---

## 🤝 Contributing

Contributions are welcome — please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

- 🐛 Report a bug: include a minimal `.canvas` reproduction, the command, expected and actual results.
- ✨ Add a feature: include accompanying unit tests and documentation.
- 📝 Commit convention: follow the [Angular Commit Convention](https://www.conventionalcommits.org/) (e.g. `feat(graph): add cycle enumeration`).
- ✅ Before submitting, make sure `python3 -m unittest discover -s tests` passes.

---

## 📄 License

Released under the [MIT License](LICENSE); free for commercial and non-commercial use.

> The JSON Canvas specification is copyright of its respective owners. This project merely implements support for an open specification and is not affiliated with Obsidian or any other organisation.
