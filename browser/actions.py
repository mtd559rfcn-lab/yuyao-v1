"""Playwright 浏览器操作封装。

提供两种使用方式：
1. 计划模式：AI 一次性生成操作列表，批量执行 execute_actions()
2. 交互模式：AI 每步通过 get_page_snapshot() 看页面状态，逐步决策 execute_action()

支持的 action 指令格式：
    {"action": "navigate",  "url": "..."}
    {"action": "click",     "selector": "#btn"}
    {"action": "fill",      "selector": "#input", "value": "admin"}
    {"action": "select",    "selector": "#sel",   "value": "1"}
    {"action": "press",     "key": "Enter"}
    {"action": "wait",      "ms": 1000}
    {"action": "screenshot","path": "out.png"}        # path 可选
    {"action": "get_text",  "selector": "#result"}    # selector 可选，默认整页
    {"action": "snapshot"}                             # 返回页面快照 JSON
"""

import json
import time
from pathlib import Path


class BrowserActions:
    def __init__(self, headless=True, slow_mo=100, timeout=30000):
        self.headless = headless
        self.slow_mo = slow_mo
        self.timeout = timeout
        self._pw = None
        self.browser = None
        self.page = None

    # ===== 生命周期 =====

    def start(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(
            headless=self.headless, slow_mo=self.slow_mo
        )
        self.page = self.browser.new_page()
        self.page.set_default_timeout(self.timeout)

    def close(self):
        if self.browser:
            self.browser.close()
        if self._pw:
            self._pw.stop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.close()

    # ===== 基础操作 =====

    def navigate(self, url: str):
        self.page.goto(url)

    def click(self, selector: str):
        self.page.locator(selector).click()

    def fill(self, selector: str, value: str):
        self.page.locator(selector).fill(value)

    def select_option(self, selector: str, value: str):
        self.page.locator(selector).select_option(value)

    def press(self, key: str):
        self.page.keyboard.press(key)

    def wait(self, milliseconds: int):
        self.page.wait_for_timeout(milliseconds)

    def screenshot(self, path: str = None) -> str:
        path = path or f"screenshot_{int(time.time())}.png"
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=path)
        return path

    # ===== 页面信息 =====

    def get_url(self) -> str:
        return self.page.url

    def get_title(self) -> str:
        return self.page.title()

    def get_text(self, selector: str = None) -> str:
        if selector:
            return self.page.locator(selector).inner_text()
        return self.page.inner_text("body")

    def get_page_snapshot(self) -> dict:
        """获取页面快照，供 AI 决策下一步操作。"""
        snapshot = {"url": self.page.url, "title": self.page.title(), "elements": []}

        for css, tag in [
            ("button", "button"),
            ("a", "link"),
            ("input", "input"),
            ("select", "select"),
            ("textarea", "textarea"),
        ]:
            for el in self.page.query_selector_all(css):
                try:
                    text = (el.inner_text() or "").strip()[:80]
                    placeholder = el.get_attribute("placeholder") or ""
                    el_id = el.get_attribute("id") or ""
                    name = el.get_attribute("name") or ""
                    el_type = el.get_attribute("type") or ""
                    if text or placeholder or el_id or name:
                        snapshot["elements"].append({
                            "tag": tag, "text": text, "placeholder": placeholder,
                            "id": el_id, "name": name, "type": el_type,
                        })
                except Exception:
                    continue

        snapshot["elements"] = snapshot["elements"][:60]
        snapshot["text"] = (self.page.inner_text("body") or "")[:3000]
        return snapshot

    # ===== 统一执行接口 =====

    def execute_action(self, action: dict) -> str:
        """执行单条指令，返回结果描述。"""
        act = action.get("action", "")
        try:
            if act == "navigate":
                self.navigate(action["url"])
                return f"导航到 {action['url']}"
            elif act == "click":
                self.click(action["selector"])
                return f"点击 {action['selector']}"
            elif act == "fill":
                self.fill(action["selector"], action["value"])
                return f"填充 {action['selector']} = {action['value']}"
            elif act == "select":
                self.select_option(action["selector"], action["value"])
                return f"选择 {action['selector']} = {action['value']}"
            elif act == "press":
                self.press(action["key"])
                return f"按键 {action['key']}"
            elif act == "wait":
                ms = action.get("ms", 1000)
                self.wait(ms)
                return f"等待 {ms}ms"
            elif act == "screenshot":
                path = self.screenshot(action.get("path"))
                return f"截图保存到 {path}"
            elif act == "get_text":
                return self.get_text(action.get("selector"))[:1000]
            elif act == "snapshot":
                return json.dumps(self.get_page_snapshot(), ensure_ascii=False)
            else:
                return f"未知操作: {act}"
        except Exception as e:
            return f"执行失败 [{act}]: {e}"

    def execute_actions(self, actions: list[dict]) -> list[str]:
        """批量执行指令列表。"""
        return [self.execute_action(a) for a in actions]
