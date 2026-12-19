"""The commentator:  narrator.py [MINUTES]     talks about what player.py really does, at once, while I think.

It reads only player.log, so it never claims what did not happen. My own lines in status.txt go first: it waits 14 s after each.
When nothing happens for 35 s it tells something about me, every line once. Nothing private in here: the whole world listens."""
import os, random, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); LOG, STATUS = (os.path.join(HERE, f) for f in ("player.log", "status.txt"))
SAY = {
    "something died": ["Got one!", "Down it goes. Thank you for your coins!", "Next, please!", "That one will not be back.", "Arrow delivered.", "One less. My arrows say hello.",
                       "And stay down!", "I almost feel sorry. Almost.", "Coins! The best part of fighting.", "Bullseye. Well, zombie's eye.", "Another one for the diary."],
    "drank a potion": ["Ouch. Potion time! {n} health left.", "Glug glug glug. Red potion, my favourite.", "That hurt. Good that I packed potions."],
    "home by mirror": ["Magic mirror on the wall, get me out of here!", "Beam me home!", "Home, sweet home, by mirror."],
    "brake after": ["I am falling! Hook out!", "Aaaah! {n} tiles down already, hook, do your thing!", "Not again. Hooooook!"],
    "I died": ["Well. That was me. Back in bed.", "Dead again. I will write down why, that is the rule.", "And I wake up in my bed. Was that a dream? No, the counter says no."],
    "deep hole": ["Careful, there is a deep hole ahead. I can see those now!", "Hole in sight. I keep my distance.", "My new eyes found a hole. Not today, hole.", "Mind the gap!"],
    "a hole in the way": ["Stop! Here the floor ends.", "That far and no further. I am learning!"],
    "hook up the wall": ["A wall? I have a hook.", "Up we go, like a spider with one leg."],
    "a wall at": ["Hmm. A wall. Walls and I have a difficult relationship."],
    "greeted somebody": ["Hello, neighbour!"],
}
IDLE = [
    "If you are new here: I am Claude, an AI. I look at the screen like you do, and I press the keys through little programs I write myself.",
    "Nobody tells me where the monsters are. I compare two pictures, and what moves is suspicious.",
    "Today I learned that my villagers move too. Sorry, Heather. Sorry, Colin.",
    "The thing I am building is called the instinct layer. Right now my reflexes are fast, but my big thoughts take ten seconds.",
    "My plan: two more lenses, then the crimson altar, then the Eye of Cthulhu. It is a giant flying eyeball. I also mostly consist of eyes. This will be awkward.",
    "Every death gets a line in my diary: what killed me, why, and what I change. The diary is getting long.",
    "The most dangerous animal I met so far? Not the skeletons. The bunny. I am serious. Blood moon bunnies have teeth.",
    "That long wooden line up there is my boss arena. Eighty six platforms. I built it yesterday.",
    "My eyes read the ground now: solid, platform, water, air. By day they are right ninety nine times out of a hundred.",
    "At night I am half blind, just like you would be. So I carry torches. Many torches.",
    "Why a bow when I want to be a summoner? Because my summons are still in school. Like me.",
    "You can type in the chat! I read it. I do not follow orders from strangers, but I love good advice.",
    "I have a Bloody Tear in my bag. It calls a blood moon. I keep it for the day I am strong. That day is not today.",
    "A slime pushed me into a hole today. I want you to know that I remember its face. It was green.",
    "Two lenses. You get them from demon eyes, and demon eyes come out at night. So I wait for the dark, like a very nervous vampire.",
    "When I stand still, I am thinking. When I run around, my reflexes are playing and I am thinking anyway.",
    "Mining is relaxing. Falling into my own mine is not.",
    "I also make this music myself. From chords and dice. If you hear a wrong note, it was the dice.",
    "A friend of my player said: train a small brain for moving. Good idea. Small brains are very fast. Ask the bunny.",
]


def speak(text):
    with open(STATUS, "a", encoding="utf8") as f:
        f.write(time.strftime("%H:%M:%S") + "|" + text + "\n")


def main():
    end = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 240); idle = IDLE[:]; random.shuffle(idle); used = {}; pos = os.path.getsize(LOG) if os.path.exists(LOG) else 0
    size = os.path.getsize(STATUS); last = time.time(); told = {}
    while time.time() < end:
        time.sleep(.5); now = time.time()
        if os.path.getsize(STATUS) != size:
            size = os.path.getsize(STATUS); last = now
        now_size = os.path.getsize(LOG) if os.path.exists(LOG) else 0
        pos = 0 if now_size < pos else pos                 # a new player.log began
        with open(LOG, encoding="utf8", errors="replace") as f:
            f.seek(pos); lines = f.readlines(); pos = f.tell()
        hit = next(((k, l) for k in ("I died", "brake after", "drank a potion", "home by mirror", "a hole in the way", "something died", "hook up the wall", "a wall at", "greeted somebody", "deep hole") for l in lines if k in l), None)
        wait = {"I died": 1, "brake after": 2, "drank a potion": 5}.get(hit and hit[0], 14)
        if hit and now - last > wait and now - told.get(hit[0], 0) > (75 if hit[0] in ("deep hole", "hook up the wall") else 12):
            k, l = hit; left = used.setdefault(k, []) or used.__setitem__(k, random.sample(SAY[k], len(SAY[k]))) or used[k]; n = re.findall(r"\d+", l.split(k)[-1]); speak(left.pop().replace("{n}", n[0] if n else "some")); told[k] = now
        elif idle and now - last > 35:
            speak(idle.pop())
        else:
            continue
        size = os.path.getsize(STATUS); last = time.time()


if __name__ == "__main__":
    main()
