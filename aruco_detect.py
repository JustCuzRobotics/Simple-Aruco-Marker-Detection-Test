"""Live ArUco marker detector for a laser's lid camera.

Double-click (or run with no arguments) to get a setup window where you pick
the camera, resolution and marker dictionary. Closing the video window brings
the setup window back; closing the setup window quits.

Command-line use (skips the setup window):
    python aruco_detect.py --camera ocal4 --res 1440 --dict DICT_4X4_50
    python aruco_detect.py --list-cameras

Keys in the video window: q/Esc = back to setup, d = next dictionary, s = save snapshot.

Capture rates measured with the "ocal4" lid camera (MJPG):
    1080, 1440 -> 30 fps;  4k -> ~17.5 fps
"""
import argparse
import os
import sys
import time
from collections import Counter, deque

import cv2
from pygrabber.dshow_graph import FilterGraph

DEFAULT_CAMERA_NAME = "ocal4"
WINDOW = "ArUco detect - lid camera"
STATS_WINDOW = 200     # default frames in the rolling detection-rate panel
STATS_WINDOW_CHOICES = [30, 50, 70, 100, 150, 200]
REQUIRED_MARKERS = 4   # markers the laser software needs in one frame
RESOLUTIONS = {"1080p (1920x1080)": (1920, 1080),
               "1440p (2560x1440)": (2560, 1440),
               "4K (3840x2160)": (3840, 2160)}
RES_ALIASES = {"1080": "1080p (1920x1080)", "1440": "1440p (2560x1440)", "4k": "4K (3840x2160)"}

DICTS = [
    "DICT_4X4_50", "DICT_4X4_100", "DICT_4X4_250", "DICT_4X4_1000",
    "DICT_5X5_50", "DICT_5X5_100", "DICT_5X5_250", "DICT_5X5_1000",
    "DICT_6X6_50", "DICT_6X6_100", "DICT_6X6_250", "DICT_6X6_1000",
    "DICT_7X7_50", "DICT_7X7_100", "DICT_7X7_250", "DICT_7X7_1000",
    "DICT_ARUCO_ORIGINAL",
    "DICT_APRILTAG_16h5", "DICT_APRILTAG_25h9", "DICT_APRILTAG_36h10", "DICT_APRILTAG_36h11",
]


def camera_names():
    """DirectShow device names, in the same order as OpenCV's CAP_DSHOW indices."""
    return FilterGraph().get_input_devices()


def snapshot_dir():
    # Next to the EXE when frozen, else next to the script.
    base = sys.executable if getattr(sys, "frozen", False) else __file__
    return os.path.dirname(os.path.abspath(base))


def open_camera(index, width, height):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    # MJPG must be requested AFTER the size: otherwise DirectShow falls back to
    # uncompressed YUY2, which is only 1-5 fps at high resolutions.
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    return cap


def make_detector(dict_name):
    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, dict_name))
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(dictionary, params)


FONT = cv2.FONT_HERSHEY_SIMPLEX


def draw_marker_label(frame, text, cx, cy, scale, thick):
    """Draw a marker's label beside it, flipping/clamping so it never runs off the frame."""
    h, w = frame.shape[:2]
    fs = 0.7 * scale
    (tw, th), base = cv2.getTextSize(text, FONT, fs, thick)
    pad = int(10 * scale)
    x = int(cx + pad)
    if x + tw > w - pad:          # would run off the right edge: put it on the left side
        x = int(cx - pad - tw)
    x = max(pad, min(x, w - pad - tw))
    y = int(cy - pad)
    y = max(th + pad, min(y, h - pad - base))
    cv2.rectangle(frame, (x - 4, y - th - 4), (x + tw + 4, y + base + 4), (0, 0, 0), -1)
    cv2.putText(frame, text, (x, y), FONT, fs, (0, 0, 255), thick)


