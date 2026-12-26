# Roadmap

## Current status
The standard-library Python MVP is publicly available at https://github.com/miyazaki-ct/subwatch on the `main` branch. The redesigned Tkinter interface has been verified on Linux and Windows, and version 0.1.0 is distributed under the MIT License with a tested one-file `Subwatch.exe` and SHA-256 evidence. The executable is unsigned; stable downloads are published through GitHub Releases and build evidence remains available through temporary Actions artifacts.

## Validated scope
- Thirty standard-library unit tests cover CSV decoding, mapping, duplicate imports, recurring-charge detection, confidence, review persistence, backups, reports, and private file output.
- Linux GUI evidence covers the main window, candidate evidence, import mapping, compact sizing, CJK rendering, and repeated imports.
- Windows source-mode GUI evidence covers a desktop probe, four application states, review persistence, and import idempotence on a 1024x768 GitHub-hosted runner.
- README images are repository-local PNG files whose published hashes are checked against the visually reviewed sources.
- The packaged executable is smoke-tested through real GUI CSV import, three-row SQLite persistence, one-candidate JSON export with three evidence rows, and packaged screenshot review.

## Pending verification
- Physical Windows devices, additional Windows versions, display scaling configurations, and native file dialogs are not covered.
- The executable is unsigned; SmartScreen behavior, physical-device installation, and code-signing setup are not covered.
- Code signing is not configured. Temporary Actions artifacts expire according to their retention setting, while Release assets provide stable downloads.

## Product boundaries
- No bank synchronization, cloud account, telemetry, automatic cancellation, exchange-rate lookup, or encrypted-at-rest claim.
- Recurring payments remain candidates until reviewed; rent, utilities, and other periodic charges can be false positives.
- No real financial data may enter fixtures, screenshots, workflow artifacts, issues, or version control.

## Recent completions
- 2026-12-26 15:16 Added the MIT License and permanent GitHub Release download guidance for version 0.1.0 while retaining unsigned-build and platform-validation disclosures.
- 2026-12-26 14:58 Published the redesigned finance workspace and added pinned one-file Windows packaging with real packaged CSV, SQLite, JSON export, keyboard shortcut, and screenshot verification.
- 2026-12-26 13:48 Reworked the local interface into a branded finance workspace with a gradient canvas header, subscription-line artwork, adaptive compact branding, candidate counts, friendlier review labels, grouped import options, and refreshed local README images.
- 2026-12-26 13:30 Refined the local Tkinter visual hierarchy with a dark header, accent summary cards, responsive metric wrapping, table striping, consistent buttons, and a higher-contrast evidence area; refreshed local README screenshots.
- 2026-12-26 13:08 Added README badges for live core and Windows GUI status, supported Python versions, and validated desktop platforms.
- 2026-12-26 12:59 Published the public English repository with local README interface screenshots and recorded the validated platform scope.
- 2026-12-26 12:59 Fitted Windows capture windows to the available desktop and added out-of-bounds rejection to prevent black borders and clipped evidence.
- 2026-12-26 11:52 Fixed overlapping-statement candidate suppression, limited high confidence to three distinct charge days, added controlled non-object backup rejection, and corrected CI and summary documentation.
- 2026-12-26 11:36 Added Linux four-state GUI capture, CJK evidence, GUI import idempotence checks, evidence/preview scrolling, and monthly plus annual summary display.
- 2026-12-26 11:31 Added the Windows desktop probe, blank-image rejection, four-state synthetic GUI capture, core OS/Python matrix, and manual screenshot workflow.
- 2026-12-26 11:31 Added the Tkinter main window, import mapping dialog, evidence display, confirmation/exclusion controls, local backup/restore actions, and platform-specific data paths.
- 2026-12-26 11:31 Added standard-library CSV decoding, column mapping, amount normalization, occurrence-aware IDs, monthly/yearly candidates, review overrides, SQLite persistence, JSON analysis, and atomic private backups.

## Recent verification
- 2026-12-26 14:58 Core run 51911732976 passed all four Ubuntu/Windows and Python 3.12/3.14 jobs. GUI run 51911731904 and job 160498349606 passed; the redesigned Windows source interface was visually reviewed in four states. Package run 51911733612 and job 160498354870 passed, producing Subwatch.exe with verified SHA-256 5390de9db3d8b2039858c990a22f478984626751e1307b0f55a21f6c1ee77394 and complete synthetic workflow evidence.
- 2026-12-26 13:48 Re-ran 30 core tests and four real Linux GUI captures for the redesigned interface. Actual image review confirmed two full compact table rows, three complete CSV preview rows, visible review controls and scrollbars, correct totals, and intact CJK text. A 1200x760 to 960x640 to 1200x760 resize cycle also passed with header heights 136, 112, and 136 pixels. Windows remains unverified for this local redesign.
- 2026-12-26 13:30 Ran 30 core tests and the real Linux GUI capture after the visual refresh. Actual PNG review confirmed complete CSV preview rows, responsive compact-card text, visible controls and scrollbars, correct totals, and intact CJK rendering. Windows rendering has not been re-run for this local refresh.
- 2026-12-26 12:59 Core run 51899645382 at commit 88706faef6c5865fe71990cd732abbe498c0ed0b completed successfully. Jobs 160459860550, 160459860836, 160459860849, and 160459860872 passed on Ubuntu and Windows with Python 3.12 and 3.14.
- 2026-12-26 12:59 Windows GUI run 51899673707 and job 160459956994 completed successfully. The desktop probe and four application PNGs were visually reviewed: no out-of-bounds black regions, missing controls, or overlap remained; status text, scrollbars, totals, and CJK text were visible.
- 2026-12-26 12:59 Verified the public README and both raw PNG resources. Their SHA-256 values matched the local images, and local-only documentation and artifacts returned HTTP 404.
- 2026-12-26 12:59 Initial Windows GUI run 51899306556 completed successfully, but visual review rejected its out-of-bounds captures. The capture bounds fix was committed and independently re-run before acceptance.
- 2026-12-26 11:52 Ran 30 standard-library unit tests on Ubuntu with Python 3.14.4; all passed, including case-variant overlapping statements, high-frequency filtering with same-day rows, confidence inflation prevention, and four invalid backup root types.
- 2026-12-26 11:52 Ran the real Tkinter review/import smoke in a temporary directory; two candidates remained high-confidence after overlapping imports and repeated imports stayed idempotent.
- 2026-12-26 11:36 Launched the real Tkinter UI with synthetic data and captured four Linux states. Actual PNG inspection found no overlap or missing controls, and monthly/annual totals, scrollbars, and Japanese text were correct.
