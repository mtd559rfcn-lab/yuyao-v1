"""Markdown 解析器，支持测试用例和产品文档两种解析。

用例支持两种写法：

1. 表格格式：
   | case_id | title | steps | expected | priority |
   |---------|-------|-------|----------|----------|
   | TC001   | 登录  | 输入用户名;输入密码;点击登录 | 登录成功 | P1 |

2. 列表格式：
   ## TC001 - 登录测试
   **优先级**: P1
   **前置条件**: 已打开登录页
   **步骤**:
   1. 输入用户名 admin
   2. 输入密码 123456
   3. 点击登录按钮
   **预期**: 登录成功，跳转首页

产品文档按标题层级提取为 DocSection。
"""

import re
from pathlib import Path

from .base import TestCase, DocSection


# ==================== 测试用例解析 ====================

def parse_markdown_cases(file_path: str) -> list[TestCase]:
    text = Path(file_path).read_text(encoding="utf-8")
    cases = _parse_table_format(text)
    if cases:
        return cases
    return _parse_list_format(text)


def _parse_table_format(text: str) -> list[TestCase]:
    table_lines = [l for l in text.strip().split("\n") if l.strip().startswith("|")]
    if len(table_lines) < 3:
        return []

    headers = [h.strip().lower() for h in table_lines[0].split("|")[1:-1]]
    cases = []

    for line in table_lines[2:]:  # 跳过分隔行
        cells = [c.strip() for c in line.split("|")[1:-1]]
        if not any(cells):
            continue
        row = dict(zip(headers, cells))

        steps_raw = row.get("steps", "")
        steps = [s.strip() for s in steps_raw.replace("\n", ";").split(";") if s.strip()]

        cases.append(TestCase(
            case_id=row.get("case_id", ""),
            title=row.get("title", ""),
            steps=steps,
            expected=row.get("expected", ""),
            priority=row.get("priority", ""),
            preconditions=row.get("preconditions", ""),
        ))
    return cases


def _parse_list_format(text: str) -> list[TestCase]:
    cases = []
    sections = re.split(r"^## ", text, flags=re.MULTILINE)

    for section in sections:
        section = section.strip()
        if not section:
            continue
        lines = section.split("\n")

        match = re.match(r"^(TC\d+)\s*[-—]\s*(.+)", lines[0].strip())
        if not match:
            continue

        case_id, title = match.group(1), match.group(2).strip()
        steps, expected, priority, preconditions = [], "", "", ""
        in_steps = False

        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue
            if line.startswith("**优先级**"):
                priority = line.split(":", 1)[-1].strip().rstrip("*").strip()
                in_steps = False
            elif line.startswith("**前置条件**"):
                preconditions = line.split(":", 1)[-1].strip().rstrip("*").strip()
                in_steps = False
            elif line.startswith("**预期**"):
                expected = line.split(":", 1)[-1].strip().rstrip("*").strip()
                in_steps = False
            elif line.startswith("**步骤**"):
                in_steps = True
            elif in_steps and re.match(r"^\d+\.\s", line):
                steps.append(re.sub(r"^\d+\.\s", "", line))

        cases.append(TestCase(
            case_id=case_id, title=title, steps=steps,
            expected=expected, priority=priority, preconditions=preconditions,
        ))
    return cases


# ==================== 产品文档解析 ====================

def parse_markdown_doc(file_path: str) -> list[DocSection]:
    text = Path(file_path).read_text(encoding="utf-8")
    return _extract_sections(text)


def _extract_sections(text: str) -> list[DocSection]:
    sections = []
    cur_title, cur_level, cur_content = "", 0, []

    for line in text.split("\n"):
        match = re.match(r"^(#{1,6})\s+(.+)", line)
        if match:
            if cur_title:
                sections.append(DocSection(
                    title=cur_title,
                    content="\n".join(cur_content).strip(),
                    level=cur_level,
                ))
            cur_level = len(match.group(1))
            cur_title = match.group(2).strip()
            cur_content = []
        else:
            cur_content.append(line)

    if cur_title:
        sections.append(DocSection(
            title=cur_title, content="\n".join(cur_content).strip(), level=cur_level,
        ))
    return sections
