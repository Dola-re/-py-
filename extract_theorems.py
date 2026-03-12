#!/usr/bin/env python3
"""从 High-Dimensional Probability 提取定理并填充到 TOC"""

import json
from pathlib import Path
from typing import Dict, List, Tuple

from extraction_rules import extract_items_in_range


def collect_boundary_lines(nodes: List[Dict], depth: int = 0) -> List[Tuple[int, int]]:
    result = []
    for node in nodes:
        if "line" in node:
            result.append((node["line"], depth))
        if "children" in node and node["children"]:
            result.extend(collect_boundary_lines(node["children"], depth + 1))
    return result


def get_line_range(line: int, depth: int, boundaries: List[Tuple[int, int]], content_end: int) -> Tuple[int, int]:
    end = content_end
    for bline, bdepth in boundaries:
        if bline > line and bdepth <= depth:
            end = bline
            break
    return (line, end)


def process_node(node: Dict, depth: int, boundaries: List[Tuple[int, int]], lines: List[str], content_end: int) -> None:
    if "line" not in node:
        if "children" in node:
            for child in node["children"]:
                process_node(child, depth + 1, boundaries, lines, content_end)
        return
    start, end = get_line_range(node["line"], depth, boundaries, content_end)
    children_with_line = [c for c in node.get("children", []) if "line" in c]
    if children_with_line:
        items = extract_items_in_range(lines, start, min(c["line"] for c in children_with_line))
    else:
        items = extract_items_in_range(lines, start, end)
    for key, value in items.items():
        if value:
            node[key] = value
    if "children" in node and node["children"]:
        for child in node["children"]:
            process_node(child, depth + 1, boundaries, lines, content_end)


_KEY_ORDER = ("title", "line", "type", "definitions", "theorems", "propositions", "lemmas", "corollaries", "children")


def reorder_node_keys(node: Dict) -> Dict:
    ordered = {}
    for k in _KEY_ORDER:
        if k in node:
            v = node[k]
            if k == "children" and isinstance(v, list):
                v = [reorder_node_keys(c) for c in v]
            ordered[k] = v
    for k, v in node.items():
        if k not in ordered:
            ordered[k] = v
    return ordered


CONTENT_START, CONTENT_END = 286, 14305


def main():
    base = Path(__file__).parent
    toc_path = base / "HDP-2_toc.json"
    md_path = base.parent / "HDP-2.md"
    output_path = base / "HDP-2_toc_with_items.json"
    if not toc_path.exists():
        print("请先运行 extract_toc.py")
        return
    if not md_path.exists():
        print(f"MD 不存在: {md_path}")
        return
    with open(toc_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    structure = data.get("structure", [])
    boundaries = sorted(collect_boundary_lines(structure), key=lambda x: x[0])
    for node in structure:
        process_node(node, 0, boundaries, lines, CONTENT_END)
    data["structure"] = [reorder_node_keys(n) for n in structure]
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"提取完成: {output_path}")


if __name__ == "__main__":
    main()
