from __future__ import annotations

import sys
from pathlib import Path


def _bootstrap_package() -> None:
    package_dir = Path(__file__).resolve().parent / "agent"
    module = sys.modules.setdefault("agent", sys.modules[__name__])
    module.__path__ = [str(package_dir)]


if __name__ == "__main__":
    _bootstrap_package()
    from agent.cli import main

    raise SystemExit(main())
