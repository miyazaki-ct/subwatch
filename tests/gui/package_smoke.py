from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("The packaged-application smoke test must run on Windows.")
    executable = Path(sys.argv[1]).resolve()
    output = Path(sys.argv[2]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "statement.csv"
    report_path = output / "analysis.json"
    csv_path.write_text(
        "Date,Description,Amount,Currency\n"
        "2026-01-05,Example Streaming,-12.50,USD\n"
        "2026-02-05,Example Streaming,-12.50,USD\n"
        "2026-03-05,Example Streaming,-12.50,USD\n",
        encoding="utf-8",
    )

    environment = os.environ.copy()
    environment["LOCALAPPDATA"] = str(output / "local-app-data")
    environment["PYTHONUTF8"] = "1"
    process = subprocess.Popen([str(executable)], env=environment)
    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(Path(__file__).with_name("Packaged-Smoke.ps1")),
                "-TargetProcessId",
                str(process.pid),
                "-CsvPath",
                str(csv_path),
                "-ReportPath",
                str(report_path),
                "-OutputDir",
                str(output),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Packaged GUI automation failed: {result.stdout}\n{result.stderr}")
        process.wait(timeout=15)
    finally:
        if process.poll() is None:
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
            process.wait(timeout=5)

    database = output / "local-app-data" / "Subwatch" / "subwatch.sqlite3"
    if not database.is_file():
        raise AssertionError("The packaged application did not create its local SQLite database")
    with sqlite3.connect(database) as connection:
        count = connection.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        merchants = connection.execute("SELECT DISTINCT merchant_key FROM transactions").fetchall()
    if count != 3 or merchants != [("EXAMPLE STREAMING",)]:
        raise AssertionError(f"Unexpected packaged import result: count={count}, merchants={merchants}")

    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report["format"] != "subwatch-analysis" or len(report["candidates"]) != 1:
        raise AssertionError("The packaged application did not export the expected analysis")
    candidate = report["candidates"][0]
    if candidate["confidence"] != "high" or len(candidate["evidence"]) != 3:
        raise AssertionError("Packaged analysis evidence is incomplete")
    print(f"packaged_launch=ok csv_import=3 sqlite_rows={count} report_candidates=1 evidence=3")


if __name__ == "__main__":
    main()
