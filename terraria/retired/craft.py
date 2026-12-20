"""With the bag and the big crafting window open: craft.py RECIPE_X,Y*TIMES>SLOT [...]   SLOT is ROW,COLUMN

    craft.py "178,355*13>1,9" "211,355>1,10"
Look at the window first: recipes move when wood runs out.
"""
import re, sys, time
import gamepad, copilot as c, probe_hunter as p, shot_small

gamepad.front(); time.sleep(.2)
if not c.View(gamepad.hwnd()).inventory_open():
    raise SystemExit("the bag is not open")
hand = p.Controls(gamepad.hwnd(), False)


def click(x, y, wait=.25):
    if hand.user_moved():
        raise SystemExit("the player moved the mouse")
    hand.aim(x, y); time.sleep(.2); hand.press(); time.sleep(.1); hand.release(); time.sleep(wait)


for job in sys.argv[1:]:
    x, y, n, row, col = re.fullmatch(r"(\d+),(\d+)(?:\*(\d+))?>(\d+),(\d+)", job).groups()
    click(int(x), int(y), .4)
    for _ in range(int(n or 1)):
        click(50, 309, .12)
    click(32 + 36 * (int(col) - 1), 32 + 36 * (int(row) - 1))
hand.aim(700, 650); time.sleep(.3); shot_small.save()