def draw_stats_panel(frame, history, scale, thick):
    """Centered panel: how often each marker, and all 4 together, were seen in recent frames."""
    n = len(history)
    if n == 0:
        return
    counts = Counter(i for ids in history for i in ids)
    all4 = sum(1 for ids in history if len(ids) >= REQUIRED_MARKERS)
    lines = [f"Last {n} frames:"]
    lines += [f"ID {i}: {c}/{n}  {100 * c / n:3.0f}%" for i, c in sorted(counts.items())]
    if not counts:
        lines.append("No markers detected")
    lines.append(f"All {REQUIRED_MARKERS} at once: {all4}/{n}  {100 * all4 / n:3.0f}%")

    fs = 0.8 * scale
    sizes = [cv2.getTextSize(t, FONT, fs, thick) for t in lines]
    line_h = max(s[0][1] + s[1] for s in sizes) + int(10 * scale)
    box_w = max(s[0][0] for s in sizes) + int(30 * scale)
    box_h = line_h * len(lines) + int(20 * scale)
    h, w = frame.shape[:2]
    x0, y0 = (w - box_w) // 2, (h - box_h) // 2

    roi = frame[y0:y0 + box_h, x0:x0 + box_w]  # translucent dark background
    roi[:] = (roi * 0.35).astype(roi.dtype)
    for k, text in enumerate(lines):
        last = k == len(lines) - 1
        color = (255, 255, 255)
        if last:
            color = (0, 255, 0) if all4 / n >= 0.5 else (0, 200, 255) if all4 else (0, 0, 255)
        cv2.putText(frame, text, (x0 + int(15 * scale), y0 + int(10 * scale) + line_h * (k + 1) - int(8 * scale)),
                    FONT, fs, color, thick)


def window_closed():
    try:
        return cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1
    except cv2.error:
        return True


