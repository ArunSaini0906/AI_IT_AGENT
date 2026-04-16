from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass

from openai import OpenAI

from .schemas import ParsedInstruction, RequestedAction, SUPPORTED_LICENSES

EMAIL_PATTERN = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)
MAILTO_MARKDOWN_PATTERN = re.compile(r"\[([^\]]+)\]\(mailto:([^)]+)\)", re.IGNORECASE)


@dataclass(slots=True)
class ParserConfig:
    default_license: str = "basic"
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


class InstructionParser:
    def __init__(self, config: ParserConfig | None = None):
        self.config = config or ParserConfig()

    def parse_instruction(self, instruction: str) -> ParsedInstruction:
        normalized_instruction = self._normalize_instruction(instruction)
        api_key = os.getenv("OPENAI_API_KEY")

        if api_key:
            try:
                return self._parse_with_openai(normalized_instruction, api_key=api_key)
            except Exception:
                pass

        return self._parse_with_rules(normalized_instruction)

    def _normalize_instruction(self, instruction: str) -> str:
        normalized = MAILTO_MARKDOWN_PATTERN.sub(lambda match: match.group(2), instruction)
        return " ".join(normalized.strip().split())

    def _parse_with_openai(self, instruction: str, api_key: str) -> ParsedInstruction:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=self.config.openai_model,
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You convert IT support requests into JSON. "
                        "Return only JSON with keys: actions, reasoning_summary. "
                        "Each action must contain task, email, optional name, optional license_type. "
                        "Supported tasks are create_user, reset_password, assign_license. "
                        f"If a license is requested without a type, default to {self.config.default_license}. "
                        "If a create_user request has no name, infer a sensible display name from the email."
                    ),
                },
                {"role": "user", "content": instruction},
            ],
        )
        content = response.choices[0].message.content or "{}"
        payload = json.loads(content)
        return self._build_parsed_instruction(
            raw_instruction=instruction,
            payload=payload,
            parser_source=f"openai:{self.config.openai_model}",
        )

    def _parse_with_rules(self, instruction: str) -> ParsedInstruction:
        lowered = instruction.lower()
        emails = EMAIL_PATTERN.findall(instruction)
        if not emails:
            raise ValueError("No email address was found in the instruction.")

        email = emails[0].lower()
        actions: list[RequestedAction] = []
        reasoning_summary: list[str] = []

        wants_create = bool(re.search(r"\b(create|add|provision)\b", lowered) and "user" in lowered)
        wants_reset = bool("reset" in lowered and "password" in lowered)
        wants_assign = bool(re.search(r"\b(assign|grant)\b", lowered) and "license" in lowered)

        if wants_create:
            name = self._extract_name(instruction, email=email)
            reasoning_summary.append("Detected a user creation request from the create/provision wording.")
            actions.append(RequestedAction(task="create_user", email=email, name=name))

        if wants_reset:
            reasoning_summary.append("Detected a password reset request.")
            actions.append(RequestedAction(task="reset_password", email=email))

        if wants_assign:
            license_type = self._extract_license_type(lowered)
            if license_type == self.config.default_license and not any(
                supported in lowered for supported in SUPPORTED_LICENSES
            ):
                reasoning_summary.append(
                    f"No license type was specified, so the default {self.config.default_license} license will be used."
                )
            else:
                reasoning_summary.append(f"Detected a request to assign the {license_type} license.")
            actions.append(
                RequestedAction(
                    task="assign_license",
                    email=email,
                    license_type=license_type,
                )
            )

        if not actions:
            raise ValueError(
                "Instruction did not match a supported task. Use create user, reset password, or assign license."
            )

        return ParsedInstruction(
            raw_instruction=instruction,
            actions=actions,
            parser_source="rules",
            reasoning_summary=reasoning_summary,
        )

    def _build_parsed_instruction(
        self,
        raw_instruction: str,
        payload: dict,
        parser_source: str,
    ) -> ParsedInstruction:
        actions_payload = payload.get("actions", [])
        if not actions_payload:
            raise ValueError("The parser returned no actions.")

        actions: list[RequestedAction] = []
        for item in actions_payload:
            task = item["task"]
            email = item["email"].strip().lower()
            name = item.get("name")
            license_type = item.get("license_type")

            if license_type:
                license_type = license_type.strip().lower()
            if task == "assign_license" and not license_type:
                license_type = self.config.default_license
            if task == "create_user" and not name:
                name = self._name_from_email(email)

            actions.append(
                RequestedAction(
                    task=task,
                    email=email,
                    name=name,
                    license_type=license_type,
                )
            )

        return ParsedInstruction(
            raw_instruction=raw_instruction,
            actions=actions,
            parser_source=parser_source,
            reasoning_summary=payload.get("reasoning_summary", []),
        )

    def _extract_license_type(self, lowered_instruction: str) -> str:
        for license_type in SUPPORTED_LICENSES:
            if license_type in lowered_instruction:
                return license_type
        return self.config.default_license

    def _extract_name(self, instruction: str, email: str) -> str:
        patterns = (
            re.compile(rf"{re.escape(email)}\s+(?:for|named)\s+([A-Za-z][A-Za-z\s'-]+)", re.IGNORECASE),
            re.compile(r"named\s+([A-Za-z][A-Za-z\s'-]+)", re.IGNORECASE),
            re.compile(r"name\s+([A-Za-z][A-Za-z\s'-]+)", re.IGNORECASE),
        )
        for pattern in patterns:
            match = pattern.search(instruction)
            if match:
                return " ".join(match.group(1).split()).strip(" .")
        return self._name_from_email(email)

    def _name_from_email(self, email: str) -> str:
        local_part = email.split("@", maxsplit=1)[0]
        pieces = [piece for piece in re.split(r"[._-]+", local_part) if piece]
        if not pieces:
            return "New User"
        return " ".join(piece.capitalize() for piece in pieces)
