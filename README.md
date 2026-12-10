# Simple Aruco Marker Detection Test

A small Windows tool that shows a live camera feed and detects [ArUco](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html)
markers in it, drawing each marker's outline, ID and centre position (in pixels).

It was written to test marker detection through a laser cutter's lid camera,
which Windows sees as an ordinary USB webcam, but it works with any webcam.

## Download and run

1. Download `ArucoLidCamTest.exe` from the [Releases](../../releases) page.
2. Double-click it. Windows SmartScreen may warn that the app is unrecognised,
   because it isn't code-signed: click **More info → Run anyway**.
3. In the setup window pick:
   - **Laser camera** – every connected camera is listed by name. A camera
     named `ocal4` is selected automatically if present.
   - **Resolution** – 1080p, 1440p or 4K.
   - **Marker dictionary** – the ArUco family your markers were printed from
     (default `DICT_4X4_50`).
4. Click **Start**.

Close any other program using the camera (such as the laser's own software)
first. Only one program can use a camera at a time.

### Keys in the video window

| Key | Action |
|---|---|
| `q` / `Esc` / close window | Back to the setup window |
| `d` | Switch to the next marker dictionary |
| `s` | Save a snapshot PNG next to the EXE |

Close the setup window to quit.

## Run from source

Requires Python 3.10+ on Windows.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe aruco_detect.py
```

Command-line options (these skip the setup window):

```powershell
.\.venv\Scripts\python.exe aruco_detect.py --list-cameras
.\.venv\Scripts\python.exe aruco_detect.py --camera ocal4 --res 1440 --dict DICT_4X4_50
```

`--camera` takes a camera name or index, and `--res` takes `1080`, `1440` or `4k`.

## Build the EXE

```powershell
.\build.ps1
```

This produces `dist\ArucoLidCamTest.exe` with PyInstaller.

## Notes

- The camera is opened through DirectShow, and MJPG compression is requested
  after the resolution. Without that, many cameras fall back to uncompressed
  video, which runs at only 1–5 fps at high resolutions.
- Measured with the `ocal4` lid camera: 1080p and 1440p at 30 fps, 4K at about
  17.5 fps (capture only; detection adds some time per frame).
- Positions are image pixels. Converting to real-world millimetres would need
  camera calibration, which isn't included yet.
