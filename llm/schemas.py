from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal

TaskName = Literal["create_user", "reset_password", "assign_license"]
StepKind = Literal[
    "login",
    "navigate_users",
    "search_user",
    "create_user_if_missing",
    "ensure_user_exists",
    "reset_password",
    "navigate_licenses",
    "assign_license",
]

SUPPORTED_LICENSES = ("basic", "pro", "enterprise")


@dataclass(slots=True)
class RequestedAction:
    task: TaskName
    email: str
    name: str | None = None
    license_type: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class ParsedInstruction:
    raw_instruction: str
    actions: list[RequestedAction]
    parser_source: str
    reasoning_summary: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "raw_instruction": self.raw_instruction,
            "parser_source": self.parser_source,
            "reasoning_summary": self.reasoning_summary,
            "actions": [action.to_dict() for action in self.actions],
        }


@dataclass(slots=True)
class PlanStep:
    step_id: str
    kind: StepKind
    description: str
    payload: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class ExecutionPlan:
    parsed_instruction: ParsedInstruction
    planning_notes: list[str]
    steps: list[PlanStep]

    def to_dict(self) -> dict:
        return {
            "parsed_instruction": self.parsed_instruction.to_dict(),
            "planning_notes": self.planning_notes,
            "steps": [step.to_dict() for step in self.steps],
        }
