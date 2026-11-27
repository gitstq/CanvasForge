<div align="center">

# CanvasForge 🧵

**零依赖 · 离线优先 · 确定性** 的 JSON Canvas 1.0 工具箱 —— 解析、校验、图分析、布局变换与多格式导出，一个库全搞定。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#-特性)

🌐 语言：**简体中文** · [繁體中文](README.zh-TW.md) · [English](README.en.md)

</div>

---

## 🎉 介绍

[Obsidian Canvas](https://obsidian.md/canvas) 使用一种名为 **JSON Canvas** 的开放文件格式（`.canvas`）来存放无限画布上的节点与连线。规范 1.0 定义了文本、文件、链接、分组四类节点，以及带方向、侧边、颜色和标签的边。

**CanvasForge** 是一套独立实现的 Python 工具箱，完整覆盖 JSON Canvas 1.0 规范。它诞生于一个朴素的想法：**处理画布文件不该依赖庞大的图形栈，也不该联网**。因此它只用 Python 标准库，能在任意离线环境（CI、脚本、嵌入式工具、LLM 工作流）中稳定运行，并且对同一输入永远给出同一输出——这种**确定性**让它可以安全地用于自动化测试与版本控制。

> 本项目为规范协议的独立实现，从零编写，不复制任何现有项目代码。

---

## ✨ 特性

- 🧩 **完整模型**：`Node` / `Edge` / `Canvas` 类型化数据类，确定性序列化，未知字段无损保留。
- 🔍 **严格校验**：覆盖规范 1.0 的结构、类型、颜色、引用检查，输出带稳定错误码（`E401` 重复 ID、`E403` 悬空边……）的诊断报告。
- 🕸️ **图分析**：邻接表、出入度、连通分量、孤立节点、环检测、最短路径、拓扑排序、子图提取。
- 📐 **布局变换**：平移、缩放、网格吸附、自动网格排布、原点归一、适配视图、镜像——全部为**纯函数**，不修改输入。
- 🔄 **多格式导出**：Mermaid 流程图、Graphviz DOT、Markdown 大纲、纯文本轮廓、CSV 清单。
- 🖥️ **双入口**：既可作为 Python 库调用，也提供功能完整的命令行工具。
- 🪶 **零依赖**：仅用标准库，无需联网，无版本冲突，安装即用。
- 🎯 **确定性**：相同输入永远产生相同字节输出，对测试与 Git 友好。
- 🧪 **高覆盖**：61 个单元测试覆盖每个模块与每条 CLI 子命令。

---

## 🚀 快速开始

需要 Python 3.8 及以上，无需安装任何第三方依赖。

```bash
git clone https://github.com/gitstq/CanvasForge.git
cd CanvasForge
python3 -m canvasforge info examples/project-board.canvas
```

也可以直接安装为库：

```bash
pip install .
canvasforge info examples/project-board.canvas
```

---

## 📖 使用指南

### 🧰 作为 Python 库

```python
from canvasforge import load, validate, graph_summary, exporter, layout

# 读取画布（离线、纯本地）
canvas = load("board.canvas")

# 1) 校验规范合规性
report = validate(canvas)
if not report.ok:
    for issue in report.errors:
        print(issue)          # [E403] edges[2].toNode: references unknown node ...

# 2) 图分析
print(graph_summary(canvas))
# {'node_count': 6, 'edge_count': 4, 'has_cycle': False, ...}

# 3) 布局变换（返回新对象，不改原对象）
snapped = layout.snap_to_grid(canvas, grid=20)
normalized = layout.normalize_origin(snapped, margin=40)

# 4) 导出为 Mermaid 写进文档
with open("board.mmd", "w", encoding="utf-8") as f:
    f.write(exporter.to_mermaid(normalized))
```

### ⌨️ 命令行工具

| 命令 | 作用 | 示例 |
|------|------|------|
| `info` | 概览节点、边、拓扑 | `canvasforge info board.canvas` |
| `validate` | 规范校验，`--json` 输出报告 | `canvasforge validate board.canvas` |
| `export` | 导出 mermaid/dot/markdown/outline/csv | `canvasforge export board.canvas -f mermaid -o board.mmd` |
| `graph` | 图分析：components/isolated/cycles/dangling/degrees/topo/path | `canvasforge graph board.canvas --action path --source a --target c` |
| `layout` | 变换：translate/scale/snap/grid/origin/fit/mirror | `canvasforge layout board.canvas --op snap --grid 20 -o out.canvas` |
| `format` | 规范化 JSON 缩进 | `canvasforge format board.canvas -o pretty.canvas` |

查看完整帮助：

```bash
python3 -m canvasforge --help
python3 -m canvasforge graph --help
```

### 🧪 运行测试

```bash
python3 -m unittest discover -s tests -v
```

---

## 💡 设计迭代

设计过程中围绕“正确性、纯度、确定性”三个目标做了如下取舍：

| 迭代点 | 决策 | 原因 |
|--------|------|------|
| 依赖 | 零第三方依赖，纯标准库 | 保证离线可用、无版本冲突、便于嵌入 |
| 数据建模 | 类型化 dataclass + `extra` 字段 | 既严格遵循规范，又向前兼容未知字段 |
| 校验输出 | 结构化 `Issue` + 稳定错误码 | 便于 CI 解析与自动化门禁 |
| 变换语义 | 全部返回新对象（纯函数） | 可组合、可测试、无隐式副作用 |
| 序列化 | 固定字段顺序 + 统一缩进 | 保证字节级确定性，Git diff 干净 |
| 图算法 | 迭代式 DFS 而非递归 | 避免大画布触发递归深度限制 |
| 导出格式 | 抽取公共邻居映射统一生成 | 保证各格式节点顺序一致、可复现 |

> 兼容性边界：当前实现 JSON Canvas **1.0** 规范；未来规范升级将保持 API 向后兼容。

---

## 📦 打包部署

一键运行测试、构建 sdist + wheel 并生成 SHA256 校验和：

```bash
./build.sh
```

产物位于 `dist/`：

```text
canvasforge-1.0.0-py3-none-any.whl
canvasforge-1.0.0.tar.gz
SHA256SUMS.txt
```

校验下载产物：

```bash
sha256sum -c SHA256SUMS.txt
```

CanvasForge 是**库类项目**，按约定不发布二进制 Release；集成方式见上方「使用指南」。库本身适用于 **Windows / macOS / Linux** 任意支持 Python 3.8+ 的平台。

---

## 🤝 贡献

欢迎贡献！请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

- 🐛 提交 Bug：请附带最小复现的 `.canvas` 文件、命令、期望与实际结果。
- ✨ 新增功能：请同步补充单元测试与文档。
- 📝 提交规范：遵循 [Angular Commit Convention](https://www.conventionalcommits.org/)（如 `feat(graph): add cycle enumeration`）。
- ✅ 提交前请确保 `python3 -m unittest discover -s tests` 全部通过。

---

## 📄 协议

本项目以 [MIT License](LICENSE) 发布，可自由用于商业与非商业项目。

> JSON Canvas 规范版权归其各自所有者所有；本项目仅实现对开放规范的支持，不隶属于 Obsidian 或其他任何组织。
