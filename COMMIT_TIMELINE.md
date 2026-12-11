# Detailed Commit Timeline

The complete account of every commit, newest first. Commit messages stay short
and scannable; this file holds the full detail — what changed in each file, why,
how it was verified, and what remains open. Entries are grouped by version where
the project has one, otherwise by date, so a section can be lifted into release
notes with light editing.

<!-- Newest entries go directly below this line. -->

## v1.1 — 2026-12-11

### Add detection-rate panel, M-Core calibration guide and 4K default

**Why:** Calibrating the M-Core depends on finding a light level where MLaser
sees all 4 markers in one frame, and the live view gave no way to judge how
often that happens. Labels on right-edge markers were also cut off.

**Changes**
- `aruco_detect.py` — centred panel showing, over the last N frames, how often
  each marker ID was detected and how often 4 were detected in one frame
  (colour-coded red / orange / green at 50%). N is chosen in a new "Test
  frames" dropdown (30, 50, 70, 100, 150, 200; default 200), with `--frames`
  on the command line and an `f` key to cycle it live. Marker labels flip to
  the marker's left and clamp to the frame edges, on a black background.
  Resolution now always defaults to 4K in the setup window and on the command
  line. The `d` key clears the stats when switching dictionaries.
- `README.md` — new "Calibrating an M-Core with this tool" section with the
  dimmer-dial procedure, plus the Test frames option, `f` key and `--frames`.
- `build.ps1` — checks exit codes instead of `$ErrorActionPreference = "Stop"`,
  which aborted the build in Windows PowerShell 5.1 because PyInstaller logs
  to stderr.

**Verification:** Rendered the overlay on a synthetic 4K frame with markers
1–4 in the corners: all 4 detected, right-side labels drawn inside the frame,
panel centred. Rebuilt `dist\ArucoLidCamTest.exe` with `.\build.ps1`; it opened
the setup window within 2 s. The panel, Test frames dropdown and `f` key were
not exercised against the live lid camera.

**Notes:** "All 4 at once" counts frames with 4 or more markers detected, so
it doesn't depend on which IDs the M-Core uses.

## 2026-12-10

### Add live ArUco marker detection test for laser lid cameras

**Why:** The laser's own software was failing at ArUco marker detection through
its lid camera, so a minimal independent detector was needed to test the camera
and markers directly, and to share as a downloadable EXE.

**Changes**
- `aruco_detect.py` — live OpenCV ArUco detector. A Tk setup window picks the
  camera (listed by DirectShow name through pygrabber, `ocal4` preselected),
  resolution (1080p / 1440p / 4K) and marker dictionary. The video window draws
  markers with ID and centre pixel position; closing it returns to setup. Also
  has command-line options (`--camera`, `--res`, `--dict`, `--list-cameras`).
- `requirements.txt` — opencv-contrib-python, numpy, pygrabber.
- `build.ps1` — builds a single-file, windowed EXE with PyInstaller.
- `README.md` — download, usage, source and build instructions.
- `.gitignore` — excludes the venv, build output, specs and snapshots.

**Verification:** Measured capture with the `ocal4` camera: 30 fps at 1080p and
1440p, about 17.5 fps at 4K. Built `dist\ArucoLidCamTest.exe` (78.3 MB) with
PyInstaller 6.22.3; launching it opened the "ArUco Lid Camera Test" setup window.
The user confirmed markers are detected when running from source. Detection
through the EXE itself was not tested with a marker in view.

**Notes:** The camera must be opened with MJPG requested *after* the frame size.
Requesting it first, or not at all, made DirectShow fall back to YUY2: 1 fps at
1440p/4K and black frames at 720p/1080p. Positions are pixels only; no camera
calibration yet. The EXE is not code-signed, so SmartScreen warns on first run.
