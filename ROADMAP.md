# Roadmap

## Current status
The source-mode standard-library Python MVP is publicly available at https://github.com/miyazaki-ct/subwatch on the `main` branch. Linux and Windows core tests pass, the real Tkinter UI has been exercised on both platforms, and the README embeds local interface screenshots. No standalone executable has been produced.

## Validated scope
- Thirty standard-library unit tests cover CSV decoding, mapping, duplicate imports, recurring-charge detection, confidence, review persistence, backups, reports, and private file output.
- Linux GUI evidence covers the main window, candidate evidence, import mapping, compact sizing, CJK rendering, and repeated imports.
- Windows source-mode GUI evidence covers a desktop probe, four application states, review persistence, and import idempotence on a 1024x768 GitHub-hosted runner.
- Public README images are repository-local PNG files whose published hashes match the verified source images.

## Pending verification
- Physical Windows devices, additional Windows versions, display scaling configurations, and native file dialogs are not covered.
- Packaged Windows executable behavior is not covered by the source-mode workflows.
- A standalone executable requires a separately approved packaging tool and packaged-app tests.

## Product boundaries
- No bank synchronization, cloud account, telemetry, automatic cancellation, exchange-rate lookup, or encrypted-at-rest claim.
- Recurring payments remain candidates until reviewed; rent, utilities, and other periodic charges can be false positives.
- No real financial data may enter fixtures, screenshots, workflow artifacts, issues, or version control.

## Recent completions
- 2026-12-26 13:08 Added README badges for live core and Windows GUI status, supported Python versions, and validated desktop platforms.
- 2026-12-26 12:59 Published the public English repository with local README interface screenshots and recorded the validated platform scope.
- 2026-12-26 12:59 Fitted Windows capture windows to the available desktop and added out-of-bounds rejection to prevent black borders and clipped evidence.
- 2026-12-26 11:52 Fixed overlapping-statement candidate suppression, limited high confidence to three distinct charge days, added controlled non-object backup rejection, and corrected CI and summary documentation.
- 2026-12-26 11:36 Added Linux four-state GUI capture, CJK evidence, GUI import idempotence checks, evidence/preview scrolling, and monthly plus annual summary display.
- 2026-12-26 11:31 Added the Windows desktop probe, blank-image rejection, four-state synthetic GUI capture, core OS/Python matrix, and manual screenshot workflow.
- 2026-12-26 11:31 Added the Tkinter main window, import mapping dialog, evidence display, confirmation/exclusion controls, local backup/restore actions, and platform-specific data paths.
- 2026-12-26 11:31 Added standard-library CSV decoding, column mapping, amount normalization, occurrence-aware IDs, monthly/yearly candidates, review overrides, SQLite persistence, JSON analysis, and atomic private backups.

## Recent verification
- 2026-12-26 12:59 Core run 51899645382 at commit 88706faef6c5865fe71990cd732abbe498c0ed0b completed successfully. Jobs 160459860550, 160459860836, 160459860849, and 160459860872 passed on Ubuntu and Windows with Python 3.12 and 3.14.
- 2026-12-26 12:59 Windows GUI run 51899673707 and job 160459956994 completed successfully. The desktop probe and four application PNGs were visually reviewed: no out-of-bounds black regions, missing controls, or overlap remained; status text, scrollbars, totals, and CJK text were visible.
- 2026-12-26 12:59 Verified the public README and both raw PNG resources. Their SHA-256 values matched the local images, and local-only documentation and artifacts returned HTTP 404.
- 2026-12-26 12:59 Initial Windows GUI run 51899306556 completed successfully, but visual review rejected its out-of-bounds captures. The capture bounds fix was committed and independently re-run before acceptance.
- 2026-12-26 11:52 Ran 30 standard-library unit tests on Ubuntu with Python 3.14.4; all passed, including case-variant overlapping statements, high-frequency filtering with same-day rows, confidence inflation prevention, and four invalid backup root types.
- 2026-12-26 11:52 Ran the real Tkinter review/import smoke in a temporary directory; two candidates remained high-confidence after overlapping imports and repeated imports stayed idempotent.
- 2026-12-26 11:36 Launched the real Tkinter UI with synthetic data and captured four Linux states. Actual PNG inspection found no overlap or missing controls, and monthly/annual totals, scrollbars, and Japanese text were correct.
