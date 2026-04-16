from __future__ import annotations

import argparse
import json
import os

from .orchestrator import SupportAutomationAgent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Natural-language IT support agent driven through browser automation."
    )
    parser.add_argument("instruction", help="IT support instruction in natural language.")
    parser.add_argument(
        "--base-url",
        default=os.getenv("IT_ADMIN_BASE_URL", "http://127.0.0.1:5000"),
        help="Base URL for the Flask admin panel.",
    )
    parser.add_argument(
        "--artifacts-dir",
        default="artifacts",
        help="Directory where logs, screenshots, and traces are stored.",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run the browser in headless mode instead of the default headed demo mode.",
    )
    parser.add_argument(
        "--slow-mo",
        type=int,
        default=int(os.getenv("PLAYWRIGHT_SLOW_MO", "150")),
        help="Delay in milliseconds between browser actions.",
    )
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="Parse the instruction and build the execution plan without opening a browser.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    agent = SupportAutomationAgent(
        base_url=args.base_url,
        artifacts_dir=args.artifacts_dir,
        headless=args.headless,
        slow_mo=args.slow_mo,
    )
    result = agent.run(args.instruction, plan_only=args.plan_only)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
