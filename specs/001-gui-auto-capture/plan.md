# Implementation Plan: GUI Auto Page Capture & PDF Export

**Branch**: `001-gui-auto-capture` | **Date**: 2025-11-17 | **Spec**: specs/001-gui-auto-capture/spec.md
**Input**: Feature specification from `/specs/001-gui-auto-capture/spec.md`

## Summary

Build a desktop GUI tool that lets users set a capture region, run a dry-run, then automate page-turn + timed screenshots for N pages, saving sequential PNGs and exporting them to a PDF. Core pieces: GUI control panel (start/stop, progress), deterministic capture pipeline (fixed crop + zero-padded filenames), keyboard/click simulation for page turns, and local-only storage with cleanup. Stack: Python 3.11 with Tkinter for the GUI, `pyautogui` for input simulation, `mss` for fast region capture, `Pillow` for image handling, and `fpdf2` for PDF assembly.

## Technical Context

**Language/Version**: Python 3.11 (desktop)  
**Primary Dependencies**: Tkinter (std GUI), pyautogui (key/click), mss (region screenshot), Pillow (image ops), fpdf2 (PDF merge)  
**Storage**: Local filesystem only; per-project temp directory + user-chosen PDF output path  
**Testing**: pytest with monkeypatch/mocking for pyautogui/mss; headless-friendly where possible; verify UI loop non-blocking and emergency stop latency  
**Target Platform**: Desktop (macOS 12+ / Windows 10+; X11-compatible)  
**Project Type**: single  
**Performance Goals**: 50 captures with 2s wait completes < 2.5 minutes; PDF build for 50 PNGs < 60s  
**Constraints**: No DRM circumvention; no network; GUI-first control; deterministic naming; emergency stop responsiveness <0.5s; macOS requires Screen Recording + Accessibility permissions  
**Scale/Scope**: Single-user desktop utility; tens of pages per session (default 10, configurable higher)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- Emergency stop UX defined: big red button in control panel; stops timers, capture loop, and page-advance immediately.
- Progress visibility: status label shows `Capturing… (X / N)`; final states: Completed / Stopped / Error.
- Capture determinism: store crop rectangle; zero-padded `page_0001.png`… naming; dry-run on page 1 before full run.
- Local-only storage & cleanup: per-project temp dir under user home; cleanup on completion/cancel; no network/DRM bypass.
- Unattended safety defaults: prefill count=10, wait=2.0s; warn when count>50 or wait<0.5s; require explicit confirm.
- Non-blocking UI: capture loop runs via `after` or worker thread with UI updates marshalled to the main thread; stop must respond <0.5s.
- macOS permissions: detect/guide when Screen Recording or Accessibility permission is missing; halt with clear message instead of black captures.
- HiDPI: measure display scale and convert crop/targets to physical pixels; PDF export offers optional size-reduction (JPEG) mode.

## Project Structure

### Documentation (this feature)

```text
specs/001-gui-auto-capture/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
└── tasks.md             # Phase 2 output
```

### Source Code (repository root)

```text
src/
├── app.py               # Tkinter entrypoint and main window
├── gui/                 # GUI components (panels, dialogs)
├── capture/             # capture loop, dry-run, file naming
├── automation/          # page-turn abstractions (key/click)
├── storage/             # project dir management, cleanup, pdf export
└── utils/               # logging, validation, timing helpers

tests/
├── unit/
│   ├── test_naming.py
│   ├── test_capture_fsm.py
│   └── test_pdf_export.py
└── integration/
    └── test_two_page_run.py
```

**Structure Decision**: Single desktop app; Tkinter UI + service modules under `src/`; pytest-based tests under `tests/`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| pyautogui dependency | Needed for cross-platform key/click sim | Reimplementing OS-level input would be slower/riskier |
