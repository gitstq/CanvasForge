# Changelog

All notable changes to this project are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-11-27

### Added

- `feat(model)`: typed `Node`, `Edge`, `Canvas` model with deterministic serialization.
- `feat(parser)`: offline JSON parsing/serialization with clear `CanvasError` diagnostics.
- `feat(validator)`: full JSON Canvas 1.0 validation with stable error codes (`E1xx`–`E4xx`, `W5xx`).
- `feat(graph)`: adjacency, degrees, isolated nodes, connected components, cycle detection,
  reachability, shortest path, topological order and subgraph extraction.
- `feat(layout)`: bounds, translate, scale, grid snap, auto-grid, normalize origin,
  fit view and mirror — all pure and deterministic.
- `feat(exporter)`: Mermaid, Graphviz DOT, Markdown, outline and CSV exporters.
- `feat(cli)`: `info`, `validate`, `export`, `graph`, `layout`, `format` subcommands.
- `feat(python-api)`: stable public API re-exported from the top-level package.
- `test`: 61 unit tests covering every module and CLI subcommand.
- `docs`: Simplified Chinese, Traditional Chinese and English READMEs.
- `build`: one-command `build.sh` producing source and wheel distributions with checksums.

[1.0.0]: https://github.com/gitstq/CanvasForge/releases/tag/v1.0.0
