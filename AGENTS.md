# AGENTS guide — screenshot_and_pdf_x

Purpose: quick briefing for future agents so changes stay predictable, safe, and well‑tested.

- **Stack**: Python 3.11+, Tkinter GUI, `pyautogui`, `mss`, `Pillow`, `fpdf2`, `pytest`.
- **Layout**: Package root is `src/`; GUI entry is `src/app.py`. Core modules: `capture/`, `gui/`, `storage/`, `utils/`, `automation/`.
- **Testing**:
  - Run `PYTHONPATH=src pytest -q` (unit + integration + perf smoke).
  - Prefer pure helpers + dependency injection; monkeypatch external libs in tests.
  - Avoid real sleeps/I/O in tests—stub clocks and file ops.
- **Logging**: Use `utils.logging.log_event/format_log_message`; inject loggers in tests to avoid FS writes.
- **Coordinates**: Tk logical → physical via `utils.scale.ScaleInfo`; see `docs/coords.md` when touching rect math.
- **Permissions**: macOS screen-recording/accessibility checks live in `utils.permissions`; guard GUI actions with `ensure_ready`.
- **Capture stability**: Default is subprocess capture with timeouts; respect `StopFlag` and keep stop responsiveness <0.5s. Avoid launching new threads/processes if a hang/error is detected.
- **Safety**: Don’t delete user data under `_tmp_project` unless it’s explicit cleanup; keep `.venv/` out of commits unless required.
- **Quick commands**:
  - Create venv: `python3 -m venv .venv && source .venv/bin/activate`
  - Install deps: `pip install -r requirements.txt`
  - Run tests: `PYTHONPATH=src pytest -q`

When in doubt, add a small test before refactoring. Shipping tests beats guesses.
