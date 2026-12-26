from __future__ import annotations

import sys
import tempfile
import tkinter as tk
from pathlib import Path

from gui_support import capture_window, fit_window_to_screen, populate_synthetic_store, verify_gui_import_cycle, write_manifest
from subwatch.storage import Store


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("This capture script must run on Windows.")
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("artifacts/windows-gui")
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
            fit_window_to_screen(root, 1200, 760)
            root.update()
            first = output / "01-main-window.png"
            capture_window(root, first)
            captures.append(first)
            geometries.append(root.winfo_geometry())

            unreviewed = next((item for item in app.candidates if item.status == "unreviewed"), app.candidates[0])
            app.select_candidate(unreviewed.id)
            root.update()
            if "EXAMPLE" not in app.evidence.get("1.0", "end"):
                raise AssertionError("Selecting a candidate did not populate source evidence")
            second = output / "02-evidence.png"
            capture_window(root, second)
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
            fit_window_to_screen(dialog.window, 900, 740)
            dialog.window.update()
            if dialog.variables["date"].get() != "Date" or dialog.variables["amount"].get() != "Amount":
                raise AssertionError("Automatic CSV column mapping failed in the real dialog")
            third = output / "03-import-mapping.png"
            capture_window(dialog.window, third)
            captures.append(third)
            dialog.window.destroy()
            dialog = None

            fit_window_to_screen(root, 960, 640)
            root.update()
            fourth = output / "04-compact-window.png"
            capture_window(root, fourth)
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
