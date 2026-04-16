from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path


class ExecutionLogger:
    def __init__(self, artifacts_root: Path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.run_dir = artifacts_root / f"run_{timestamp}"
        self.screenshots_dir = self.run_dir / "screenshots"
        self.log_file = self.run_dir / "agent.log"
        self.trace_file = self.run_dir / "execution_trace.json"
        self.plan_file = self.run_dir / "plan.json"
        self.run_dir.mkdir(parents=True, exist_ok=True)

        self._trace: list[dict] = []
        self._logger = logging.getLogger(f"it_support_agent.{timestamp}")
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False
        self._logger.handlers.clear()

        formatter = logging.Formatter("[%(levelname)s] %(message)s")

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        self._logger.addHandler(stream_handler)

        file_handler = logging.FileHandler(self.log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        self._logger.addHandler(file_handler)

    @property
    def screenshots_path(self) -> Path:
        return self.screenshots_dir

    def ensure_screenshots_dir(self) -> Path:
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        return self.screenshots_dir

    def info(self, message: str) -> None:
        self._logger.info(message)

    def warning(self, message: str) -> None:
        self._logger.warning(message)

    def error(self, message: str) -> None:
        self._logger.error(message)

    def save_plan(self, plan: dict) -> None:
        self.plan_file.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    def record_step(
        self,
        *,
        step_id: str,
        kind: str,
        description: str,
        status: str,
        details: dict | None = None,
        screenshot: str | None = None,
    ) -> None:
        self._trace.append(
            {
                "step_id": step_id,
                "kind": kind,
                "description": description,
                "status": status,
                "details": details or {},
                "screenshot": screenshot,
            }
        )

    def finalize(self) -> None:
        self.trace_file.write_text(json.dumps(self._trace, indent=2), encoding="utf-8")
