# Repository Guidelines

## Project Structure

Java2Python Lab is a bilingual PyQt5 desktop workbook. `main.py` starts the UI or a worker process.

- `lab/` contains the UI, lessons, problem checker, and tracing code. Start with `window.py` for navigation, `execution.py` for runners, and `heaptrace.py` for memory snapshots.
- `jvm/LabTrace.java` implements the Java debugger. `tests/` covers both runtimes and the desktop UI.
- `tools/` holds problem sources and recording scripts. The root contains README screenshots and the generated `Lab.ico` icon.

## Build and Run

Use PowerShell from the repository root with 64-bit CPython 3.10 and a full JDK 17. Put `java` and `javac` on PATH. The VM comparison tool also needs `javap`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt
javac --release 17 -encoding UTF-8 -d jvm jvm\LabTrace.java
python main.py
```

These commands install the build dependencies, compile the debugger, and launch the app. Add `--memory` to open Memory Lab directly. Run only trusted examples because workers inherit your file and network permissions.

Close the packaged app before running `.\build.ps1 -Test`. It regenerates assets, builds the Windows app in `dist/` with PyInstaller, and tests the packaged worker.

## Updating Lessons and Problems

Edit the source material and regenerate the affected files.

- After changing `tools/*.txt`, `tools/notes.py`, `tools/extra.py`, or `lab/sources.py`, run `python tools/build_bank.py` to verify both languages and rebuild `lab/bank.json` and `PROBLEMS.md`.
- Run `python prepare.py` for paired lesson previews and `python tools/record_internals.py` for Internals previews.
- Edit `lab/algorithms.py` for Visualize examples. Run `python tools/record_algorithms.py` to verify their outputs and refresh the recordings.

## Coding Style

Use four spaces, `PascalCase` classes, and `UPPER_CASE` constants. Use `snake_case` for Python functions and `camelCase` for Java methods. Keep English and Simplified Chinese text in sync. If Ruff is installed, run `ruff check lab tools tests main.py prepare.py release.py`.

## Testing

Run `python -m unittest discover -s tests -v` in the activated environment. Append `-p test_model.py -k alignment` to isolate trace alignment. Name files `test_*.py` and methods `test_*`. Use PyQt5 `QTest` for UI interactions. Add regression cases for changed behavior. No coverage percentage is configured.

## Commits and Pull Requests

Use short, imperative commit subjects such as `Preserve aliases in heap snapshots`. In pull requests, describe the behavior change, link related issues, list checks run, and include screenshots for UI changes.
