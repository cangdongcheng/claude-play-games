"""The player shows me how to move: film and keys of THEIR play, for a few minutes.    watch_player.py [MINUTES] [light]   (light, 21 Dec: the same film made with a third of the work, so the game keeps its speed; 30 pictures a second)    MINUTES: at most 120 (the player, 19 Dec: from a new character to the Eye of Cthulhu, maybe 2 hours)]    watch_player.py test

Agreed with the player (18 December 2026): they start it themselves. Only while Terraria is in front. Only the game's own keys in the list below and the mouse:
no other key is ever asked for, so nothing typed elsewhere can get in; while the chat line is open nothing is written either. No microphone, no sound.
Goes to the WD Black: films.folder()/player_N.mkv (the game, 30 pictures a second) and player_N.jsonl (60 lines a second: time, keys, mouse). Ends by itself;
earlier: F8, or close this window. Nobody else reads it, and the player may delete it at any time.
"""
import json, os, sys, threading, time
from fractions import Fraction

KEYS = {"left": 0x41, "right": 0x44, "up": 0x57, "down": 0x53, "jump": 0x20, "hook": 0x45, "smart": 0xA0, "cursor": 0xA2, "mount": 0x52, "heal": 0x48, "buff": 0x42, "use": 1, "use2": 2, "bag": 0x49, "map": 0x4D,
        **{f"key{n}": 0x30 + n for n in range(10)}, "side1": 5, "side2": 6}            # from input profiles.json, Custom; careful: key 1 takes slot 10, key 2 slot 9, the mouse's side keys 1 and 2
STOP, ENTER, ESCAPE, T = 0x77, 0x0D, 0x1B, 0x54
FPS = 30
LIGHT_FPS = 15      # light=True (my own films, 20 Dec): the old pipeline took a whole core (measured, core/rec_bench.py) and my loop copied the
                    # screen a second time; together they slowed the game to 0.55-0.91 on this laptop's one graphics chip.


