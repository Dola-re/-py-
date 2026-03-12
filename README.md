# 定理提取流程说明

本文档以 **High-Dimensional Probability (2e)** 为例，说明从 Markdown 源文件中提取目录和定理的完整流程，以及如何运行相关代码。

---

## 一、目录结构

```
theorem_data/
└── books/
    ├── HDP-2.md                    # 源 Markdown 文件（需事先准备）
    └── HDP-2/
        ├── extraction_rules.py      # 提取规则模块（被其他脚本调用）
        ├── extract_toc.py          # 步骤 1：提取目录
        ├── extract_theorems.py     # 步骤 2：提取定理并填充到目录
        ├── HDP-2_toc.json          # 中间产物：纯目录结构
        └── HDP-2_toc_with_items.json  # 最终产物：带定理的目录
```

---

## 二、三个 Python 文件的作用

### 1. `extraction_rules.py` —— 提取规则模块

**作用**：定义从 Markdown 文本中识别和提取定理、定义、命题、引理、推论及其证明的规则，供 `extract_theorems.py` 调用。

**核心逻辑**：

| 组件 | 说明 |
|------|------|
| `TITLE_PATTERN` | 匹配 `Theorem 1.2`、`Definition 2.1`、`Proposition 3.4` 等标题行 |
| `PROOF_START_PATTERN` | 匹配证明开始行（`Proof` 或 `Proof.`） |
| `CONTENT_STOP_PATTERN` | 遇到 `Proof`、`Example`、`#`、`Exercise` 等则停止陈述块 |
| `PROOF_END_PHRASES` | 证明结束提示词，如 "the proof is complete"、"to complete the proof" 等 |
| `should_exclude()` | 排除误匹配行（如 "For example"、"By Theorem" 等） |
| `extract_blocks_in_range()` | 在指定行范围内提取所有定理/定义/命题/引理/推论块 |
| `extract_items_in_range()` | 对 `extract_blocks_in_range` 的封装，保持接口一致 |

**输出结构**：返回字典，键为 `definitions`、`theorems`、`propositions`、`lemmas`、`corollaries`，值为包含 `line`、`content`、`proof`（如有）的列表。

---

### 2. `extract_toc.py` —— 提取目录

**作用**：从 `HDP-2.md` 中解析所有 `# ` 开头的标题，按层级构建目录树，并输出为 JSON。

**流程**：

1. **`parse_headings()`**：逐行读取 Markdown，收集所有 `# ` 开头的标题及其行号。
2. **`classify_heading()`**：将标题分类为：
   - `chapter_title`：章节名（如 "Appetizer"）
   - `section`：节（如 `1.1`、`2.6`）
   - `subsection`：小节（如 `1.1.1`、`2.6.1`）
   - `exercise`：习题
   - `appendix`：附录（Bibliography、Index 等）
   - `noise`：定理/定义/Example 等标题（不作为目录节点）
   - `notes`：Notes 小节
3. **`build_toc()`**：在 `content_start`～`content_end` 行范围内过滤，按层级构建树形结构。
4. **输出**：写入 `HDP-2_toc.json`，包含 `book`、`source`、`structure` 字段。

**重要常量**：

- `CONTENT_START = 286`：正文起始行
- `CONTENT_END = 14305`：正文结束行

---

### 3. `extract_theorems.py` —— 提取定理并填充到目录

**作用**：读取 `HDP-2_toc.json` 和 `HDP-2.md`，对每个目录节点在其对应行范围内调用 `extraction_rules` 提取定理/定义等，并将结果写入该节点，输出带定理的完整目录。

**流程**：

1. **`collect_boundary_lines()`**：递归收集所有带 `line` 的节点的行号及深度，用于确定每个节点的“管辖范围”。
2. **`get_line_range()`**：根据当前节点行号和同级/上级边界，计算该节点的起止行范围。
3. **`process_node()`**：
   - 若有子节点：只提取当前节点行到第一个子节点行之间的内容；
   - 若无子节点：提取当前节点行到下一个同级/上级边界之间的内容；
   - 调用 `extract_items_in_range()` 提取定理等；
   - 将结果写入节点的 `definitions`、`theorems`、`propositions`、`lemmas`、`corollaries` 字段；
   - 递归处理子节点。
4. **`reorder_node_keys()`**：统一输出字段顺序。
5. **输出**：写入 `HDP-2_toc_with_items.json`。

**依赖**：必须先运行 `extract_toc.py` 生成 `HDP-2_toc.json`。

---

## 三、整体数据流

```
HDP-2.md
    │
    ├── extract_toc.py ──────────────────► HDP-2_toc.json
    │                                          │
    │                                          │
    └── extract_theorems.py ◄──────────────────┘
              │
              │  (调用 extraction_rules.py)
              │
              ▼
        HDP-2_toc_with_items.json
```

---

## 四、如何运行

### 环境要求

- Python 3.6+
- 无需额外第三方库（仅使用标准库 `re`、`json`、`pathlib`）

### 运行顺序

**步骤 1：提取目录**

```bash
cd d:\SLLagent\theorem_data\books\HDP-2
python extract_toc.py
```

- 输入：`../HDP-2.md`（即 `books/HDP-2.md`）
- 输出：`HDP-2_toc.json`
- 若 `HDP-2.md` 不存在，会提示“文件不存在”并退出

**步骤 2：提取定理并填充到目录**

```bash
python extract_theorems.py
```

- 输入：`HDP-2_toc.json`、`../HDP-2.md`
- 输出：`HDP-2_toc_with_items.json`
- 若 `HDP-2_toc.json` 不存在，会提示“请先运行 extract_toc.py”并退出

### 注意事项

1. **源文件位置**：`HDP-2.md` 必须放在 `books/` 目录下（与 `HDP-2` 文件夹同级）。
2. **行号范围**：`CONTENT_START` 和 `CONTENT_END` 需根据实际 Markdown 调整，否则可能漏掉或包含无关内容。
3. **`extraction_rules.py`**：作为模块被 `extract_theorems.py` 导入，无需单独运行。

---

## 五、输出示例

### HDP-2_toc.json 结构

```json
{
  "book": "High-Dimensional Probability (2e)",
  "source": "正文标题提取",
  "structure": [
    {
      "title": "Appetizer",
      "line": 286,
      "children": [
        {
          "title": "1.1",
          "line": 300,
          "children": [
            { "title": "1.1.1", "line": 350 }
          ]
        }
      ]
    }
  ]
}
```

### HDP-2_toc_with_items.json 结构（在节点中多了定理等）

```json
{
  "book": "High-Dimensional Probability (2e)",
  "source": "正文标题提取",
  "structure": [
    {
      "title": "1.1",
      "line": 300,
      "definitions": [
        { "line": 310, "content": "Definition 1.1.1 ...", "proof": "Proof. ..." }
      ],
      "theorems": [
        { "line": 320, "content": "Theorem 1.1.2 ...", "proof": "Proof. ..." }
      ],
      "children": [...]
    }
  ]
}
```

---

## 六、扩展与定制

- **修改提取规则**：编辑 `extraction_rules.py` 中的正则和 `PROOF_END_PHRASES`。
- **修改目录范围**：在 `extract_toc.py` 和 `extract_theorems.py` 中调整 `CONTENT_START`、`CONTENT_END`。
- **适配其他书籍**：可复制本流程，按目标书籍的 Markdown 格式调整规则和分类逻辑。
