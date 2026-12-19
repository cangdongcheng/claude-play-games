"""percept.py   what every brain reads (Obs) and what it may do (Act): one language for the reasoning bench (scenarios.py), the fight
bench (fightsim.py) and the live game (game_obs.py), so a brain tested in one runs unchanged in the others (system review, 19 Dec:
the loop and the fighter each read their own simulator's dict, so nothing learned there could reach the game).

Units: tiles. x grows east; y grows UP (0 = the floor I stand on). dx, dy are from my feet. A field a source cannot know keeps its
default, and a brain must cope with that default (the live game has no "task progress" number, a bench has no hotbar).
"""
import math
from dataclasses import dataclass, field
from typing import NamedTuple, Optional

STEP = .5                                        # the light profile is sampled every half tile...
REACH = 12                                       # ...from 12 tiles west to 12 tiles east


class Seen(NamedTuple):
    """A creature in sight now. name: "unknown" until it is near enough to read (8 tiles)."""
    id: int
    dx: float
    dy: float
    name: str


@dataclass
class Obs:
    t: float = 0.0                              # seconds
    pos: float = 0.0                            # my place along the way (tiles; the sources add sensing noise)
    y: float = 0.0                              # my feet above the floor (jumping)
    life: float = 100.0                         # the life I READ (a false drop is possible)
    hit: bool = False                           # a damage number showed over me this tick
    knock: Optional[int] = None                 # the side I was pushed TOWARD, if I felt it (often not in the dark)
    seen: list = field(default_factory=list)    # [Seen]
    shots: list = field(default_factory=list)   # [(dx, dy, vx)] projectiles in sight
    light: list = field(default_factory=list)   # 0..1 per sample, dx = -REACH + i * STEP; empty = unknown
    walls: dict = field(default_factory=lambda: {-1: 99.0, 1: 99.0})   # tiles to the nearest wall (or end of the way) each side
    hazards: list = field(default_factory=list) # [(west dx, east dx, kind)]: ground I must not step or be pushed onto, as far as I see it.
                                                # kind: "lava" (burns while on it), "drop" (the ground ends: a fall I cannot jump back out of)
    torch_n: int = 0                            # torches I carry
    busy: bool = False                          # in the middle of a longer act (placing a torch, sealing, digging in)
    ready: bool = True                          # the weapon can be used now
    pushed: bool = False                        # being knocked back: no control
    weapon: Optional[dict] = None               # what is in my hand (fightsim.WEAPONS shape)
    # the situation, as far as I know it
    place: str = "cave"                         # surface | tunnel | cave | day | night (fightsim's places)
    night: bool = False
    linked: bool = False                        # this tunnel is linked to the surface
    entrance: Optional[float] = None
    task: Optional[str] = None                  # what the goal has me doing: tunnel, chop, mine, explore, none
    progress: float = 0.0                       # how far the task got (benches only)
    fault_seen: bool = False                    # a fault in my tools has been seen (benches only)
    mode: Optional[str] = None                  # hunt | hold | pass: what the goal wants from a fight
    goal: Optional[float] = None                # dx to where the goal wants me

    def lit(self, dx):
        """How lit the spot dx tiles from me is: the nearest sample; out of range or unknown = dark."""
        i = round((dx + REACH) / STEP)
        return self.light[i] if 0 <= i < len(self.light) else 0.0

    @property
    def light_near(self):
        return sum(self.lit(d) for d in (-3, -1.5, 0, 1.5, 3)) / 5

    @property
    def side_light(self):
        return {s: sum(self.lit(s * d) for d in (1, 2, 3, 4)) / 4 for s in (-1, 1)}


def profile(light_at, held=False):
    """The light profile from a function dx -> 0..1. held: a torch in my hand, everything near counts as lit (scenarios.py)."""
    n = int(2 * REACH / STEP) + 1
    return [1.0 if held else float(light_at(-REACH + i * STEP)) for i in range(n)]


@dataclass
class Act:
    """One tick's wish. Legs and hands are two things: I can walk and swing.
    use: None, "torch" (place one beside me), "hold" (carry one lit), or (ax, ay): use the weapon at that point from my feet.
    do: a longer act the body carries out by itself: seal (a wall on `side`), dig_in, inspect, fix, tweak, task (go on with the goal), wait."""
    move: float = 0.0
    jump: bool = False
    use: object = None
    do: Optional[str] = None
    side: int = 0

    @staticmethod
    def strike(dx, dy, past=False):
        """Use the weapon toward (dx, dy). past: point 2.5 tiles beyond on the same line, so my pointer does not hide the target."""
        if past:
            d = max(1.0, math.hypot(dx, dy)); dx, dy = dx + dx / d * 2.5, dy + dy / d * 2.5
        return Act(use=(dx, dy))

    @property
    def name(self):
        """One word for logs and traces."""
        if self.do: return self.do
        if isinstance(self.use, tuple): return "swing"
        if self.use == "torch": return "torch"
        if self.use == "hold": return "hold_torch"
        return "move" if self.move else "wait"


def from_tuple(a):
    """The reasoners' own decision words -> Act: ("swing", dx, dy, past), ("move", side), ("torch",), ("hold_torch",), ("seal", side),
    ("dig_in",), ("inspect",), ("fix",), ("tweak",), ("task",), ("wait",)."""
    k = a[0]
    if k == "swing": return Act.strike(a[1], a[2], a[3])
    if k == "move": return Act(move=a[1])
    if k == "torch": return Act(use="torch")
    if k == "hold_torch": return Act(use="hold")
    if k == "wait": return Act()
    return Act(do=k, side=a[1] if len(a) > 1 else 0)
