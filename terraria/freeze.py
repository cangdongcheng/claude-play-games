"""Freeze the game while I think:  freeze.py        back again:  freeze.py go
The rule since death 20: no player.py running = the game is frozen. Needs "Pause When Unfocused"."""
import sys, keys_up, windows as w, gamepad
"go" in sys.argv and w.polite()
print("running" if w.bring_to_front(gamepad.hwnd()) else "NOT in front") if "go" in sys.argv else print("frozen" if w.park() else "NOT frozen")
