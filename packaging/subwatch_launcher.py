from __future__ import annotations

import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

from subwatch.__main__ import main  # noqa: E402


if __name__ == "__main__":
    main()
