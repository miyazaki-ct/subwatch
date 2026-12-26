from __future__ import annotations

import os
import tempfile
from pathlib import Path


def restrict_private_file(path: Path) -> None:
    if os.name == "posix":
        path.chmod(0o600)


def write_private_text(destination: str | Path, content: str) -> None:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_name = handle.name
            if os.name == "posix":
                os.fchmod(handle.fileno(), 0o600)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
        temporary_name = None
        restrict_private_file(path)
    finally:
        if temporary_name is not None:
            Path(temporary_name).unlink(missing_ok=True)
