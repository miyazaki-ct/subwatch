from __future__ import annotations


def main() -> None:
    try:
        from .gui import run
    except ModuleNotFoundError as exc:
        if exc.name == "tkinter":
            raise SystemExit(
                "Tkinter is required for the GUI. On Ubuntu/Debian, install python3-tk. "
                "Core tests do not require Tkinter."
            ) from exc
        raise
    run()


if __name__ == "__main__":
    main()
