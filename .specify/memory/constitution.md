<!--
Sync Impact Report
- Version change: N/A → 1.0.0 (initial ratification)
- Modified principles: new set defined (5)
- Added sections: Additional Constraints; Development Workflow & Quality Gates
- Removed sections: none
- Templates requiring updates: .specify/templates/plan-template.md ✅ updated
- Follow-up TODOs: none
-->

# Screenshot & PDF X Constitution

## Core Principles

### I. User-Directed Automation Only
Automation runs solely from explicit UI actions in the app. No hidden hotkeys or background triggers. Always surface current state and provide an emergency stop that halts capture, page advance, and timers immediately.

### II. Deterministic Capture Pipeline
Captures must be repeatable with the same inputs: fixed crop coordinates, sequential zero-padded filenames, and a one-to-one mapping between capture count and saved files. A dry-run on page 1 is required before unattended capture to validate range, naming, and storage path.

### III. GUI-First Control (Hotkey-Free)
All critical operations—start, pause/stop, progress display, and PDF export—must be operable from the GUI panel without relying on global hotkeys. Keyboard simulation for page-turn is configurable but never the primary user control surface.

### IV. Reliability & Observability
Each page capture records status (success/fail, timestamp, action taken). Progress is visible as “capturing… (X / N)” and failures are surfaced with guidance to retry or abort. No silent skips: a missing frame is an error, not success.

### V. Compliance, Privacy, and Locality
The app must not attempt DRM circumvention or inject into target apps. All artifacts stay local: temporary project folders plus user-selected export location. Temporary data is cleaned when a project is finished or canceled.

## Additional Constraints

- Target platform: desktop app (exact stack TBD) that can drive common book readers via keyboard or click simulation.
- File outputs: PNG captures and a PDF assembled in chronological order using the captured images only.
- Safety: Defaults favor shorter runs (e.g., 10 pages) and modest delays until the user confirms longer unattended sessions.

## Development Workflow & Quality Gates

- Pre-flight: implement a guided “Test capture on current page” that stores but then deletes a single frame to prove coordinates and naming.
- Constitution Check must be documented in plans: include stop control, progress UI, and local-only storage decisions before Phase 0 proceeds.
- Tests: at minimum, unit tests for the capture state machine and file-naming logic; integration smoke test that simulates two-page run with mock page-advance.
- Review: Every change must confirm emergency stop responsiveness and that failures are surfaced to the user (no silent retries beyond a single configurable attempt).

## Governance

This constitution is the governing document for the project. Amendments require an explicit version bump, rationale, and date stamp. All specs, plans, and tasks must reference or satisfy the Constitution Check items. Compliance is verified during plan and review; deviations need written justification and temporary waivers with expiry.

**Version**: 1.0.0 | **Ratified**: 2025-11-17 | **Last Amended**: 2025-11-17
