"""XMind 用例解析器，基于 xmindparser。

约定的 XMind 层级结构：
    根节点（功能模块，忽略）
      └─ 子节点（用例标题）
           ├─ 步骤1（叶子）
           ├─ 步骤2（叶子）
           ├─ 预期:xxx（叶子，识别为预期结果）
           └─ P1 / P2 / P3（叶子，识别为优先级）

如果一个节点的子节点全部是叶子，则该节点是用例标题；
否则递归向下查找（支持多级模块嵌套）。
"""

from xmindparser import xmind_to_dict
from .base import TestCase


def parse_xmind(file_path: str) -> list[TestCase]:
    data = xmind_to_dict(file_path)
    if not data:
        return []

    cases = []
    for sheet in data:
        root = sheet.get("topic", {})
        _walk(root, cases)

    # 自动补 case_id
    for i, case in enumerate(cases, 1):
        if not case.case_id:
            case.case_id = f"TC{i:03d}"
    return cases


def _walk(topic: dict, cases: list[TestCase]):
    children = topic.get("children", {}).get("attached", [])
    if not children:
        return

    for child in children:
        grandchildren = child.get("children", {}).get("attached", [])

        if not grandchildren:
            continue  # 叶子节点，不是用例

        # 孙节点是否全部为叶子
        all_leaf = all(
            not gc.get("children", {}).get("attached") for gc in grandchildren
        )

        if all_leaf:
            steps, expected, priority = [], "", ""
            for gc in grandchildren:
                title = gc.get("title", "").strip()
                upper = title.upper()
                if upper in ("P1", "P2", "P3"):
                    priority = upper
                elif title.startswith("预期:") or title.startswith("预期："):
                    expected = title.split(":", 1)[-1].split("：", 1)[-1].strip()
                else:
                    steps.append(title)

            cases.append(TestCase(
                case_id="",
                title=child.get("title", "").strip(),
                steps=steps,
                expected=expected,
                priority=priority,
            ))
        else:
            _walk(child, cases)  # 递归子模块
