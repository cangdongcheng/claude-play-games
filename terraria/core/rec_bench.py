"""What the recorder costs, measured OFFLINE on the screen as it is (no key, no click, the game is never raised).
    rec_bench.py old SECONDS OUT        the recorder as it was until 20 Dec: whole screen to the CPU, two copies, bicubic shrink, yuv420p, 30 a second
    rec_bench.py light SECONDS OUT      the light recorder: watch_player.light_frame + the shared picture (shared_frame), LIGHT_FPS a second
    rec_bench.py loop SECONDS [HZ]      my loop's grab (terra_io.grab, the whole game picture) HZ times a second: ms per grab, and whose picture it was
    rec_bench.py same                   with `light` running beside it: is the shared picture the same pixels as my own screen copy?
Each prints one JSON line. Films go to OUT (a scratch folder). `old` and `light` film the screen whatever is on it: they are
measuring tools, not the recorder (which films only while the game is in front).
Not possible on this laptop's graphics chip (tried 20 Dec): shrinking on the chip (scale_d3d11: 'Could not create the texture',
vpp_amf: not supported) and feeding the encoder straight from the chip (PyAV gives the encoder no device: SubmitInput error 18)."""
import gc, json, os, sys, time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))


def screen_graph(av, mon, fps, mouse=1):
    """The copier on the screen the game is on, built once and kept: a screen is given to one copier at a time in a process, and
    a probe that is not let go blocks the next ('Invalid output duplication argument')."""
    for k in range(4):
        g = av.filter.Graph(); c = [g.add("ddagrab", f"output_idx={k}:framerate={fps}:draw_mouse={mouse}"), g.add("hwdownload"), g.add("format", "bgra"), g.add("buffersink")]
        for x, y in zip(c, c[1:]): x.link_to(y)
        try: g.configure(); f = g.pull()
        except Exception: continue
        if (f.width, f.height) == (mon[2] - mon[0], mon[3] - mon[1]): return g
        del f, c, g; gc.collect()
    raise SystemExit("no screen of that size")


def run(variant, seconds, out):
    import av, numpy as np, win32api
    import terra_io as io, watch_player as wp, shared_frame
    h = io.find_terraria(); mon = win32api.GetMonitorInfo(win32api.MonitorFromWindow(h))["Monitor"]; light = variant == "light"
    fps = wp.LIGHT_FPS if light else wp.FPS; fmt = "nv12" if light else "yuv420p"
    g = screen_graph(av, mon, fps, 0 if light else 1)
    box = av.open(os.path.join(out, f"bench_{variant}.mkv"), "w"); v = box.add_stream("h264_amf", rate=fps)
    v.width, v.height, v.pix_fmt, v.time_base = 1280, 720, fmt, Fraction(1, 1000); v.options = {"b": "8000000"}
    share = shared_frame.Writer() if light else None
    T = {"pull": 0.0, "share": 0.0, "shrink": 0.0, "encode": 0.0}; n = 0; t0 = time.time(); c0 = time.process_time(); last = -1
    while time.time() - t0 < seconds:
        a = time.perf_counter(); f = g.pull(); b = time.perf_counter()
        x, y, w, q = io.client_rect(h); pts = int((time.time() - t0) * 1000); crop = (x - mon[0], y - mon[1], w, q)
        if pts <= last: continue
        last = pts; b2 = b
        if light:
            if share.wanted():
                r = wp.rows_of(np, f, crop)
                if r is not None: share.publish(r)
            b2 = time.perf_counter(); e = wp.light_frame(av, np, f, crop, fmt)
        else:
            pic = f.to_ndarray(format="bgra")[crop[1]:crop[1] + q, crop[0]:crop[0] + w]
            e = av.VideoFrame.from_ndarray(pic.copy(order="C"), format="bgra").reformat(1280, 720, "yuv420p")
        e.pts, e.time_base = pts, Fraction(1, 1000); c = time.perf_counter()
        for p in v.encode(e): box.mux(p)
        d = time.perf_counter(); T["pull"] += b - a; T["share"] += b2 - b; T["shrink"] += c - b2; T["encode"] += d - c; n += 1
    wall = time.time() - t0; cpu = time.process_time() - c0
    for p in v.encode(): box.mux(p)
    box.close()
    print(json.dumps({"variant": variant, "pictures_s": round(n / wall, 1), "cpu_share_of_one_core": round(cpu / wall, 3), "shared": share.sent if share else None,
                      "ms": {k_: round(1000 * s_ / max(n, 1), 2) for k_, s_ in T.items()}, "film_mb_min": round(os.path.getsize(os.path.join(out, f"bench_{variant}.mkv")) / 1e6 / wall * 60, 1)}), flush=True)
    if share: share.close()


def loop(seconds, hz):
    import terra_io as io
    h = io.find_terraria(); ms = []; t0 = time.time(); c0 = time.process_time()
    while time.time() - t0 < seconds:
        a = time.perf_counter(); io.grab(h, (0, 0, io.REF_W, io.REF_H)); b = time.perf_counter(); ms.append(1000 * (b - a)); time.sleep(max(0.0, 1 / hz - (b - a)))
    ms.sort(); print(json.dumps({"loop_grab_ms": {"n": len(ms), "median": round(ms[len(ms) // 2], 1), "p90": round(ms[int(len(ms) * .9)], 1)}, "from_recorder": io.SHARED["given"], "own_copy": io.SHARED["own"],
                                 "cpu_share_of_one_core": round((time.process_time() - c0) / (time.time() - t0), 3)}), flush=True)


def same(tries=40):
    """The recorder's picture against my own screen copy taken right after it. The screen may move between the two; a still
    screen (the frozen game) must give the SAME pixels. Reports the best pair."""
    import numpy as np, terra_io as io
    h = io.find_terraria(); box = (0, 0, io.REF_W, io.REF_H); best = None; got = 0
    for _ in range(tries):
        a = io.grab(h, box); shared = io.SHARED["given"]; b = io.grab(h, box, own=True); time.sleep(.12)
        if shared == got: continue                                             # that one was my own copy: nothing to compare
        got = shared; d = np.abs(a.astype(np.int16) - b); r = {"same_shape": a.shape == b.shape, "equal_pixels_share": round(float((d.max(axis=2) == 0).mean()), 5), "largest_difference": int(d.max()), "mean_difference": round(float(d.mean()), 4)}
        if best is None or r["equal_pixels_share"] > best["equal_pixels_share"]: best = r
    print(json.dumps({"compared": got, "best_pair": best}), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "loop": loop(float(a[1]), float(a[2]) if len(a) > 2 else 10)
    elif a == ["same"]: same()
    elif len(a) == 3 and a[0] in ("old", "light"): run(a[0], float(a[1]), a[2])
    else: raise SystemExit(__doc__)
