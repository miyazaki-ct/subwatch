from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

from gui_support import capture_window


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("This probe must run on Windows.")
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("artifacts/windows-gui")
    root = tk.Tk()
    try:
        root.title("Subwatch desktop probe")
        root.geometry("640x360+30+30")
        root.configure(background="#eff6ff")
        frame = tk.Frame(root, background="#1d4ed8", padx=30, pady=30)
        frame.pack(expand=True, fill="both", padx=30, pady=30)
        tk.Label(
            frame,
            text="Subwatch Windows desktop probe",
            background="#1d4ed8",
            foreground="#ffffff",
            font=("TkDefaultFont", 18, "bold"),
        ).pack(expand=True)
        tk.Label(
            frame,
            text="Synthetic content only",
            background="#1d4ed8",
            foreground="#dbeafe",
            font=("TkDefaultFont", 12),
        ).pack()
        capture_window(root, output / "00-desktop-probe.png")
    finally:
        if root.winfo_exists():
            root.destroy()
    print("Windows desktop probe captured successfully.")


if __name__ == "__main__":
    main()
