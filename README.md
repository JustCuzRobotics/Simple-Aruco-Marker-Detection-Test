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
   - **Resolution** – 1080p, 1440p or 4K (default 4K).
   - **Marker dictionary** – the ArUco family your markers were printed from
     (default `DICT_4X4_50`).
   - **Test frames** – how many recent frames the detection-rate panel
     counts over: 30, 50, 70, 100, 150 or 200 (default 200). Fewer frames
     react faster when you turn the light dial; more frames give steadier
     numbers.
4. Click **Start**.

Close any other program using the camera (such as the laser's own software)
first. Only one program can use a camera at a time.

## Calibrating an M-Core with this tool

The M-Core's MLaser software needs to see all 4 calibration markers in the
same camera frame, and with the lid lights at their usual brightness the
markers wash out, so camera calibration fails every time. Use this tool to find
a light level where the markers can be detected first:

1. **Turn the lights down.** Set the light dimmer dial on the right side of the
   machine to about 10%.
2. **Open this app.** Select the lid camera (`ocal4`), keep the resolution at
   **4K**, and click **Start**. You should see the live view of the bed. If you
   don't, go back and pick a different camera.
3. **Slowly turn the brightness up.** Pause every so often; at some point
   markers will start being outlined and labelled with their IDs.
4. **Fine-tune the dial** until all 4 markers are detected at the same time —
   or, failing that, until all 4 flash into detection as often as possible.
   The more often all 4 are seen together here, the better the chance MLaser
   sees all 4 at once. The panel in the centre of the video shows, over the
   last 200 frames (or your **Test frames** choice), how often each marker ID was detected and how often all 4
   were detected in the same frame. Adjust the dial and watch the
   "All 4 at once" percentage climb (it turns green at 50% and above).
5. **Close this app**, so the camera is free, then open MLaser and click the
   **camera calibration** button.

It may still take a couple of attempts in MLaser, but it should no longer fail
every time.

### Keys in the video window

| Key | Action |
|---|---|
| `q` / `Esc` / close window | Back to the setup window |
| `d` | Switch to the next marker dictionary |
| `f` | Switch to the next test-frames count (30 → 50 → … → 200 → 30) |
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

`--camera` takes a camera name or index, `--res` takes `1080`, `1440` or `4k`,
and `--frames` takes 30, 50, 70, 100, 150 or 200.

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
