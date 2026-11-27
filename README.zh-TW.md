<div align="center">

# CanvasForge 🧵

**零依賴 · 離線優先 · 確定性** 的 JSON Canvas 1.0 工具箱 —— 解析、校驗、圖分析、版面變換與多格式匯出，一個程式庫全部搞定。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#-特性)

🌐 語言：**繁體中文** · [简体中文](README.md) · [English](README.en.md)

</div>

---

## 🎉 介紹

[Obsidian Canvas](https://obsidian.md/canvas) 使用一種名為 **JSON Canvas** 的開放檔案格式（`.canvas`）來存放無限畫布上的節點與連線。規範 1.0 定義了文字、檔案、連結、群組四類節點，以及帶方向、側邊、顏色與標籤的邊。

**CanvasForge** 是一套獨立實作的 Python 工具箱，完整涵蓋 JSON Canvas 1.0 規範。它源自一個樸素的想法：**處理畫布檔案不該依賴龐大的圖形堆疊，也不該連網**。因此它只使用 Python 標準程式庫，能在任意離線環境（CI、指令碼、嵌入式工具、LLM 工作流程）中穩定運行，並且對同一輸入永遠給出同一輸出——這種**確定性**讓它可以安全地用於自動化測試與版本控制。

> 本專案為規範協定的獨立實作，从零編寫，不複製任何現有專案程式碼。

---

## ✨ 特性

- 🧩 **完整模型**：`Node` / `Edge` / `Canvas` 型別化資料類別，確定性序列化，未知欄位無損保留。
- 🔍 **嚴格校驗**：涵蓋規範 1.0 的結構、型別、顏色、引用檢查，輸出附穩定錯誤碼（`E401` 重複 ID、`E403` 懸空邊……）的診斷報告。
- 🕸️ **圖分析**：鄰接表、出入度、連通分量、孤立節點、環偵測、最短路徑、拓撲排序、子圖擷取。
- 📐 **版面變換**：平移、縮放、網格吸附、自動網格排列、原點正規化、适配檢視、鏡像——全部為**純函式**，不修改輸入。
- 🔄 **多格式匯出**：Mermaid 流程圖、Graphviz DOT、Markdown 大綱、純文字輪廓、CSV 清單。
- 🖥️ **雙入口**：既可作為 Python 程式庫呼叫，也提供功能完整的命令列工具。
- 🪶 **零依賴**：僅用標準程式庫，無需連網，無版本衝突，安裝即用。
- 🎯 **確定性**：相同輸入永遠產生相同位元組輸出，對測試與 Git 友善。
- 🧪 **高覆蓋**：61 個單元測試涵蓋每個模組與每條 CLI 子命令。

---

## 🚀 快速開始

需要 Python 3.8 及以上，無需安裝任何第三方依賴。

```bash
git clone https://github.com/gitstq/CanvasForge.git
cd CanvasForge
python3 -m canvasforge info examples/project-board.canvas
```

也可以直接安裝為程式庫：

```bash
pip install .
canvasforge info examples/project-board.canvas
```

---

## 📖 使用指南

### 🧰 作為 Python 程式庫

```python
from canvasforge import load, validate, graph_summary, exporter, layout

# 讀取畫布（離線、純本地）
canvas = load("board.canvas")

# 1) 校驗規範合規性
report = validate(canvas)
if not report.ok:
    for issue in report.errors:
        print(issue)          # [E403] edges[2].toNode: references unknown node ...

# 2) 圖分析
print(graph_summary(canvas))
# {'node_count': 6, 'edge_count': 4, 'has_cycle': False, ...}

# 3) 版面變換（回傳新物件，不改原物件）
snapped = layout.snap_to_grid(canvas, grid=20)
normalized = layout.normalize_origin(snapped, margin=40)

# 4) 匯出為 Mermaid 寫入文件
with open("board.mmd", "w", encoding="utf-8") as f:
    f.write(exporter.to_mermaid(normalized))
```

### ⌨️ 命令列工具

| 命令 | 作用 | 範例 |
|------|------|------|
| `info` | 概覽節點、邊、拓撲 | `canvasforge info board.canvas` |
| `validate` | 規範校驗，`--json` 輸出報告 | `canvasforge validate board.canvas` |
| `export` | 匯出 mermaid/dot/markdown/outline/csv | `canvasforge export board.canvas -f mermaid -o board.mmd` |
| `graph` | 圖分析：components/isolated/cycles/dangling/degrees/topo/path | `canvasforge graph board.canvas --action path --source a --target c` |
| `layout` | 變換：translate/scale/snap/grid/origin/fit/mirror | `canvasforge layout board.canvas --op snap --grid 20 -o out.canvas` |
| `format` | 正規化 JSON 縮排 | `canvasforge format board.canvas -o pretty.canvas` |

查看完整說明：

```bash
python3 -m canvasforge --help
python3 -m canvasforge graph --help
```

### 🧪 執行測試

```bash
python3 -m unittest discover -s tests -v
```

---

## 💡 設計迭代

設計過程中圍繞「正確性、純度、確定性」三個目標做了如下取捨：

| 迭代點 | 決策 | 原因 |
|--------|------|------|
| 依賴 | 零第三方依賴，純標準程式庫 | 保證離線可用、無版本衝突、便於嵌入 |
| 資料建模 | 型別化 dataclass + `extra` 欄位 | 既嚴格遵循規範，又向前相容未知欄位 |
| 校驗輸出 | 結構化 `Issue` + 穩定錯誤碼 | 便於 CI 解析與自動化門禁 |
| 變換語意 | 全部回傳新物件（純函式） | 可組合、可測試、無隱含副作用 |
| 序列化 | 固定欄位順序 + 統一縮排 | 保證位元組級確定性，Git diff 乾淨 |
| 圖演算法 | 迭代式 DFS 而非遞迴 | 避免大畫布觸發遞迴深度限制 |
| 匯出格式 | 抽取公共鄰接映射統一生成 | 保證各格式節點順序一致、可重現 |

> 相容性邊界：目前實作 JSON Canvas **1.0** 規範；未來規範升級將保持 API 向後相容。

---

## 📦 打包部署

一鍵執行測試、建置 sdist + wheel 並產生 SHA256 校驗和：

```bash
./build.sh
```

產物位於 `dist/`：

```text
canvasforge-1.0.0-py3-none-any.whl
canvasforge-1.0.0.tar.gz
SHA256SUMS.txt
```

校驗下載產物：

```bash
sha256sum -c SHA256SUMS.txt
```

CanvasForge 是**程式庫類專案**，依約定不發布二進位 Release；整合方式見上方「使用指南」。程式庫本身適用於 **Windows / macOS / Linux** 任意支援 Python 3.8+ 的平台。

---

## 🤝 貢獻

歡迎貢獻！請先閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)。

- 🐛 提交 Bug：請附帶最小重現的 `.canvas` 檔案、命令、期望與實際結果。
- ✨ 新增功能：請同步補充單元測試與文件。
- 📝 提交規範：遵循 [Angular Commit Convention](https://www.conventionalcommits.org/)（如 `feat(graph): add cycle enumeration`）。
- ✅ 提交前請確保 `python3 -m unittest discover -s tests` 全部通過。

---

## 📄 授權

本專案以 [MIT License](LICENSE) 發布，可自由用於商業與非商業專案。

> JSON Canvas 規範版權歸其各自所有者所有；本專案僅實作對開放規範的支援，不隸屬於 Obsidian 或其他任何組織。
