#!/usr/bin/env python3
"""AI 驱动的网页自动化测试工具。

用法示例：
    # 计划模式：AI 一次性生成操作步骤并执行
    python main.py --docs data/docs/ --cases data/cases/login.xlsx --mode plan

    # 交互模式：AI 逐步看页面状态决策下一步
    python main.py --cases data/cases/ --mode interact --url http://localhost:3000

    # 显示浏览器窗口
    python main.py --cases data/cases/test.md --show
"""

import argparse
import sys
from pathlib import Path

import config
from parsers.loader import load_cases, load_docs
from browser.actions import BrowserActions
from core.agent import WebAgent
from core.runner import TestRunner


def main():
    parser = argparse.ArgumentParser(
        description="AI 驱动的网页自动化测试工具（通过产品文档+测试用例自动执行网页操作）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--docs", default="data/docs/",
                        help="产品文档路径（文件或目录，.md 格式，默认 data/docs/）")
    parser.add_argument("--cases", required=True,
                        help="测试用例路径（文件或目录，支持 .xlsx/.xmind/.md）")
    parser.add_argument("--mode", choices=["plan", "interact"], default="plan",
                        help="执行模式：plan 一次性生成 | interact 逐步决策（默认 plan）")
    parser.add_argument("--url", default=config.BASE_URL,
                        help="目标网站初始 URL（默认读 .env 的 BASE_URL）")
    parser.add_argument("--show", action="store_true",
                        help="显示浏览器窗口（覆盖 .env 的 HEADLESS 设置）")
    parser.add_argument("--max-steps", type=int, default=15,
                        help="交互模式每条用例最大步数（默认 15）")
    parser.add_argument("--output", default="logs",
                        help="报告输出目录（默认 logs/）")
    args = parser.parse_args()

    # ===== 前置检查 =====
    if not config.LLM_API_KEY:
        print("错误: 未配置 LLM_API_KEY")
        print("请复制 .env.example 为 .env 并填入 API Key")
        sys.exit(1)

    if not Path(args.cases).exists():
        print(f"错误: 用例路径不存在: {args.cases}")
        sys.exit(1)

    # ===== 加载文档与用例 =====
    docs = load_docs(args.docs) if Path(args.docs).exists() else []
    print(f"产品文档: {len(docs)} 个章节")

    cases = load_cases(args.cases)
    print(f"测试用例: {len(cases)} 条")
    if not cases:
        print("错误: 未找到任何测试用例")
        sys.exit(1)

    for c in cases:
        print(f"  [{c.case_id}] {c.title} ({c.priority}) - {len(c.steps)} 步")

    # ===== 初始化组件 =====
    headless = False if args.show else config.HEADLESS
    agent = WebAgent(
        docs=docs,
        api_key=config.LLM_API_KEY,
        base_url=config.LLM_BASE_URL,
        model=config.LLM_MODEL,
        temperature=config.LLM_TEMPERATURE,
    )

    # ===== 执行 =====
    with BrowserActions(
        headless=headless, slow_mo=config.SLOW_MO, timeout=config.TIMEOUT
    ) as browser:
        if args.url:
            print(f"\n导航到: {args.url}")
            browser.navigate(args.url)

        runner = TestRunner(agent, browser)
        results = runner.run_cases(cases, mode=args.mode, max_steps=args.max_steps)
        runner.save_report(results, args.output)


if __name__ == "__main__":
    main()
