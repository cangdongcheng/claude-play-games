"""to_mp4.py FILM [MAX_MB]: an .mp4 copy of one of my films beside the .mkv, small enough to send (default at most 28 MB: the
Remote Control upload limit is 30). H.264, yuv420p, faststart, no sound (the films have none). Reads only; sends no input.
The player asked for mp4, not mkv (20 Dec 2026)."""
import os, sys
import av


def convert(src, max_mb=28.0):
    dst = os.path.splitext(src)[0] + ".mp4"
    with av.open(src) as i:
        v = i.streams.video[0]; secs = float(i.duration or 0) / 1e6 or 1.0; fps = v.average_rate or 30
        rate = int(min(2_500_000, max_mb * 8e6 * .92 / secs))
        with av.open(dst, "w", options={"movflags": "+faststart"}) as o:
            s = o.add_stream("libx264", rate=fps); s.width, s.height, s.pix_fmt = v.codec_context.width, v.codec_context.height, "yuv420p"
            s.bit_rate = rate; s.options = {"preset": "veryfast", "maxrate": str(rate), "bufsize": str(rate * 2)}
            s.codec_context.time_base = v.time_base                  # the film's own clock: its frames are NOT evenly spaced
            last = -1
            for f in i.decode(v):
                if f.pts is None or f.pts <= last: continue
                last = f.pts; g = f.reformat(format="yuv420p"); g.pts = f.pts; g.time_base = v.time_base
                for p in s.encode(g): o.mux(p)
            for p in s.encode(): o.mux(p)
    return dst, os.path.getsize(dst) / 1048576, secs


if __name__ == "__main__":
    for a in [x for x in sys.argv[1:] if not x.replace(".", "").isdigit()]:
        lim = next((float(x) for x in sys.argv[1:] if x.replace(".", "").isdigit()), 28.0)
        d, mb, secs = convert(a, lim); print(f"{d}  {mb:.1f} MB  {secs:.0f} s  {'ok' if mb <= lim + 1.5 else 'TOO BIG'}")
