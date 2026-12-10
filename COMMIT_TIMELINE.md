# Detailed Commit Timeline

The complete account of every commit, newest first. Commit messages stay short
and scannable; this file holds the full detail — what changed in each file, why,
how it was verified, and what remains open. Entries are grouped by version where
the project has one, otherwise by date, so a section can be lifted into release
notes with light editing.

<!-- Newest entries go directly below this line. -->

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
