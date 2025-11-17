# Data Model: GUI Auto Page Capture & PDF Export

## Entities

### Project
- id (uuid)
- temp_dir (path)
- created_at, completed_at
- status: active | completed | canceled | error
- settings_snapshot (see CaptureSettings)
- permission_state: unknown | granted | denied
- preflight_passed_at: timestamp (nullable)

### CaptureSettings
- crop_rect: {x, y, width, height}
- capture_count: int
- wait_seconds: float
- page_advance: key code (e.g., "right", "pagedown") or click target {x, y, mode: relative_to_crop | absolute}
- filename_pattern: e.g., "page_%04d.png"

### CaptureFrame
- seq: int (1-based)
- file_path: path
- taken_at: timestamp
- status: success | fail | skipped
- error: message (nullable)
- thumb_hash: optional short hash for duplicate detection

### ExportJob
- target_pdf: path
- source_images: [path]
- started_at, finished_at
- status: success | fail
- error: message (nullable)
- capture_settings_ref: serialized snapshot (rect, scale, page_advance) used for this export

## Relationships
- Project 1 — 1 CaptureSettings
- Project 1 — N CaptureFrame
- Project 1 — N ExportJob (usually 1)

## Notes
- All storage is local filesystem; no DB.
- Logs (if added) can be per-project text files alongside temp_dir.
