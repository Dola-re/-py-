#!/usr/bin/env python3
"""从 High-Dimensional Probability 2e Markdown 提取目录。格式：# Appetizer, # 1.1, # 2.6.1"""

import re
import json
from pathlib import Path


def clean_title(text: str) -> str:
    text = re.sub(r'\s+\d{1,4}\s*$', '', text)
    return text.strip()


def parse_headings(md_path: str) -> list:
    headings = []
    with open(md_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.rstrip()
            if line.startswith('# '):
                headings.append({'line': line_num, 'title': line[2:].strip()})
    return headings


def classify_heading(title: str) -> str:
    t = title.strip()
    if re.match(r'^(Theorem|Definition|Proposition|Lemma|Corollary)\s+[\d.]+', t, re.I):
        return 'noise'
    if re.match(r'^Example\s+[\d.]', t, re.I):
        return 'noise'
    if re.search(r'\d+\.\d*\s+Notes$', t) or t.endswith('Notes'):
        return 'notes'
    if re.search(r'\d+\.\d*\s+Exercises?$', t) or t == 'Exercises':
        return 'exercise'
    if re.match(r'^[A-Za-z][A-Za-z\s\':\-]+$', t) and not re.search(r'\d', t) and 5 < len(t) < 80:
        return 'chapter_title'
    if re.match(r'^\d+\.\d+\.\d+', t) or re.match(r'^0\.\d+\.\d+', t):
        return 'subsection'
    if re.match(r'^\d+\.\d+', t) or re.match(r'^0\.\d+', t):
        return 'section'
    if t.upper() in ('BIBLIOGRAPHY', 'INDEX', 'PREFACE', 'CONTENTS'):
        return 'appendix'
    return 'other'


def build_toc(headings: list, content_start: int = 286, content_end: int = 14305) -> list:
    filtered = [h for h in headings if content_start <= h['line'] < content_end]
    filtered = [h for h in filtered if classify_heading(h['title']) not in ('noise', 'notes')]

    result = []
    current_chapter = None
    current_section = None
    current_ch_num = None

    for h in filtered:
        title = clean_title(h['title'])
        htype = classify_heading(h['title'])

        if htype == 'chapter_title':
            current_chapter = {'title': title, 'line': h['line'], 'children': []}
            result.append(current_chapter)
            current_section = None
            current_ch_num = None

        elif htype == 'section':
            ch_match = re.match(r'^(\d+)\.', title) or re.match(r'^(0)\.', title)
            ch_num = ch_match.group(1) if ch_match else None
            if ch_num and ch_num != current_ch_num:
                current_chapter = {'title': f"Chapter {ch_num}", 'line': h['line'], 'children': []}
                result.append(current_chapter)
                current_ch_num = ch_num
            if current_chapter:
                node = {'title': title, 'line': h['line'], 'children': []}
                current_chapter['children'].append(node)
                current_section = node

        elif htype == 'subsection':
            if current_section is not None:
                node = {'title': title, 'line': h['line']}
                current_section['children'].append(node)
            elif current_chapter is not None:
                node = {'title': title, 'line': h['line']}
                current_chapter['children'].append(node)

        elif htype == 'exercise' and current_chapter is not None:
            node = {'title': title, 'line': h['line'], 'type': 'exercise'}
            current_chapter['children'].append(node)
            current_section = None

        elif htype == 'appendix':
            result.append({'title': title, 'line': h['line'], 'type': 'appendix'})
            current_chapter = None
            current_section = None
            current_ch_num = None

    return result


CONTENT_START = 286
CONTENT_END = 14305


def main():
    base = Path(__file__).parent
    md_path = base.parent / 'HDP-2.md'
    out_path = base / 'HDP-2_toc.json'
    if not md_path.exists():
        print(f"文件不存在: {md_path}")
        return
    headings = parse_headings(md_path)
    toc = build_toc(headings, content_start=CONTENT_START, content_end=CONTENT_END)
    output = {'book': 'High-Dimensional Probability (2e)', 'source': '正文标题提取', 'structure': toc}
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"目录已生成: {out_path}")
    print(f"共 {len(toc)} 个顶层章节")


if __name__ == '__main__':
    main()
