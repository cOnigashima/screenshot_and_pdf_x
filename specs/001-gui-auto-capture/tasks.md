# Tasks: GUI Auto Page Capture & PDF Export

**Input**: spec.md, plan.md, research.md, data-model.md, quickstart.md
**Prerequisites**: plan.md (done), spec.md (done), research.md (done), data-model.md (done), quickstart.md (done)

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup (Shared Infrastructure)
- [x] T001 [P] Setup Python env and deps (`pyautogui`, `mss`, `Pillow`, `fpdf2`, `pytest`) in `requirements.txt`.
- [x] T002 [P] Create base package structure `src/` (`app.py`, `gui/`, `capture/`, `automation/`, `storage/`, `utils/`) and `tests/unit`, `tests/integration`.

## Phase 2: Foundational (Blocking Prerequisites)
- [x] T010 Implement display scale detection utility for macOS/Windows and expose `logical_to_physical(rect, point)` in `src/utils/scale.py`.
- [x] T011 Implement permission checks for macOS (Screen Recording + Accessibility) with stubs for Windows no-op in `src/utils/permissions.py`.
- [x] T012 Build project/temp-dir manager with create/cleanup in `src/storage/projects.py` using `Project` model snapshot.
- [x] T013 Implement filename generator with zero-padding and collision check in `src/capture/naming.py`.
- [x] T014 Create logging helper that writes per-project log file and in-memory status in `src/utils/logging.py`.
- [x] T015 Document coordinate system contract (Tk logical coords input; stored physical coords; GUI shows logical) in `docs/coords.md` referenced by range selector and automation.

## Phase 3: User Story 2 - キャプチャ範囲の正確指定 (Priority: P2)
- [x] T020 Build range-selection GUI flow (drag overlay) and persist crop rect (logical coords) in `src/gui/range_selector.py`.
- [x] T021 Apply scale conversion to store physical rect for capture/automation paths in `src/capture/rect_store.py`.
- [x] T022 Implement dry-run capture: grab 1 frame with `mss`, preview in GUI, then delete temp file; write status to log in `src/capture/dry_run.py`.
- [x] T023 Block auto-capture start when range unset or permissions fail; show actionable dialog in `src/gui/guards.py`.
- [ ] T024 [P] Unit tests: range save/restore + scale conversion + dry-run deletes file (`tests/unit/test_range_and_dryrun.py`). *(range/dry-run部分は既存テストで部分的にカバー; 専用テストは後続)*
- [x] T025 Add guard that dry-run requires T010/T011 success; handle black frame heuristics (e.g., two consecutive black + no pixel change) before blame on permission.
- [x] T026 macOS only: when permission missing, open System Settings (Screen Recording/Accessibility) or present direct instructions; log result in permission_state.

## Phase 4: User Story 1 - ワンクリック自動連写 (Priority: P1)
- [x] T030 Implement capture worker (thread or concurrent.futures) processing steps: capture -> save -> page-turn -> wait; mainloop updates via queue in `src/capture/worker.py`.
- [x] T031 Implement GUI control panel (start/stop, count, wait, page-advance mode, status label) in `src/gui/control_panel.py`.
- [x] T032 Add page-advance actions: key press and click-at-point (relative-to-rect right-center default) in `src/automation/page_turn.py`.
- [x] T033 Add progress/status model and emergency stop handling (<0.5s) in `src/capture/state.py`.
- [ ] T034 Detect duplicate frame (hash compare vs previous) and prompt retry/stop in `src/capture/duplicate_guard.py`. *(heuristic実装済みだがUX/テスト連動は未実装)* 
- [x] T035 Integration test: simulate two-page run with mocked pyautogui/mss, ensure filenames `page_0001.png`, `page_0002.png` and stop works (`tests/integration/test_two_page_run.py`).
- [x] T036 Add user-configurable click target UI (default right-center) and persistence; validate coordinates after HiDPI conversion in `src/gui/control_panel.py`.
- [x] T037 Add focus-restore option (safe click on rect center or user-specified) before page-turn; include toggle in GUI and respect in worker `src/automation/page_turn.py`.
- [x] T038 Unit test: capture state machine stop latency and transitions (<0.5s) in `tests/unit/test_capture_state.py`.
- [x] T039 Unit test: filename generator and zero-padding collision handling in `tests/unit/test_naming.py`.
- [x] T045 Add stop-latency measurement in integration (mock clock) to ensure <0.5s under normal step duration (`tests/integration/test_stop_latency.py`).
- [ ] T046 Add DRM/black-frame heuristic in duplicate_guard: treat single black frame as inconclusive; require repeated identical black frames + permission fail to abort. *(ヒューリスティックは実装済み、UI連動は未)*


## Phase 5: User Story 3 - プロジェクト保存とPDF化 (Priority: P3)
- [x] T040 Implement PDF export service using `fpdf2`, consuming ordered PNGs, in `src/storage/pdf_export.py`.
- [x] T041 Add optional size-reduction (JPEG convert with quality slider) before PDF embed; default is PNG passthrough.
- [x] T042 Wire GUI “PDFとして保存” dialog and disable when capture incomplete in `src/gui/export_dialog.py`.
- [ ] T043 Cleanup temp project dir on completion/cancel keeping final PDF in `src/storage/cleanup.py`. *(cleanup util exists; integrate flow when project lifecycle is added)*
- [x] T044 Unit test: export ordering & optional JPEG mode (`tests/unit/test_pdf_export_unit.py`).
- [x] T047 Performance test: PDF export for 50 PNGs completes <60s (aligned with SC-004) using representative images (`tests/perf/test_pdf_performance_smoke.py`).


## Phase 6: Polish & Cross-Cutting
- [ ] T050 Add quickstart/help overlay including macOS権限手順とフォーカス注意を表示 in `src/gui/help.py`.
- [x] T051 Add disk-space check estimate (optional warning) using first frame size in `src/utils/disk_check.py`.
- [x] T052 Logging of capture frames/status to per-project log file and surfaced errors in GUI toast/dialog.

## Added (new work completed)
- [x] T060 Subprocess capture timeout/exitcode handling and pickle-safe capture function (`capture/proc_capture.py`), plus tests.
- [x] T061 Retry count UI + persistence for capture attempts.
- [x] T062 Log viewer filters, auto-follow, copy button; progress/error toasts with ETA-aware status.
- [x] T063 Capture hang detection triggers error + stop; unit coverage for thread/proc hangs.

## Dependencies & Execution Order
- Setup → Foundational → Story 2 (range & dry-run) → Story 1 (auto capture) → Story 3 (PDF) → Polish.
- Story 2 tasks (T020–T025) block on T010/T011 completion.
- Auto-capture start is blocked on dry-run/perm gate (T023/T025) before Phase 4 execution.
- Tests T024, T035, T044, T045, T047 should run after their respective implementations.