def rows_of(np, f, crop):
    """The game's own picture inside a downloaded bgra screen frame, as a (h, w, 4) view (no copy), or None when the game's
    picture is not wholly on this screen. crop = (x, y, w, h) inside the frame."""
    x, y, w, q = crop; p = f.planes[0]
    if x < 0 or y < 0 or x + w > f.width or y + q > f.height: return None
    return np.frombuffer(p, np.uint8).reshape(f.height, p.line_size // 4, 4)[y:y + q, x:x + w]


def light_frame(av, np, f, crop, fmt):
    """The film's picture, cheaply: one fast shrink straight to the encoder's own format (measured 14 % of a core at 30 a second,
    against 40 % for copy + copy + bicubic to yuv420p). The whole screen is the game (the usual case): no copy at all."""
    from av.video.reformatter import Interpolation
    if crop != (0, 0, f.width, f.height):
        r = rows_of(np, f, crop)
        f = av.VideoFrame.from_ndarray(np.ascontiguousarray(r if r is not None else f.to_ndarray(format="bgra")[max(0, crop[1]):crop[1] + crop[3], max(0, crop[0]):crop[0] + crop[2]]), format="bgra")
    return f.reformat(1280, 720, fmt, interpolation=Interpolation.FAST_BILINEAR)


class Chat:
    """Enter opens the game's chat line; Enter or Escape closes it. These two are only looked at to fall silent, never written down."""
    def __init__(self): self.open = False; self.was = False

    def step(self, enter, escape):
        if enter and not self.was:
            self.open = not self.open
        self.was = enter
        if escape:
            self.open = False
        return self.open


def line(t, pressed, mouse, box):
    """box: the game's picture on the screen. The mouse in shares of it, seen from its middle, where the player stands."""
    x, y, w, h = box; return {"t": round(t, 3), "keys": sorted(pressed), "mouse": [round((mouse[0] - x) / w - .5, 4), round((mouse[1] - y) / h - .5, 4)]}


def watch(minutes, prefix="player", stop=None, light=False, fps=None, share=True):
    """prefix "claude" and a stop file: my own play, filmed the same way (core/film_me.py), so one tool reads both (the player, 20 Dec).
    light: LIGHT_FPS pictures a second, one fast shrink, and the unshrunk picture shared with my loop (shared_frame) so that the
    screen is copied ONCE for both. The same film (1280 x 720, times in ms), the same keys file. The player's own films: not light."""
    import av, win32api, win32con, win32gui
    import numpy as np
    import films, terra_io as io
    h = io.find_terraria()
    if not h:
        raise SystemExit("Terraria is not open.")
    folder = films.folder(); n = 1 + max([int(f[len(prefix) + 1:-6]) for f in os.listdir(folder) if f.startswith(prefix + "_") and f.endswith(".jsonl") and f[len(prefix) + 1:-6].isdigit()], default=0); base = os.path.join(folder, f"{prefix}_{n:02d}")
    mon = win32api.GetMonitorInfo(win32api.MonitorFromWindow(h))["Monitor"]; g = None; fps = fps or (LIGHT_FPS if light else FPS); sharing, share = share, None
    def copier():
        """The graphics card's copy of the game's screen, as in record.py. Built again after it is lost (23 Dec)."""
        for k in range(4):
            g = av.filter.Graph(); chain = [g.add("ddagrab", f"output_idx={k}:framerate={fps}:draw_mouse={0 if light else 1}"), g.add("hwdownload"), g.add("format", "bgra"), g.add("buffersink")]
            for a, b in zip(chain, chain[1:]): a.link_to(b)
            g.configure()
            if abs(g.pull().height - (mon[3] - mon[1])) < 9: return g
        return None
    for k in range(1):
        g = copier()
        if g is not None: break
    else:
        raise SystemExit("I do not find the screen with the game.")
    print(f"Waiting for Terraria in front. Then {minutes:g} minutes: picture and game keys only. F8 stops. Files: {base}.*", flush=True)
    box = av.open(base + ".mkv", "w"); codec = "libx264"
    try:
        c = av.CodecContext.create("h264_amf", "w"); c.width, c.height, c.pix_fmt, c.time_base = 1280, 720, "yuv420p", Fraction(1, FPS); c.open(); codec = "h264_amf"      # the graphics card writes the film: the game must not get slow
    except Exception:
        pass
    fmt = "nv12" if light and codec == "h264_amf" else "yuv420p"             # nv12 is the graphics card's own format: nothing converted on the way in
    if light and sharing:                                                      # my own films only: the player's hand tests have no loop to feed
        try: import shared_frame; share = shared_frame.Writer()
        except Exception as e: print(f"No shared picture ({type(e).__name__}: {e}): my loop copies the screen itself.", flush=True)
    v = box.add_stream(codec, rate=fps); v.width, v.height, v.pix_fmt, v.time_base = 1280, 720, fmt, Fraction(1, 1000); v.options = {"b": "8000000"} if codec == "h264_amf" else {"preset": "veryfast", "crf": "24"}
    down = lambda c: bool(win32api.GetAsyncKeyState(c) & 0x8000); front = lambda: win32gui.GetForegroundWindow() == h; now = {"begin": None, "quiet": False, "end": False, "keys": 0, "pictures": 0}

    pulse = base + ".pulse"
    last_report = 0.
    last_keys = 0

    def mux(packet):
        nonlocal last_report, last_keys
        box.mux(packet)
        stamp = time.time()
        if prefix == "claude" and stamp-last_report >= .2 and now["keys"] > last_keys:
            last_keys = now["keys"]
            out.flush()
            with open(pulse, "w") as status:
                status.write(str(stamp))
            last_report = stamp

    def hands(out):
        """Sixty times a second, apart from the pictures, so a slow picture never hides a short tap."""
        chat = Chat()
        while not now["end"]:
            time.sleep(1 / 70)
            if not front() or not now["begin"]:
                continue
            now["quiet"] = chat.step(down(ENTER), down(ESCAPE))
            if not now["quiet"]:
                out.write(json.dumps(line(time.time() - now["begin"], [k for k, c in KEYS.items() if down(c)], win32api.GetCursorPos(), io.client_rect(h))) + "\n"); now["keys"] += 1

    with open(base + ".jsonl", "w", encoding="utf8") as out:
        hand = threading.Thread(target=hands, args=(out,), daemon=True); hand.start(); last = -1; lost = None
        while (now["begin"] is None or time.time() - now["begin"] < minutes * 60) and not down(STOP) and not (stop and os.path.exists(stop)):
            # 21 Dec 02:53: the player closed the game and the screen copy failed ("Generic error in an external library"): the
            # recorder died with a traceback and the film was left without its end written. Whatever stops the pictures, the film
            # and the key log are closed properly, and the last line says why.
            try: f = g.pull(); lost = None
            except Exception as e:
                if not win32gui.IsWindow(h): now["why"] = "the game was closed"; break
                # 23 Dec: a fullscreen game minimises when another window comes in front (every park of mine) and the screen
                # copy is lost with it: eight films of seconds in one check. The copy is built again when the screen is back;
                # the film goes on with a gap, as it does while another window is in front. Given up after 3 minutes without one.
                lost = lost or time.time(); now["lost"] = now.get("lost", 0) + 1
                if time.time() - lost > 180: now["why"] = f"the screen copy stopped ({type(e).__name__}: {str(e)[:60]})"; break
                time.sleep(0.5)
                try:
                    g2 = copier()
                    if g2 is not None: g = g2
                except Exception: pass
                continue
            if not win32gui.IsWindow(h): now["why"] = "the game was closed"; break
            if not front() or now["quiet"]:                                    # another window or the chat line: no picture, no key
                continue
            if not now["begin"]:
                now["begin"] = time.time(); print("Recording.", flush=True)
                with open(base + ".json", "w", encoding="utf8") as side: json.dump({"begin": now["begin"], "fps": fps, "size": [1280, 720]}, side)      # the clock's zero, so other logs can be laid beside the film
            x, y, w, q = io.client_rect(h); pts = int((time.time() - now["begin"]) * 1000)
            if light:
                crop = (x - mon[0], y - mon[1], w, q)
                if share is not None and share.wanted():                       # my loop is running: the newest picture, whole, for its readers
                    r = rows_of(np, f, crop)
                    if r is not None: share.publish(r)
                if pts > last:
                    last = pts; e = light_frame(av, np, f, crop, fmt); e.pts, e.time_base = pts, Fraction(1, 1000); now["pictures"] += 1
                    for packet in v.encode(e): mux(packet)
                continue
            pic = f.to_ndarray(format="bgra")[y - mon[1]:y - mon[1] + q, x - mon[0]:x - mon[0] + w]
            if pts > last:
                last = pts; e = av.VideoFrame.from_ndarray(pic.copy(order="C"), format="bgra").reformat(1280, 720, "yuv420p"); e.pts, e.time_base = pts, Fraction(1, 1000); now["pictures"] += 1
                for packet in v.encode(e): mux(packet)
        now["end"] = True; hand.join(1)
        for packet in v.encode(): box.mux(packet)
    box.close()
    if prefix == "claude" and os.path.exists(pulse):
        os.remove(pulse)
    if share is not None: print(f"Shared with my loop: {share.sent} pictures.", flush=True); share.close()
    print(f"Done{' (' + now['why'] + ')' if now.get('why') else ''}: {now['pictures']} pictures, {now['keys']} looks at the keys. Thank you!", flush=True)


def test():
    c = Chat(); got = [c.step(*q) for q in ((0, 0), (1, 0), (1, 0), (0, 0), (0, 0), (1, 0), (0, 0), (1, 0), (0, 1), (0, 0))]
    assert got == [False, True, True, True, True, False, False, True, False, False], got
    p = line(1.23456, ["right", "jump"], (1060, 540), (100, 0, 1920, 1080)); assert p == {"t": 1.235, "keys": ["jump", "right"], "mouse": [0, 0]}, p
    allowed = set(KEYS.values()); assert not allowed & {T, ENTER, ESCAPE, STOP} and len(allowed) == len(KEYS)
    print("ok: chat falls silent, the mouse is measured from the player, only", len(KEYS), "game keys are asked for")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["test"]: test()
    else:
        light = "light" in a; a = [x for x in a if x != "light"]
        if len(a) > 1: raise SystemExit(f"watch_player.py [MINUTES] [light]; also given: {a[1:]}")
        watch(min(120, float(a[0]) if a else 5), light=light, fps=FPS if light else None, share=False)
