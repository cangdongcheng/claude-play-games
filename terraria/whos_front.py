"""Write down every change of the front window: python whos_front.py MINUTES. Shows what pushed the game aside."""
import sys, time
import win32api, win32gui, win32process, win32con

def name(hwnd):
    try:
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        p = win32api.OpenProcess(win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        return win32process.GetModuleFileNameEx(p, 0).split("\\")[-1]
    except Exception:
        return "unknown program"

end, last = time.time() + 60 * float(sys.argv[1]), None
while time.time() < end:
    hwnd = win32gui.GetForegroundWindow()
    if hwnd != last:
        print(time.strftime("%H:%M:%S"), name(hwnd), "mouse", win32api.GetCursorPos(), flush=True)
        last = hwnd
    time.sleep(.1)
