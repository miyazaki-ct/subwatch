from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from subwatch.models import Review, Transaction  # noqa: E402
from subwatch.storage import Store  # noqa: E402

CAPTURE_SCRIPT = Path(__file__).with_name("Capture-Rectangle.ps1")


def populate_synthetic_store(store: Store) -> None:
    transactions: list[Transaction] = []
    for index, day in enumerate((date(2026, 1, 5), date(2026, 2, 5), date(2026, 3, 5))):
        transactions.append(
            Transaction(
                id=f"synthetic-streaming-{index}",
                booked_on=day,
                description="Example Streaming",
                merchant_key="EXAMPLE STREAMING",
                amount=Decimal("12.50"),
                currency="USD",
                account="Synthetic card 東京",
                source_name="synthetic.csv",
            )
        )
    for index, day in enumerate((date(2024, 4, 10), date(2025, 4, 10), date(2026, 4, 10))):
        transactions.append(
            Transaction(
                id=f"synthetic-domain-{index}",
                booked_on=day,
                description="Example Domain",
                merchant_key="EXAMPLE DOMAIN",
                amount=Decimal("120.00"),
                currency="USD",
                account="Synthetic card 東京",
                source_name="synthetic.csv",
            )
        )
    store.add_transactions(transactions)
    store.save_review(Review("EXAMPLE STREAMING", "USD", "confirmed", "Example Streaming", "auto"))


def fit_window_to_screen(window: object, width: int, height: int, margin: int = 20) -> None:
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    fitted_width = min(width, screen_width - 2 * margin)
    fitted_height = min(height, screen_height - 2 * margin - 40)
    if fitted_width < 320 or fitted_height < 200:
        raise RuntimeError("Desktop is too small for the requested GUI capture")
    x = max(0, (screen_width - fitted_width) // 2)
    window.geometry(f"{fitted_width}x{fitted_height}+{x}+{margin}")
    window.update()


def settle_window(window: object) -> None:
    window.deiconify()
    window.lift()
    window.attributes("-topmost", True)
    window.focus_force()
    window.update_idletasks()
    window.update()
    time.sleep(0.4)
    window.update()


def capture_window(window: object, output: Path) -> None:
    settle_window(window)
    x = window.winfo_rootx()
    y = window.winfo_rooty()
    width = window.winfo_width()
    height = window.winfo_height()
    if x < 0 or y < 0 or x + width > window.winfo_screenwidth() or y + height > window.winfo_screenheight():
        raise RuntimeError(f"Window extends beyond the desktop: x={x}, y={y}, width={width}, height={height}")
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata = output.with_suffix(".json")
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(CAPTURE_SCRIPT),
            "-X",
            str(x),
            "-Y",
            str(y),
            "-Width",
            str(width),
            "-Height",
            str(height),
            "-OutputPath",
            str(output),
            "-MetadataPath",
            str(metadata),
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Windows capture failed: {result.stdout}\n{result.stderr}")
    if not output.is_file() or output.stat().st_size < 2048:
        raise RuntimeError(f"Screenshot is missing or too small: {output}")
    parsed = json.loads(metadata.read_text(encoding="utf-8-sig"))
    if parsed.get("sampled_colors", 0) < 8:
        raise RuntimeError("Screenshot did not contain enough visual variation")


def write_manifest(output: Path, captures: list[Path], geometry: list[str]) -> None:
    manifest = {
        "platform": sys.platform,
        "python": sys.version,
        "synthetic_data": True,
        "captures": [path.name for path in captures],
        "window_geometries": geometry,
        "manual_visual_review": False,
    }
    (output / "capture-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def verify_gui_import_cycle(app: object, source: Path) -> None:
    from subwatch.csv_import import ImportOptions, auto_mapping, read_csv_table

    table = read_csv_table(source)
    options = ImportOptions(auto_mapping(table.headers), default_currency="USD")
    first, inserted = app._complete_import(table, options)
    second, inserted_again = app._complete_import(table, options)
    if len(first.transactions) != 3 or inserted != 3:
        raise AssertionError("GUI import callback did not insert the three synthetic rows")
    if len(second.transactions) != 3 or inserted_again != 0:
        raise AssertionError("Repeating the GUI import callback was not idempotent")
