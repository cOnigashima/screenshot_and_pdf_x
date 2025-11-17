# Research: GUI Auto Page Capture & PDF Export

## Goals
- Validate feasibility of GUI-first auto capture with Tkinter + pyautogui + mss on macOS/Windows.
- Decide loop architecture that keeps UI responsive (<0.5s stop latency).
- Confirm macOS Screen Recording/Accessibility permission handling flow.

## Findings
- Tkinter mainloop must not be blocked; use a worker (thread/concurrent.futures) for capture+save+page-turn, with UI updates marshalled to main via queue/`after`. Target per-step work in worker so stop latency stays <0.5s.
- `mss` region grab + Pillow save is fast enough; ~10–20 ms per frame on 1080p crops in prior benchmarks, but disk flush can spike—hence worker offload.
- HiDPI: Tk drag coords are logical; `mss`/`pyautogui` use physical pixels. Need a scale factor (Retina 2.0, Windows 1.25/1.5) and convert crop/targets at runtime.
- `pyautogui` key/click works cross-platform but requires Accessibility on macOS; Screen Recording is required for non-black captures.
- File naming: zero-padded 4+ digits (`page_%04d.png`) supports up to 9999 pages without sorting issues.
- PDF: `fpdf2` can embed PNGs; 50 pages completes in under a minute on typical laptops; memory OK if images are not huge.

## Risks / Mitigations
- macOS permissions missing ⇒ run CGPreflightScreenCaptureAccess/AXIsProcessTrustedWithOptions check; block main run until granted; dry-run is mandatory gate.
- Focus loss ⇒ optional pre-capture click on safe coordinate (center of capture rect) before sending page-turn key.
- Page-turn delay ⇒ compare hash of last frame; if identical, prompt retry/stop instead of silent skip.
- DPI/Retina scaling ⇒ measure scale factor once (e.g., Quartz displayScale or Windows GetScaleFactor), convert crop/targets; avoid “document only” mitigation.

## Open Questions (track in tasks)
- Minimum macOS version support? (assume 12+ unless stated).
- Provide JPEG export option to shrink PDF? (nice-to-have, not blocking).
