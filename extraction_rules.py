"""High-Dimensional Probability 提取规则。

证明紧跟在定理后，行首为 Proof（可带或不带句号）。
证明结束：无方框符号，但有语言提示如 "The proof is complete.", "to complete the proof." 等；
若找不到提示词，则一直到下一个 Theorem/Lemma/Definition/Proposition/Corollary。
不含 title。
"""

import re
from typing import Dict, List, Optional, Tuple

TITLE_PATTERN = re.compile(r'^[ \t]*(Theorem|Definition|Proposition|Lemma|Corollary)\s+[\d.]+')

# 证明开始行（Proof 或 Proof. 后跟空格或行尾）
PROOF_START_PATTERN = re.compile(r'^[ \t]*Proof\.?(?:\s|$)', re.I)

# 陈述块结束（遇到 Proof/Example/# 等则停止，不含证明）
CONTENT_STOP_PATTERN = re.compile(
    r'^[ \t]*(Proof\.?|Example\s|Examples?:|#|Exercise)',
    re.I
)

EXCLUDE_PATTERNS = [
    r"^For example\s", r"^By Theorem\s", r"^By Definition\s",
    r"^Theorem \d+\.\d+ can help", r"^Theorem \d+\.\d+ and its",
    r"^Proofs of the ",  # "Proofs of the strong law..." 等，非单条证明
]


def should_exclude(line: str) -> bool:
    for p in EXCLUDE_PATTERNS:
        if re.search(p, line.strip(), re.I):
            return True
    return False


# 证明结束的语言提示（行内包含即视为证明结束，含该行）
PROOF_END_PHRASES = [
    "the proof is complete",
    "to complete the proof",
    "we complete the proof",
    "complete the proof of",
    "complete the proof.",
]


def _line_ends_proof(line: str) -> bool:
    """判断该行是否包含证明结束的提示"""
    lower = line.lower()
    if '■' in line or '□' in line:
        return True
    for phrase in PROOF_END_PHRASES:
        if phrase in lower:
            return True
    return False


def _extract_proof(work_lines: List[str], proof_start_idx: int) -> Tuple[Optional[str], int]:
    """
    从 Proof 行开始提取证明。
    结束条件：行内包含 "the proof is complete" / "to complete the proof" / □ / ■，
    或遇到下一个 Theorem/Definition/Proposition/Lemma/Corollary。
    返回 (proof_text, next_idx)
    """
    proof_lines = []
    j = proof_start_idx
    total = len(work_lines)

    while j < total:
        ln = work_lines[j]
        proof_lines.append(ln)
        if _line_ends_proof(ln):
            j += 1
            break
        j += 1
        if j >= total:
            break
        next_ln = work_lines[j]
        if TITLE_PATTERN.match(next_ln):
            break
        if PROOF_START_PATTERN.match(next_ln):
            break
        if CONTENT_STOP_PATTERN.match(next_ln) and not PROOF_START_PATTERN.match(next_ln):
            break

    proof_text = "\n".join(proof_lines).strip()
    return (proof_text if proof_text else None, j)


def extract_blocks_in_range(lines: List[str], start_line: int, end_line: int) -> Dict[str, List[Dict]]:
    result = {"definitions": [], "theorems": [], "propositions": [], "lemmas": [], "corollaries": []}
    start_idx = max(0, start_line - 1)
    end_idx = min(len(lines), end_line - 1)
    if start_idx >= end_idx:
        return result
    work_lines = lines[start_idx:end_idx]
    type_to_key = {
        "Definition": "definitions", "Theorem": "theorems", "Proposition": "propositions",
        "Lemma": "lemmas", "Corollary": "corollaries",
    }
    i, total = 0, len(work_lines)

    while i < total:
        line = work_lines[i]
        if should_exclude(line):
            i += 1
            continue
        m = TITLE_PATTERN.match(line)
        if m:
            block_start_idx, block_start_line = i, start_line + i
            key = type_to_key.get(m.group(1))
            i += 1
            while i < total:
                nxt = work_lines[i]
                if TITLE_PATTERN.match(nxt) or CONTENT_STOP_PATTERN.match(nxt):
                    break
                i += 1
            block_lines = work_lines[block_start_idx:i]
            block_text = "\n".join(block_lines).strip()

            # 若有 Proof 行紧跟，提取证明
            proof_text = None
            if i < total and PROOF_START_PATTERN.match(work_lines[i]):
                proof_text, i = _extract_proof(work_lines, i)

            if key:
                item = {"line": block_start_line, "content": block_text}
                if proof_text:
                    item["proof"] = proof_text
                result[key].append(item)
        else:
            i += 1
    return result


def extract_items_in_range(lines: List[str], start_line: int, end_line: int) -> Dict[str, List[Dict]]:
    return extract_blocks_in_range(lines, start_line, end_line)
