"""core/text_proc.py   The game-text reader in its own process, so a read (median 92 ms on fight frames, worst 163) never sits in a
loop tick (at most 100 ms). A thread did not do: with Python's lock the tick still went to 119 ms (loop_test timing, 22 Dec).
Parent: T = TextProc(); T.give(crop, t) (dropped while the last one is still being read); T.poll() -> events finished so far.
Child (this file run as a program): pickled (crop, t) in on stdin, pickled event lists out on stdout; ends when stdin closes.
Sends no input to the game."""
import os, pickle, subprocess, sys, threading


class TextProc:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, cwd=os.path.dirname(os.path.abspath(__file__)), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.done, self.busy = [], False
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):                                    # blocked in a pipe read almost always: costs the tick nothing
        try:
            while True: ev = pickle.load(self.p.stdout); self.done.extend(ev); self.busy = False
        except Exception as e: self.done.append({"kind": "failed", "why": f"the text reader's process ended ({type(e).__name__})"}); self.busy = True

    def give(self, a, t):
        if self.busy: return False
        try: self.busy = True; pickle.dump((a, t), self.p.stdin, protocol=4); self.p.stdin.flush(); return True
        except Exception: return False

    def poll(self): return [self.done.pop(0) for _ in range(len(self.done))]

    def close(self):
        try: self.p.stdin.close()
        except Exception: pass


if __name__ == "__main__":
    out = sys.stdout.buffer; sys.stdout = sys.stderr                       # nothing but pickles on the pipe
    import gametext
    ev = gametext.Events(reader=gametext.Reader(save_unknown=False))
    while True:
        try: a, t = pickle.load(sys.stdin.buffer)
        except EOFError: break
        try:
            if a is None: import live; live._item_names(gametext.font_reader()); r = []      # only asked whether I am up (live.warm_start): with the item names loaded
            elif isinstance(a, tuple):                                       # ("names", the name line, the lit slot, the told bar): live.names_watch
                import live; bar, e = live.check_told_names(a[1], a[2], a[3]); r = [{"kind": "names", "lit": a[2], "bar": bar, "event": e}]
            else: r = ev.feed(a, t)
        except Exception as e: r = [{"kind": "failed", "why": f"{type(e).__name__}: {str(e)[:80]}"}]
        pickle.dump(r, out, protocol=4); out.flush()
