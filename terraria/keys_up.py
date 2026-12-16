"""Let go of everything:  keys_up.py"""
import win32api
for vk in (0x41, 0x44, 0x53, 0x57, 0x20):
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 2, 0)
win32api.mouse_event(4, 0, 0)
