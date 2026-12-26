from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path

from gui_support import populate_synthetic_store, settle_window, verify_gui_import_cycle, write_manifest
from subwatch.storage import Store


def capture_linux_window(window: object, output: Path) -> None:
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("Linux GUI capture requires DISPLAY.")
    settle_window(window)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["scrot", "--overwrite", "--window", str(window.winfo_id()), str(output)],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(f"scrot failed: {result.stdout}\n{result.stderr}")
    data = output.read_bytes()
    if len(data) < 2048 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError(f"Screenshot is missing, too small, or not PNG: {output}")
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    if width < 320 or height < 200:
        raise RuntimeError(f"Unexpected screenshot dimensions: {width}x{height}")
    output.with_suffix(".json").write_text(
        json.dumps({"width": width, "height": height, "synthetic_data": True}, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    if not sys.platform.startswith("linux"):
        raise SystemExit("This capture script must run on Linux.")
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("artifacts/linux-gui")
    output.mkdir(parents=True, exist_ok=True)
    captures: list[Path] = []
    geometries: list[str] = []

    with tempfile.TemporaryDirectory(prefix="subwatch-gui-") as directory:
        store = Store(Path(directory) / "synthetic.sqlite3")
        populate_synthetic_store(store)
        root = tk.Tk()
        from subwatch.gui import SubwatchApp

        app = SubwatchApp(root, store)
        dialog = None
        try:
            root.geometry("1200x760+20+20")
            root.update()
            first = output / "01-main-window.png"
            capture_linux_window(root, first)
            captures.append(first)
            geometries.append(root.winfo_geometry())

            unreviewed = next((item for item in app.candidates if item.status == "unreviewed"), app.candidates[0])
            app.select_candidate(unreviewed.id)
            root.update()
            if "EXAMPLE" not in app.evidence.get("1.0", "end"):
                raise AssertionError("Selecting a candidate did not populate source evidence")
            second = output / "02-evidence.png"
            capture_linux_window(root, second)
            captures.append(second)

            app.alias_variable.set("Example Domain")
            app.review_selected("confirmed")
            if app.store.get_reviews()[("EXAMPLE DOMAIN", "USD")].status != "confirmed":
                raise AssertionError("GUI review was not persisted")

            source = Path(directory) / "synthetic-import.csv"
            source.write_text(
                "Date,Description,Amount,Currency\n"
                "2026-01-05,Example Streaming,-12.50,USD\n"
                "2026-02-05,Example Streaming,-12.50,USD\n"
                "2026-03-05,Example Streaming,-12.50,USD\n",
                encoding="utf-8",
            )
            dialog = app.open_import_from_path(source)
            dialog.window.geometry("900x740+40+20")
            dialog.window.update()
            if dialog.variables["date"].get() != "Date" or dialog.variables["amount"].get() != "Amount":
                raise AssertionError("Automatic CSV column mapping failed in the real dialog")
            third = output / "03-import-mapping.png"
            capture_linux_window(dialog.window, third)
            captures.append(third)
            dialog.window.destroy()
            dialog = None

            root.geometry("960x640+20+20")
            root.update()
            fourth = output / "04-compact-window.png"
            capture_linux_window(root, fourth)
            captures.append(fourth)
            geometries.append(root.winfo_geometry())
            verify_gui_import_cycle(app, source)
            write_manifest(output, captures, geometries)
        finally:
            if dialog is not None and dialog.window.winfo_exists():
                dialog.window.destroy()
            app.close()
    print(f"Captured {len(captures)} Subwatch GUI states with synthetic data.")


if __name__ == "__main__":
    main()
