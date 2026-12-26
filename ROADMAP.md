# Roadmap

## Current status
The source-mode standard-library Python MVP is implemented in the cloud workspace. Core behavior and the real Tkinter UI have been exercised on Ubuntu, including actual screenshot inspection. Follow-up fixes now cover formatting-variant overlapping statements, same-day confidence handling, and invalid backup roots. No GitHub repository has been created or pushed, so Windows CI remains unexecuted.

## Local-only task state
The requested local implementation, Linux verification, documentation, CI configuration, and corrective regression fixes are complete. There is no remaining in-progress local development item.

## Pending verification
- GitHub Actions core matrix and Windows desktop probe have not run because this task is local-only.
- Future Windows PNGs require actual visual inspection after a workflow run; green CI alone is insufficient.
- Windows coverage will be limited to the specific runner configuration unless additional device and display-scale checks are added.
- Packaged Windows executable behavior is not covered by the source-mode workflows.

## Pending decisions
- Any future GitHub repository owner, name, and visibility before pushing.
- Whether to approve a packaging tool if standalone executables become a requirement.

## Product boundaries
- No bank synchronization, cloud account, telemetry, automatic cancellation, exchange-rate lookup, or encrypted-at-rest claim.
- Recurring payments remain candidates until reviewed; rent, utilities, and other periodic charges can be false positives.
- No real financial data may enter fixtures, screenshots, workflow artifacts, or version control.

## Recent completions
- 2026-12-26 11:52 Fixed overlapping-statement candidate suppression, limited high confidence to three distinct charge days, added controlled non-object backup rejection, and corrected CI and summary documentation.
- 2026-12-26 11:36 Added Linux four-state GUI capture, CJK evidence, GUI import idempotence checks, evidence/preview scrolling, and monthly plus annual summary display.
- 2026-12-26 11:31 Added the Windows desktop probe, blank-image rejection, four-state synthetic GUI capture, core OS/Python matrix, and manual screenshot workflow.
- 2026-12-26 11:31 Added the Tkinter main window, import mapping dialog, evidence display, confirmation/exclusion controls, local backup/restore actions, and platform-specific data paths.
- 2026-12-26 11:31 Added standard-library CSV decoding, column mapping, amount normalization, occurrence-aware IDs, monthly/yearly candidates, review overrides, SQLite persistence, JSON analysis, and atomic private backups.

## Recent verification
- 2026-12-26 11:52 Ran 30 standard-library unit tests on Ubuntu with Python 3.14.4; all passed, including case-variant overlapping statements, high-frequency filtering with same-day rows, confidence inflation prevention, and four invalid backup root types.
- 2026-12-26 11:52 Ran the real Tkinter review/import smoke in a temporary directory; two candidates remained high-confidence after overlapping imports and repeated imports stayed idempotent.
- 2026-12-26 11:36 Ran the final AST dependency and sensitive-content audits: no non-standard runtime imports, secrets, outbound upload logic, or dynamic execution were found. The local Git repository has no remote.
- 2026-12-26 11:36 Ran 26 standard-library unit tests on Ubuntu with Python 3.14.4 after the GUI changes; all passed.
- 2026-12-26 11:36 Launched the real Tkinter UI with synthetic data and captured four states at normal and compact sizes. Inspected the actual PNGs: no overlap or missing controls, monthly/annual totals were correct, scrollbars were visible, and Japanese text rendered without tofu.
- 2026-12-26 11:36 Exercised candidate selection, review persistence, automatic CSV mapping, and repeated GUI import callbacks; the first import inserted 3 synthetic rows and the second inserted 0.
- 2026-12-26 11:31 Compiled application and GUI capture Python sources with `py_compile`; no syntax errors were reported. PowerShell capture behavior remains unexecuted.
