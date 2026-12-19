"""Print what the helper currently reads from the screen. Sends no input."""
import terra_io as t, copilot as c
h = t.find_terraria(); v = c.View(h)
print("front", t.is_foreground(h), "| inventory", v.inventory_open(), "| hearts", v.hearts(),
      "| zenith", v.weapon_selected(), "| gap", v.ground_gap(), "|", {k: v.line(k) for k in t.LINES})