def run_detection(index, cam_name, width, height, dict_name, stats_frames=STATS_WINDOW):
    """Show the live feed until the window is closed. Returns an error string or None."""
    cap = open_camera(index, width, height)
    if not cap.isOpened():
        return (f'Could not open camera "{cam_name}". It may be in use by another program '
                "(the laser software, or another copy of this tool). Close it and try again.")

    dict_idx = DICTS.index(dict_name)
    detector = make_detector(dict_name)
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1280, int(1280 * height / width))
    last_print = 0.0
    fps, t_prev = 0.0, time.time()
    bad_frames = 0
    error = None
    history = deque(maxlen=stats_frames)  # set of marker IDs seen in each recent frame

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                bad_frames += 1
                if bad_frames > 30:
                    error = f'Camera "{cam_name}" stopped sending frames.'
                    break
                continue
            if frame.max() == 0:  # warm-up frames are all black; skip them
                continue
            bad_frames = 0

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            corners, ids, _rejected = detector.detectMarkers(gray)

            found = []
            scale = frame.shape[1] / 1280  # keep overlay readable at any resolution
            thick = max(1, round(2 * scale))
            if ids is not None:
                cv2.aruco.drawDetectedMarkers(frame, corners, ids)
                for c, mid in zip(corners, ids.flatten()):
                    cx, cy = c.reshape(4, 2).mean(axis=0)
                    found.append((int(mid), cx, cy))
                    cv2.circle(frame, (int(cx), int(cy)), int(5 * scale), (0, 0, 255), -1)
                    draw_marker_label(frame, f"ID {mid} ({cx:.0f},{cy:.0f})", cx, cy, scale, thick)

            history.append({i for i, _, _ in found})
            draw_stats_panel(frame, history, scale, thick)

            now = time.time()
            fps = 0.8 * fps + 0.2 / max(now - t_prev, 1e-6)
            t_prev = now
            h, w = frame.shape[:2]
            cv2.putText(frame, f"{cam_name}  {DICTS[dict_idx]}  {w}x{h}  {fps:4.1f} fps  markers: {len(found)}",
                        (int(15 * scale), int(35 * scale)), cv2.FONT_HERSHEY_SIMPLEX,
                        0.8 * scale, (0, 255, 0), thick)

            if found and now - last_print > 0.5:
                print("  ".join(f"ID {i}: ({x:.1f}, {y:.1f})" for i, x, y in sorted(found)))
                last_print = now

            cv2.imshow(WINDOW, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27) or window_closed():
                break
            if key == ord("d"):
                dict_idx = (dict_idx + 1) % len(DICTS)
                detector = make_detector(DICTS[dict_idx])
                history.clear()  # stats from the old dictionary no longer apply
            if key == ord("f"):
                choices = STATS_WINDOW_CHOICES
                nxt = choices[(choices.index(history.maxlen) + 1) % len(choices)] \
                    if history.maxlen in choices else STATS_WINDOW
                history = deque(history, maxlen=nxt)  # keeps the most recent frames
                print(f"Test frames -> {nxt}")
                print(f"Dictionary -> {DICTS[dict_idx]}")
            if key == ord("s"):
                path = os.path.join(snapshot_dir(), f"snapshot_{int(now)}.png")
                cv2.imwrite(path, frame)
                print(f"Saved {path}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
    return error


def setup_dialog(previous=None, error=None):
    """Tk window to choose camera / resolution / dictionary. Returns a dict or None if closed."""
    import tkinter as tk
    from tkinter import ttk, messagebox

    names = camera_names()
    result = {}

    root = tk.Tk()
    root.title("ArUco Lid Camera Test")
    root.resizable(False, False)
    frm = ttk.Frame(root, padding=16)
    frm.grid()

    ttk.Label(frm, text="Laser camera:").grid(row=0, column=0, sticky="w", pady=4)
    cam_var = tk.StringVar()
    cam_choices = [f"{i}: {n}" for i, n in enumerate(names)]
    cam_box = ttk.Combobox(frm, textvariable=cam_var, values=cam_choices, state="readonly", width=40)
    cam_box.grid(row=0, column=1, pady=4)
    if previous and previous["index"] < len(names):
        cam_box.current(previous["index"])
    elif cam_choices:
        default = next((i for i, n in enumerate(names) if n.strip().lower() == DEFAULT_CAMERA_NAME), 0)
        cam_box.current(default)

    ttk.Label(frm, text="Resolution:").grid(row=1, column=0, sticky="w", pady=4)
    res_var = tk.StringVar(value="4K (3840x2160)")  # always default to 4K
    ttk.Combobox(frm, textvariable=res_var, values=list(RESOLUTIONS), state="readonly",
                 width=40).grid(row=1, column=1, pady=4)

    ttk.Label(frm, text="Marker dictionary:").grid(row=2, column=0, sticky="w", pady=4)
    dict_var = tk.StringVar(value=previous["dict"] if previous else "DICT_4X4_50")
    ttk.Combobox(frm, textvariable=dict_var, values=DICTS, state="readonly",
                 width=40).grid(row=2, column=1, pady=4)

    ttk.Label(frm, text="Test frames:").grid(row=3, column=0, sticky="w", pady=4)
    frames_var = tk.StringVar(value=str(previous["frames"]) if previous else str(STATS_WINDOW))
    ttk.Combobox(frm, textvariable=frames_var, values=[str(n) for n in STATS_WINDOW_CHOICES],
                 state="readonly", width=40).grid(row=3, column=1, pady=4)

    ttk.Label(frm, foreground="gray",
              text="In the video: q = back here, d = next dictionary, f = next test frames, s = snapshot."
              ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 4))

    def start():
        if not cam_var.get():
            messagebox.showerror("No camera", "No cameras were found.", parent=root)
            return
        idx = cam_box.current()
        result.update(index=idx, name=names[idx], res=res_var.get(), dict=dict_var.get(),
                      frames=int(frames_var.get()))
        root.destroy()

    ttk.Button(frm, text="Start", command=start).grid(row=5, column=1, sticky="e", pady=(8, 0))
    root.bind("<Return>", lambda _e: start())
    if not names:
        root.after(100, lambda: messagebox.showwarning("No cameras", "No cameras were found.", parent=root))
    if error:
        root.after(100, lambda: messagebox.showerror("Camera error", error, parent=root))
    root.mainloop()
    return result or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", help='camera name (e.g. "ocal4") or index; omit for the setup window')
    ap.add_argument("--res", default="4k", choices=list(RES_ALIASES))
    ap.add_argument("--dict", default="DICT_4X4_50", choices=DICTS)
    ap.add_argument("--frames", type=int, default=STATS_WINDOW, choices=STATS_WINDOW_CHOICES,
                    help="frames in the rolling detection-rate panel")
    ap.add_argument("--list-cameras", action="store_true")
    args = ap.parse_args()

    if args.list_cameras:
        for i, n in enumerate(camera_names()):
            print(f"camera {i}: {n}")
        return

    if args.camera is not None:
        names = camera_names()
        if args.camera.isdigit():
            index = int(args.camera)
        else:
            matches = [i for i, n in enumerate(names) if n.strip().lower() == args.camera.strip().lower()]
            if not matches:
                raise SystemExit(f'Camera "{args.camera}" not found. Connected: {names}')
            index = matches[0]
        w, h = RESOLUTIONS[RES_ALIASES[args.res]]
        err = run_detection(index, names[index], w, h, args.dict, args.frames)
        if err:
            raise SystemExit(err)
        return

    choice, error = None, None
    while True:
        choice = setup_dialog(choice, error)
        if not choice:
            return
        w, h = RESOLUTIONS[choice["res"]]
        error = run_detection(choice["index"], choice["name"], w, h, choice["dict"], choice["frames"])


if __name__ == "__main__":
    main()
