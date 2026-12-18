"""What my legs can do NOW. Everything that plans or predicts a movement asks here: world.py (practice), atlas.py (ways), body.py (reflexes), skills.py.

The player, 18 December: "maybe what you do now only counts your current movement? you also need to take into account where you can move faster and more modes".
Until then jump height, speed and safe fall were numbers spread over four files: with boots I would have planned for slow legs and overshot every ledge.

    GEAR=cloud,boots python exam.py ...        in practice          gear.txt beside this file: what I wear in the real game, one word per item
After putting something on: gear.txt, then play.py drill. The numbers are from the wiki or (guess); only a live measurement makes them true.
"""
import os
from dataclasses import dataclass

KNOWN = {
    "boots": "Hermes Boots and their like: up to 22.7 tiles a second (wiki), but the part above 11 builds up slowly and only on the ground (guess from the game's rules)",
    "cloud": "Cloud in a Bottle: a second jump, about 5 tiles more (wiki); it also ends a fall",
    "blizzard": "Blizzard in a Bottle: a second jump, about 8 tiles more (wiki)",
    "horseshoe": "Lucky Horseshoe: no harm from falling (wiki)",
    "hook": "a grappling hook: brakes falls and pulls up to ledges. Claude Two has none; practice gave one to every body until 18 Dec evening",
}


@dataclass
class Legs:
    names: tuple = ()
    run: float = 3.0                # points per step on the ground with a long run; 3.0 is 11.25 tiles a second
    again: int = 0                  # steps the second jump pushes; 0: I have none
    soft: bool = False              # falling does no harm

    @property
    def fast(self): return self.run * 3.75                                     # tiles a second
    @property
    def upmost(self): return 6 + {0: 0, 11: 4, 22: 7}[self.again]              # tiles I jump up, a little under what is possible
    @property
    def drop(self): return 40 if self.soft or self.again else 20               # tiles I drop on purpose
    @property
    def gap(self): return 11 if self.again else 6                              # tiles I leap over
    @property
    def hook(self): return "hook" in self.names


def legs(words):
    words = tuple(w for w in words.replace(",", " ").split() if w); wrong = [w for w in words if w not in KNOWN]
    if wrong:
        raise SystemExit(f"gear I do not know: {wrong}; I know {sorted(KNOWN)}")
    return Legs(words, 6.06 if "boots" in words else 3.0, 22 if "blizzard" in words else 11 if "cloud" in words else 0, "horseshoe" in words)


_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gear.txt")
NOW = legs(os.environ["GEAR"] if "GEAR" in os.environ else open(_file).read() if os.path.exists(_file) else "")
