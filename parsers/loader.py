"""统一加载入口，按文件扩展名自动分发到对应解析器。

用法：
    from parsers.loader import load_cases, load_docs

    cases = load_cases("data/cases/")          # 目录：递归加载所有 .xlsx/.xmind/.md
    cases = load_cases("data/cases/login.xlsx")  # 单文件
    docs  = load_docs("data/docs/")               # 产品文档（仅 .md）
"""

from pathlib import Path

from .base import TestCase, DocSection
from .excel_parser import parse_excel
from .xmind_parser import parse_xmind
from .markdown_parser import parse_markdown_cases, parse_markdown_doc

_CASE_EXTS = {".xlsx": parse_excel, ".xmind": parse_xmind, ".md": parse_markdown_cases}


def load_cases(source: str) -> list[TestCase]:
    """从文件或目录加载测试用例，支持 .xlsx / .xmind / .md。"""
    path = Path(source)
    if path.is_dir():
        cases = []
        for ext in _CASE_EXTS:
            for f in sorted(path.rglob(f"*{ext}")):
                cases.extend(_CASE_EXTS[ext](str(f)))
        return cases
    return _load_single_case(path)


def _load_single_case(path: Path) -> list[TestCase]:
    parser = _CASE_EXTS.get(path.suffix.lower())
    if not parser:
        print(f"[跳过] 不支持的格式: {path}")
        return []
    return parser(str(path))


def load_docs(source: str) -> list[DocSection]:
    """从文件或目录加载产品文档，支持 .md。"""
    path = Path(source)
    if path.is_dir():
        sections = []
        for f in sorted(path.rglob("*.md")):
            sections.extend(parse_markdown_doc(str(f)))
        return sections
    if path.suffix.lower() == ".md":
        return parse_markdown_doc(str(path))
    return []
