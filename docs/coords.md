# Coordinate System Contract

- Tkinter UI surfaces logical coordinates (scaled by OS DPI). Range selection stores logical values.
- Physical coordinates (pixels) are derived via detected scale (see `src/utils/scale.py`) and are used for `mss` capture and `pyautogui` input.
- Persisted values for capture/automation are physical; GUI display rounds back to logical for user-facing labels.
- Default click target for page-turn is the captured rect's right-center in physical coords; user overrides are stored as physical and displayed as logical.
