from __future__ import annotations

from .schemas import ExecutionPlan, ParsedInstruction, PlanStep, RequestedAction


class PlannerAgent:
    def build_plan(self, parsed_instruction: ParsedInstruction) -> ExecutionPlan:
        planning_notes = list(parsed_instruction.reasoning_summary)
        steps: list[PlanStep] = [
            PlanStep(
                step_id="login",
                kind="login",
                description="Open the admin panel and log in with the admin credentials.",
            )
        ]

        for index, action in enumerate(parsed_instruction.actions, start=1):
            if action.task == "create_user":
                planning_notes.append(
                    f"Before creating {action.email}, the agent will search the Users page so it can skip creation if the user already exists."
                )
                steps.extend(self._build_create_user_steps(index=index, action=action))
            elif action.task == "reset_password":
                planning_notes.append(
                    f"The agent will search for {action.email} before attempting a password reset."
                )
                steps.extend(self._build_reset_password_steps(index=index, action=action))
            elif action.task == "assign_license":
                planning_notes.append(
                    f"The agent will confirm that {action.email} exists in the Users page before assigning a license."
                )
                steps.extend(self._build_assign_license_steps(index=index, action=action))

        return ExecutionPlan(
            parsed_instruction=parsed_instruction,
            planning_notes=planning_notes,
            steps=steps,
        )

    def _build_create_user_steps(self, index: int, action: RequestedAction) -> list[PlanStep]:
        return [
            PlanStep(
                step_id=f"action_{index}_navigate_users",
                kind="navigate_users",
                description="Navigate to the Users page.",
            ),
            PlanStep(
                step_id=f"action_{index}_search_user",
                kind="search_user",
                description=f"Search the Users page for {action.email}.",
                payload={"email": action.email},
            ),
            PlanStep(
                step_id=f"action_{index}_create_user_if_missing",
                kind="create_user_if_missing",
                description=f"Create {action.email} only if the user does not already exist.",
                payload={"email": action.email, "name": action.name},
            ),
        ]

    def _build_reset_password_steps(self, index: int, action: RequestedAction) -> list[PlanStep]:
        return [
            PlanStep(
                step_id=f"action_{index}_navigate_users",
                kind="navigate_users",
                description="Navigate to the Users page.",
            ),
            PlanStep(
                step_id=f"action_{index}_search_user",
                kind="search_user",
                description=f"Search the Users page for {action.email}.",
                payload={"email": action.email},
            ),
            PlanStep(
                step_id=f"action_{index}_ensure_user_exists",
                kind="ensure_user_exists",
                description=f"Stop if {action.email} does not exist.",
                payload={"email": action.email},
            ),
            PlanStep(
                step_id=f"action_{index}_reset_password",
                kind="reset_password",
                description=f"Reset the password for {action.email}.",
                payload={"email": action.email},
            ),
        ]

    def _build_assign_license_steps(self, index: int, action: RequestedAction) -> list[PlanStep]:
        return [
            PlanStep(
                step_id=f"action_{index}_navigate_users",
                kind="navigate_users",
                description="Navigate to the Users page.",
            ),
            PlanStep(
                step_id=f"action_{index}_search_user",
                kind="search_user",
                description=f"Search the Users page for {action.email}.",
                payload={"email": action.email},
            ),
            PlanStep(
                step_id=f"action_{index}_ensure_user_exists",
                kind="ensure_user_exists",
                description=f"Stop if {action.email} does not exist.",
                payload={"email": action.email},
            ),
            PlanStep(
                step_id=f"action_{index}_navigate_licenses",
                kind="navigate_licenses",
                description="Navigate to the Licenses page.",
            ),
            PlanStep(
                step_id=f"action_{index}_assign_license",
                kind="assign_license",
                description=f"Assign the {action.license_type} license to {action.email}.",
                payload={"email": action.email, "license_type": action.license_type},
            ),
        ]
