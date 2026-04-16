from __future__ import annotations

from pathlib import Path

from llm import InstructionParser, PlannerAgent

from .actions import AdminPanelActions
from .browser_controller import BrowserController
from .executor import BrowserExecutorAgent
from .logging_utils import ExecutionLogger


class SupportAutomationAgent:
    def __init__(
        self,
        *,
        base_url: str,
        artifacts_dir: str = "artifacts",
        headless: bool = False,
        slow_mo: int = 150,
    ):
        self.base_url = base_url
        self.artifacts_dir = Path(artifacts_dir)
        self.headless = headless
        self.slow_mo = slow_mo
        self.parser = InstructionParser()
        self.planner = PlannerAgent()

    def run(self, instruction: str, *, plan_only: bool = False) -> dict:
        parsed_instruction = self.parser.parse_instruction(instruction)
        execution_plan = self.planner.build_plan(parsed_instruction)
        logger = ExecutionLogger(self.artifacts_dir)

        logger.info(f"Instruction: {instruction}")
        logger.info(f"Parser source: {parsed_instruction.parser_source}")
        logger.info(
            "Parsed actions: "
            + ", ".join(
                f"{action.task}({action.email})" for action in parsed_instruction.actions
            )
        )
        logger.save_plan(execution_plan.to_dict())

        if plan_only:
            logger.info("Plan-only mode enabled. Browser was not launched, so no screenshots were captured.")
            logger.finalize()
            return {
                "status": "planned",
                "plan": execution_plan.to_dict(),
                "artifacts_dir": str(logger.run_dir),
            }

        controller = BrowserController(
            base_url=self.base_url,
            screenshots_dir=logger.screenshots_path,
            headless=self.headless,
            slow_mo=self.slow_mo,
        )
        actions = AdminPanelActions(controller=controller, logger=logger)
        executor = BrowserExecutorAgent(actions=actions, logger=logger, controller=controller)
        result = executor.execute(execution_plan)
        result["plan"] = execution_plan.to_dict()
        return result
