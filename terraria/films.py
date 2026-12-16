"""Where big files go: the player's game drive (WD_BLACK, a USB SSD), or the repo when it is not plugged in."""
import os
import win32api

HERE = os.path.dirname(os.path.abspath(__file__))


def folder(name="videos"):
    """The drive is found by its label: the letter of a USB drive can change."""
    for drive in win32api.GetLogicalDriveStrings().split("\0"):
        try:
            if drive and win32api.GetVolumeInformation(drive)[0] == "WD_BLACK":
                path = os.path.join(drive, "Claude Play Games", name); os.makedirs(path, exist_ok=True); return path
        except Exception:                                  # an empty card reader or a locked drive
            pass
    path = os.path.abspath(os.path.join(HERE, "..", name)); os.makedirs(path, exist_ok=True); return path


if __name__ == "__main__":
    print(folder())
