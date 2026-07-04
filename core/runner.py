"""执行器：协调 Agent、浏览器，按用例逐条执行并汇总结果。

两种模式：
- plan：Agent 一次性生成全部操作 → 批量执行 → 验证（快，适合线性流程）
- interact：每步看快照 → 决策 → 执行 → 下一步（灵活，适合动态页面）
"""

import json
import time
from pathlib import Path

from parsers.base import TestCase


class TestRunner:
    def __init__(self, agent, browser):
        self.agent = agent
        self.browser = browser

    def run_case(self, case: TestCase, mode: str = "plan",
                 max_steps: int = 15) -> dict:
        """执行单条用例，返回结果字典。"""
        print(f"\n{'='*60}")
        print(f"执行用例: [{case.case_id}] {case.title}  (模式: {mode})")
        print(f"  步骤: {case.steps}")
        print(f"  预期: {case.expected}")

        if mode == "interact":
            result = self._run_interact(case, max_steps)
        else:
            result = self._run_plan(case)

        status = "通过" if result["passed"] else "失败"
        print(f"  结果: {status} - {result['reason']}")
        return result

    def run_cases(self, cases: list[TestCase], mode: str = "plan",
                  max_steps: int = 15) -> list[dict]:
        """批量执行用例。"""
        results = []
        total = len(cases)
        passed = 0

        for i, case in enumerate(cases, 1):
            print(f"\n[{i}/{total}] ", end="")
            result = self.run_case(case, mode, max_steps)
            results.append(result)
            if result["passed"]:
                passed += 1

        print(f"\n{'='*60}")
        print(f"总计: {total} | 通过: {passed} | 失败: {total - passed}")
        return results

    # ===== plan 模式 =====

    def _run_plan(self, case: TestCase) -> dict:
        actions = self.agent.plan_actions(case)
        print(f"  Agent 生成 {len(actions)} 条操作指令")

        action_logs = []
        for act in actions:
            print(f"    -> {act}")
            log = self.browser.execute_action(act)
            action_logs.append(log)
            print(f"       {log}")

        snapshot = self.browser.get_page_snapshot()
        passed, reason = self.agent.verify_result(case, snapshot)
        return {
            "case_id": case.case_id, "title": case.title,
            "passed": passed, "reason": reason, "mode": "plan",
            "actions": action_logs,
        }

    # ===== interact 模式 =====

    def _run_interact(self, case: TestCase, max_steps: int) -> dict:
        history = []

        for step in range(max_steps):
            snapshot = self.browser.get_page_snapshot()
            action = self.agent.decide_next_action(case, snapshot, "\n".join(history))
            print(f"  [步骤 {step+1}] Agent 决策: {action}")

            if action.get("action") == "done":
                break
            if action.get("action") == "error":
                history.append(f"错误: {action.get('message', '')}")
                break

            log = self.browser.execute_action(action)
            history.append(log)
            print(f"    -> {log}")
            self.browser.wait(500)  # 等待页面响应

        snapshot = self.browser.get_page_snapshot()
        passed, reason = self.agent.verify_result(case, snapshot)
        return {
            "case_id": case.case_id, "title": case.title,
            "passed": passed, "reason": reason, "mode": "interact",
            "history": history,
        }

    # ===== 报告 =====

    @staticmethod
    def save_report(results: list[dict], output_dir: str = "logs"):
        """将执行结果保存为 JSON 报告。"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        filename = f"report_{int(time.time())}.json"
        filepath = Path(output_dir) / filename
        filepath.write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"\n报告已保存: {filepath}")
        return str(filepath)
