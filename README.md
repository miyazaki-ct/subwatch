# Subwatch

[![Core tests](https://github.com/miyazaki-ct/subwatch/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/miyazaki-ct/subwatch/actions/workflows/tests.yml)
[![Windows GUI](https://github.com/miyazaki-ct/subwatch/actions/workflows/windows-gui.yml/badge.svg?branch=main)](https://github.com/miyazaki-ct/subwatch/actions/workflows/windows-gui.yml)
[![Windows package](https://github.com/miyazaki-ct/subwatch/actions/workflows/windows-package.yml/badge.svg?branch=main)](https://github.com/miyazaki-ct/subwatch/actions/workflows/windows-package.yml)
[![Python 3.12 | 3.14](https://img.shields.io/badge/Python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Linux and Windows](https://img.shields.io/badge/Platforms-Linux%20%7C%20Windows-2ea44f)](#current-validation)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Subwatch is a local-first desktop utility for finding recurring charges in billing CSV files and tracking subscription costs. It runs entirely on the user's device: there is no account, server, bank synchronization, telemetry, or remote processing.

The application uses Python's standard library and Tkinter. It can run from source or as a Windows executable built by the Windows package workflow.

## Interface

![Subwatch main window](docs/assets/main-window.png)

![CSV column mapping](docs/assets/import-mapping.png)

## What it does

- Reads UTF-8, BOM-marked UTF-16, CP932, Shift_JIS, and GB18030 CSV files up to 50 MiB.
- Lets the user map date, merchant, amount, debit/credit, currency, and account columns.
- Normalizes expense and credit signs without silently converting currencies.
- Preserves repeated identical purchases within one statement while making repeated imports idempotent.
- Finds monthly and yearly candidates, shows their source charges, and explains confidence.
- Supports confirmation, exclusion, plan aliases, and cycle overrides.
- Calculates confirmed monthly/annual summaries and unreviewed monthly estimates per currency; individual candidate exports include annual equivalents.
- Stores transactions and review choices in local SQLite.
- Exports analysis JSON and creates restorable local JSON backups.

Recurring charges are candidates, not guaranteed subscriptions. Rent, utilities, insurance, and other periodic payments can match the detector. Two matching charges produce a reviewable candidate; high-confidence automatic detection normally requires at least three charges, plausible intervals, and stable amounts. A missing charge never proves cancellation.

## Windows executable

The manually triggered [Windows package workflow](https://github.com/miyazaki-ct/subwatch/actions/workflows/windows-package.yml) builds a one-file `Subwatch.exe` on `windows-latest` with Python 3.12 and PyInstaller 6.22.3.

1. Download `Subwatch.exe` and `Subwatch.exe.sha256` from [GitHub Releases](https://github.com/miyazaki-ct/subwatch/releases).
2. Verify the executable against the SHA-256 file.
3. Run `Subwatch.exe`; Python does not need to be installed separately.

The executable is unsigned. Windows may display a SmartScreen prompt for an unsigned application. Stable downloads are published through GitHub Releases; temporary Actions artifacts provide additional build evidence.

The packaged smoke test launches the actual executable with isolated synthetic data, imports CSV through the GUI, verifies three SQLite rows, exports an analysis containing one high-confidence candidate and three evidence rows, and captures the rendered application. No real statement or local database is uploaded.

## Requirements

- Python 3.12 or newer.
- Tkinter with Tcl/Tk.

On Ubuntu or Debian:

```sh
sudo apt install python3-tk
```

On Windows, use a Python distribution that includes Tcl/Tk. Run Subwatch from the project directory:

```powershell
py -m subwatch
```

On Linux or macOS:

```sh
python3 -m subwatch
```

## Importing a statement

1. Choose **Import CSV** and select a local statement.
2. Check the automatic mapping. Use either **Single amount** or both **Debit** and **Credit**, not both.
3. Select whether negative or positive values represent expenses for a single amount column.
4. Set the default currency and optional account label.
5. Review the source preview, then import.

Rows with invalid or missing required fields are skipped and reported. Duplicate detection is based on transaction content and the occurrence number within the CSV, not the filename. Use a consistent account label when importing overlapping statements.

For unambiguous dates, prefer `YYYY-MM-DD` or `YYYY/MM/DD`. Japanese dates with year, month, and day suffixes and compact `YYYYMMDD` dates are also accepted. US-style and day-first numeric dates are supported, but ambiguous dates such as `01/02/2026` should be converted to ISO format before import.

## Local data and backups

Default SQLite locations are:

- Windows: `%LOCALAPPDATA%\Subwatch\subwatch.sqlite3`
- macOS: `~/Library/Application Support/Subwatch/subwatch.sqlite3`
- Linux: `$XDG_DATA_HOME/subwatch/subwatch.sqlite3`, or `~/.local/share/subwatch/subwatch.sqlite3`

**Export analysis** writes the current candidates, summaries, and evidence to JSON. **Back up local data** writes complete transactions and review settings. **Restore and merge backup** adds missing records without deleting or overwriting existing reviews.

On POSIX systems, Subwatch restricts its database and generated JSON files to owner read/write permissions. This is not encryption. Device backups, other software running as the same user, and anyone with access to exported files may still access the data.

## Tests

Core tests use only synthetic data and require neither Tkinter nor a desktop:

```sh
python3 -m unittest discover -s tests -p "test_*.py" -v
```

They cover encodings, field mapping, sign handling, duplicate imports, refunds, missing periods, leap years, confidence, manual reviews, multi-currency summaries, SQLite persistence, backup restoration, and private file output.

On a Linux desktop with `scrot` available, the same four-state synthetic GUI scenario can be reproduced with:

```sh
python3 tests/gui/capture_linux.py artifacts/linux-gui
```

This also checks candidate selection, review persistence, CJK rendering, automatic column mapping, and idempotent GUI import callbacks. Inspect the PNG files rather than treating capture success as visual approval.

## Windows CI and GUI evidence

The `Core tests` workflow runs on Ubuntu and Windows with Python 3.12 and 3.14 after pushes and pull requests.

The `Windows GUI screenshots` workflow is manually triggered with **Run workflow**. It:

1. Runs the core suite on a GitHub-hosted Windows runner.
2. Probes the desktop with a simple Tk window.
3. Rejects blank or nearly uniform screenshots.
4. Starts the real Subwatch UI using synthetic transactions only.
5. Captures the main window, evidence view, import mapping dialog, and a compact window size.
6. Uploads PNG and JSON evidence as a workflow artifact.

Download and inspect the artifact from the completed Actions run. A green job or a non-empty PNG is not visual approval by itself. These checks cover the specific CI runner configuration, not every Windows version, physical device, display scale, native file dialog, or installer. Packaged `.exe` behavior is outside these source-mode workflows.

## Current validation

- Core tests pass on Ubuntu and Windows with Python 3.12 and 3.14.
- Source-mode Windows GUI rendering and interactions were checked on a 1024x768 GitHub-hosted runner, including actual screenshot review.
- The packaged Windows executable was built and smoke-tested through real CSV import, SQLite persistence, JSON export, and screenshot capture.
- Physical Windows devices, every display scale, native file dialogs, and packaged executables remain outside the current validation scope.

Detailed run evidence is recorded in [ROADMAP.md](ROADMAP.md).

No real billing CSV, local database, or real financial screenshot belongs in test fixtures, Actions artifacts, issues, or the repository.

## License

Subwatch is available under the [MIT License](LICENSE).
