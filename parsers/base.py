"""数据模型定义，所有用例解析器统一输出 TestCase，文档解析器统一输出 DocSection。"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TestCase:
    """单条测试用例，无论来源是 Excel/XMind/Markdown，都归一为此结构。"""

    case_id: str
    title: str
    steps: list[str] = field(default_factory=list)  # 操作步骤
    expected: str = ""  # 预期结果
    priority: str = ""  # P1 / P2 / P3
    preconditions: str = ""  # 前置条件
    raw: dict = field(default_factory=dict)  # 原始行数据，调试用


@dataclass
class DocSection:
    """产品文档的一个章节。"""

    title: str
    content: str
    level: int = 1  # 标题层级 h1=1, h2=2 ...
