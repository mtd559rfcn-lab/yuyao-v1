"""Excel 用例解析器，基于 openpyxl，复用 e2e 项目的 data_loader 经验。

表头约定（不区分大小写）：
    case_id | title | steps | expected | priority | preconditions
steps 字段用分号 ';' 或换行分隔多个步骤。
"""

from openpyxl import load_workbook
from .base import TestCase


def parse_excel(file_path: str) -> list[TestCase]:
    wb = load_workbook(file_path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    if len(rows) < 2:
        return []

    # 表头映射
    headers = [str(h).strip().lower() if h else "" for h in rows[0]]
    col_map = {h: i for i, h in enumerate(headers) if h}

    def _get(row, name, default=""):
        idx = col_map.get(name)
        if idx is None or idx >= len(row):
            return default
        val = row[idx]
        return str(val).strip() if val is not None else default

    cases = []
    for row in rows[1:]:
        if not row or not any(cell for cell in row if cell is not None):
            continue  # 跳过空行

        steps_raw = _get(row, "steps")
        steps = [s.strip() for s in steps_raw.replace("\n", ";").split(";") if s.strip()]

        cases.append(TestCase(
            case_id=_get(row, "case_id"),
            title=_get(row, "title"),
            steps=steps,
            expected=_get(row, "expected"),
            priority=_get(row, "priority"),
            preconditions=_get(row, "preconditions"),
        ))
    return cases
