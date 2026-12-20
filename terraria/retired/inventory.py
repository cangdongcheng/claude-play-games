"""Read or clean the open inventory. Slots are ROW,COLUMN counted from 1.

    inventory.py look 4,5 4,6      save slots.png with the tooltip of each slot
    inventory.py sell 4,5 4,6      with a merchant's dialogue open: open the shop and sell the slots
    inventory.py trash 4,6 4,7     move items to the trash slot (only the last can be recovered)
"""
import os, sys, time
from PIL import Image
import terra_io as t, copilot as c, probe_hunter as p, windows

h = t.find_terraria()
windows.bring_to_front(h); time.sleep(.4)
hand = p.Controls(h, False)
xy = lambda s: (32 + 36 * (int(s.split(",")[1]) - 1), 32 + 36 * (int(s.split(",")[0]) - 1))


def ready():
    end = time.time() + 2                    # the first frames after raising the game can be stale
    while not (t.is_foreground(h) and c.View(h).inventory_open()):
        if time.time() > end:
            raise SystemExit("the inventory is not open in front")
        time.sleep(.1)
    if hand.user_moved():
        raise SystemExit("the player moved the mouse")


def open_shop():
    """The Shop button sits below the greeting, which is one to three lines long."""
    for y in (131, 152, 173):
        hand.aim(575, y); time.sleep(.3); hand.press(); time.sleep(.12); hand.release(); time.sleep(.6)
        if c.View(h).inventory_open():
            return
    raise SystemExit("the shop did not open")


def free_shop_slots():
    """Centres of the shop's empty slots, where a click sells the held item."""
    for y in (242, 274, 306):
        for x in range(70, 359, 32):
            a = t.grab(h, (x - 9, y - 9, x + 9, y + 9)).astype(int)
            if a.reshape(-1, 3).std(0).max() < 9:
                yield x, y


def click(x, y):
    ready()
    hand.aim(x, y); time.sleep(.3); hand.press(); time.sleep(.12); hand.release(); time.sleep(.3)


what, slots = sys.argv[1], sys.argv[2:]
try:
    if what == "look":
        sheet = Image.new("RGB", (4 * 400, -(-len(slots) // 4) * 130))
        for k, s in enumerate(slots):
            ready()
            x, y = xy(s)
            hand.aim(x, y); time.sleep(.35)
            sheet.paste(Image.fromarray(t.grab(h, (x - 10, y - 6, x + 290, y + 90))).resize((396, 127)), (k % 4 * 400, k // 4 * 130))
        sheet.save(os.path.join(c.HERE, "slots.png"))
    elif what == "sell":
        if not c.View(h).inventory_open():
            open_shop()
        hand.aim(700, 600); time.sleep(.3)
        free = list(free_shop_slots())
        if len(free) < len(slots):
            raise SystemExit(f"only {len(free)} free shop slots found")
        for s, spot in zip(slots, free):
            click(*xy(s)); click(*spot)
    elif what == "trash":
        for s in slots:
            click(*xy(s)); click(356, 212)
finally:
    hand.release()
hand.aim(700, 600); time.sleep(.4)
Image.fromarray(t.grab(h, (0, 0, 440, 330))).resize((1100, 825)).save(os.path.join(c.HERE, "bag.png"))
print("ok")
