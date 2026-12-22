"""core/kill_cam.py   My own eyes on every second the sword swings (22 Dec, quiz "kill 20 slimes, not 21 or 19"). Sends no input.

    kill_cam.py run TAG SECONDS            grabs the game ~3 times a second while it is in front, keeps the part round my body
                                           (16 tiles each side, 8 up, 4 down) in runs/cam/TAG/, then makes runs/cam/TAG.jpg:
                                           one small frame a second, the second written on it
    kill_cam.py sheet TAG T0 T1 [OUT]      every kept frame from T0 to T1 s, larger (for a moment the 1-a-second sheet leaves open)

A kill is counted by me, looking: a slime at my sword in one frame, gone in the next, its drop on the ground. No reader decides."""
import os, sys, time, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
from PIL import Image, ImageGrab, ImageDraw
CAM = os.path.join(HERE, "runs", "cam")
BOX = (960 - 256, 534 - 128, 960 + 256, 534 + 64)          # round my body in the 1920 x 1080 game picture


def run(tag, seconds):
    import win32gui, gamepad
    h = gamepad.hwnd(); d = os.path.join(CAM, tag); os.makedirs(d, exist_ok=True)
    t0 = time.time(); n = 0; first = None
    while time.time() - t0 < seconds:
        t = time.time()
        if win32gui.GetForegroundWindow() == h:
            l, u, r, b = win32gui.GetWindowRect(h)
            im = ImageGrab.grab(bbox=(l + BOX[0], u + BOX[1], l + BOX[2], u + BOX[3]), all_screens=True)
            if first is None: first = t
            im.save(os.path.join(d, f"{int((t - first) * 10):05d}.jpg"), quality=85); n += 1
        time.sleep(max(0.0, .33 - (time.time() - t)))
    sheet(tag, 0, 1e9, os.path.join(CAM, tag + ".jpg"), every=1.0, size=(256, 96), cols=6)
    print(f"kill_cam {tag}: {n} frames kept")


def sheet(tag, t0, t1, out, every=0.0, size=(384, 144), cols=4):
    fs = sorted(glob.glob(os.path.join(CAM, tag, "*.jpg"))); pick = []; last = -9.0
    for f in fs:
        t = int(os.path.basename(f)[:5]) / 10
        if t0 <= t <= t1 and t - last >= every - .05: pick.append((t, f)); last = t
    if not pick: print("no frames"); return
    rows = (len(pick) + cols - 1) // cols; S = Image.new("RGB", (cols * size[0], rows * size[1]))
    for i, (t, f) in enumerate(pick):
        im = Image.open(f).resize(size); ImageDraw.Draw(im).text((3, 2), f"{t:.1f}", fill=(255, 255, 0))
        S.paste(im, ((i % cols) * size[0], (i // cols) * size[1]))
    S.save(out, quality=80); print(out, len(pick), "frames")


if __name__ == "__main__":
    if sys.argv[1] == "run": run(sys.argv[2], float(sys.argv[3]))
    elif sys.argv[1] == "sheet": sheet(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5] if len(sys.argv) > 5 else os.path.join(CAM, sys.argv[2] + "_detail.jpg"))
