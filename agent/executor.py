from __future__ import annotations

from dataclasses import dataclass, field

from llm.schemas import ExecutionPlan, PlanStep

from .actions import AdminPanelActions
from .errors import UserNotFoundError
from .logging_utils import ExecutionLogger


@dataclass(slots=True)
class ExecutionState:
    user_exists: dict[str, bool] = field(default_factory=dict)


class BrowserExecutorAgent:
    def __init__(self, actions: AdminPanelActions, logger: ExecutionLogger, controller):
        self.actions = actions
        self.logger = logger
        self.controller = controller

    def execute(self, plan: ExecutionPlan) -> dict:
        state = ExecutionState()
        self.controller.start()
        try:
            for index, step in enumerate(plan.steps, start=1):
                self.logger.info(f"Step {index}/{len(plan.steps)}: {step.description}")
                details = self._execute_step(step, state)
                screenshot_path = self.controller.take_screenshot(f"{index:02d}_{step.kind}.png")
                self.logger.record_step(
                    step_id=step.step_id,
                    kind=step.kind,
                    description=step.description,
                    status="completed",
                    details=details,
                    screenshot=screenshot_path,
                )
        except Exception as exc:
            screenshot_path = self.controller.take_screenshot("failed_step.png")
            self.logger.record_step(
                step_id=step.step_id,
                kind=step.kind,
                description=step.description,
                status="failed",
                details={"error": str(exc)},
                screenshot=screenshot_path,
            )
            raise
        finally:
            self.controller.stop()
            self.logger.finalize()

        return {
            "status": "success",
            "artifacts_dir": str(self.logger.run_dir),
        }

    def _execute_step(self, step: PlanStep, state: ExecutionState) -> dict:
        if step.kind == "login":
            return self.actions.login()

        if step.kind == "navigate_users":
            return self.actions.navigate_to_users()

        if step.kind == "navigate_licenses":
            return self.actions.navigate_to_licenses()

        if step.kind == "search_user":
            result = self.actions.search_user(step.payload["email"])
            state.user_exists[step.payload["email"]] = result["exists"]
            return result

        if step.kind == "create_user_if_missing":
            email = step.payload["email"]
            if state.user_exists.get(email):
                self.logger.info(f"User {email} already exists, skipping creation")
                return {"email": email, "skipped": True, "reason": "already_exists"}

            result = self.actions.create_user(email=email, name=step.payload["name"])
            state.user_exists[email] = True
            return result

        if step.kind == "ensure_user_exists":
            email = step.payload["email"]
            if not state.user_exists.get(email):
                raise UserNotFoundError(f"User {email} was not found. Cannot continue.")
            return {"email": email, "exists": True}

        if step.kind == "reset_password":
            return self.actions.reset_password(step.payload["email"])

        if step.kind == "assign_license":
            return self.actions.assign_license(
                email=step.payload["email"],
                license_type=step.payload["license_type"],
            )

        raise ValueError(f"Unsupported step kind: {step.kind}")
