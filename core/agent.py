"""AI Agent 核心：理解产品文档 + 测试用例，生成并执行浏览器操作。

两种工作模式：
1. plan 模式：一次性生成全部操作步骤，批量执行（速度快，适合简单流程）
2. interact 模式：逐步看页面快照决策下一步（灵活，适合复杂交互）

LLM 输出格式约定为 JSON，agent 内置健壮解析（兼容 markdown 代码块包裹）。
"""

import json
import re

from openai import OpenAI

from parsers.base import TestCase, DocSection


class WebAgent:
    SYSTEM_PROMPT = """你是一个网页自动化测试助手。根据产品文档和测试用例，生成 Playwright 浏览器操作指令。

操作指令为 JSON，支持的 action：
- navigate:  {"action": "navigate", "url": "https://..."}
- click:     {"action": "click", "selector": "CSS选择器"}
- fill:      {"action": "fill", "selector": "CSS选择器", "value": "值"}
- select:    {"action": "select", "selector": "CSS选择器", "value": "选项值"}
- press:     {"action": "press", "key": "Enter"}
- wait:      {"action": "wait", "ms": 1000}
- screenshot:{"action": "screenshot"}
- snapshot:  {"action": "snapshot"}
- done:      {"action": "done"}   （完成所有步骤时使用）

只输出 JSON，不要输出其他内容。"""

    def __init__(self, docs: list[DocSection], api_key: str,
                 base_url: str, model: str, temperature: float = 0.3):
        self.docs = docs
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.temperature = temperature

    # ===== 公共接口 =====

    def plan_actions(self, case: TestCase) -> list[dict]:
        """计划模式：结合文档和用例，一次性生成操作指令列表。"""
        prompt = self._build_plan_prompt(case)
        text = self._call_llm(prompt)
        return self._parse_actions(text)

    def decide_next_action(self, case: TestCase, snapshot: dict,
                           history: str) -> dict:
        """交互模式：根据页面快照和历史操作，决策下一步。"""
        prompt = self._build_interact_prompt(case, snapshot, history)
        text = self._call_llm(prompt)
        return self._parse_single_action(text)

    def verify_result(self, case: TestCase, snapshot: dict) -> tuple[bool, str]:
        """验证页面状态是否符合预期。"""
        prompt = f"""# 测试用例
- 标题: {case.title}
- 预期结果: {case.expected}

# 当前页面状态
URL: {snapshot.get('url', '')}
标题: {snapshot.get('title', '')}
可见文本: {snapshot.get('text', '')[:1000]}

判断页面是否符合预期结果，输出 JSON: {{"passed": true/false, "reason": "原因"}}"""
        text = self._call_llm(prompt)
        result = self._parse_json(text)
        if isinstance(result, dict):
            return bool(result.get("passed", False)), str(result.get("reason", ""))
        return False, "LLM 输出解析失败"

    # ===== Prompt 构建 =====

    def _build_plan_prompt(self, case: TestCase) -> str:
        steps_text = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(case.steps))
        return f"""# 产品文档
{self._doc_context()}

# 测试用例
- 编号: {case.case_id}
- 标题: {case.title}
- 优先级: {case.priority}
- 前置条件: {case.preconditions}
- 操作步骤:
{steps_text}
- 预期结果: {case.expected}

请根据以上信息生成 Playwright 操作指令 JSON 数组，按顺序完成该用例。"""

    def _build_interact_prompt(self, case: TestCase, snapshot: dict,
                                history: str) -> str:
        steps_text = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(case.steps))
        elements = json.dumps(snapshot.get("elements", []), ensure_ascii=False)[:1500]
        return f"""# 测试用例
- 标题: {case.title}
- 预期: {case.expected}
- 步骤:
{steps_text}

# 已执行操作
{history or "（无）"}

# 当前页面状态
URL: {snapshot.get('url', '')}
标题: {snapshot.get('title', '')}
可见文本: {snapshot.get('text', '')[:500]}
可交互元素: {elements}

请决定下一步操作。如果已完成所有步骤且达到预期，输出 {{"action": "done"}}。
只输出单个操作指令 JSON。"""

    def _doc_context(self) -> str:
        if not self.docs:
            return "（无产品文档）"
        return "\n\n".join(f"## {d.title}\n{d.content}" for d in self.docs)

    # ===== LLM 调用与解析 =====

    def _call_llm(self, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=self.temperature,
        )
        return resp.choices[0].message.content

    def _parse_json(self, text: str):
        """健壮解析：去除 markdown 代码块，提取 JSON。"""
        text = re.sub(r"```(?:json)?\s*", "", text).strip().rstrip("`").strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"(\[.*\]|\{.*\})", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    pass
            return None

    def _parse_actions(self, text: str) -> list[dict]:
        result = self._parse_json(text)
        return result if isinstance(result, list) else []

    def _parse_single_action(self, text: str) -> dict:
        result = self._parse_json(text)
        return result if isinstance(result, dict) else {"action": "error", "message": text}
