"""voices.py - five creatures keep diaries about what really happened to them.

The world runs first, by the rules in world.py. Only then does the language model write, so
nothing it says can change anything. Run it with the environment that has PyTorch:

  shakespeare-env\\Scripts\\python.exe voices.py                   world 26, every tenth day
  shakespeare-env\\Scripts\\python.exe voices.py --world 7 --every 5
  shakespeare-env\\Scripts\\python.exe voices.py --days 36 37 38   just these days
  shakespeare-env\\Scripts\\python.exe voices.py --swap            Vera's voice with Pim's day, and the reverse
  shakespeare-env\\Scripts\\python.exe voices.py --numbers         they're told their eyesight, appetite and days left
  shakespeare-env\\Scripts\\python.exe voices.py --all             every day of a world, saved as it goes, for the island page
  python voices.py --facts                                        the facts alone. No model needed

How a diary is written:
  1. The creature's day is turned into plain facts: only what it could have noticed itself (see `senses`).
     With --numbers it is told its own workings too (see `facts`), which was the first way we tried.
  2. The model is given voices/<name>.md (where it is, what it is like, and example diaries) and the facts.
  3. It writes several versions. Those that break a check are thrown out (see `problem`).
  4. Of the rest, it keeps the most natural of those that are clearly about today (see `aboutness`).
"plain" is the control: the same facts and the same checks, but no character.

It saves diaries/world<N>_<n>.md to read, and a .jsonl with every version, kept or not, and why.
"""
import argparse
import difflib
import hashlib
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

from experiments import PERFECT, before_dawn, rules_with
from world import Config, World

HERE = Path(__file__).parent
SPEAKERS = ["vera", "pim", "oldest", "tired", "loner"]


# ---- the world, and who speaks
class Watched(World):
    """The same world, noting what each creature could see and was choosing between. It changes nothing."""

    def look(self, c):
        """What's in sight as it looks round, before it moves: each square's sugar, and who and what is there."""
        n, x, y = self.config.size, c.square % self.config.size, c.square // self.config.size
        sight = 1 if self.config.ban_sight else c.vision
        places = [(x + dx, y + dy) for dx, dy, _ in self.view(sight)]
        squares = [j * n + i for i, j in places if 0 <= i < n and 0 <= j < n]
        self.around[c.id] = {"sight": sight, "height": self.land[c.square], "sugar": [self.sugar[i] for i in squares], "sea": len(squares) < len(places),
                             "graves": sum(i in self.graves for i in squares), "others": sum(self.at[i] is not None for i in squares)}

    def patrol(self, c):
        self.look(c)
        return super().patrol(c)

    def choose(self, c):
        self.look(c)
        dice, here, n = self.daily.state, c.square, self.config.size
        too_long = self.config.share and self.config.share_by == "square" and self.cap[here] >= 3 and c.stay >= self.config.max_stay
        result = super().choose(c)
        end, target, _, _, followed = result
        self.choices[c.id] = {"moved_on": too_long and not followed and self.sugar[here] >= self.sugar[target],      # it might have stayed otherwise
                              "east": target % n - here % n, "south": target // n - here // n, "sugar": self.sugar[target],
                              "here": self.sugar[here], "followed": followed,
                              "toss": self.daily.state != dice}      # were there equals, so that chance decided?
        return result

    def split(self, pool, people, fallback, events):
        """Where the tax went: who got a share, and what they all had less than."""
        had = {c.id: c.sugar for c in self.creatures}
        super().split(pool, people, fallback, events)
        if fallback != 0.25:                        # that was an estate shared among the young, not the tax
            for c in self.creatures:
                self.estates[c.id] = c.sugar - had[c.id]
            return
        got = [c.id for c in self.creatures if c.sugar > had[c.id]]
        limit = self.config.tax_needy if people else int(max(had[i] for i in got)) + 1        # nobody that poor? Then it goes to the poorest quarter
        levy = {c.id: events[c.id].taxed if c.id in events else 0 for c in self.creatures}
        ahead = [c.id for c in self.creatures if c.sugar - had[c.id] > levy[c.id]]                # got more than was taken from them
        self.shared_out = {"with": got, "under": limit, "ahead": ahead, "richest": max((had[i] + levy[i] for i in ahead), default=0)}


def live(seed, days, tax=0):
    """Run the world. Returns {creature id: {day: (its event, that morning's paper)}}."""
    world, lives = Watched(Config(**rules_with(tax)[0]), seed), {}
    for day in range(1, days + 1):
        paper, world.choices, world.around, world.shared_out, world.estates = world.paper, {}, {}, None, {}
        before_dawn(world, tax)
        events = world.step()["events"]
        for e in events:
            e.receipt = world.shared_out if e.taxed else None      # where its tax went
            e.shared = 0                        # what the tax gave it: all it got, less what a lookout handed it
            if world.config.tax and e.got:
                handed = sum(o.gave for o in events if o.helped == e.creature.id)
                handed += world.estates.get(e.creature.id, 0)
                e.shared = e.got - handed if e.got - handed > 1e-9 else 0
            e.took, e.given = e.taxed, e.shared      # what it notices. If both in one night, only the difference
            if e.taxed and e.shared:
                gain = e.shared - e.taxed
                e.took, e.given = (-gain if gain <= -0.05 else 0), (gain if gain >= 0.05 else 0)
            e.choice = world.choices.get(e.creature.id)      # None for a lookout, which is on patrol
            e.around = world.around[e.creature.id]
            e.sight = e.around["sight"]         # how far it could see today, if long sight is banned on some days
            e.age = e.creature.age              # the creature goes on ageing, so note it now
            lives.setdefault(e.creature.id, {})[day] = (e, paper)
    return lives


def choose_cast(lives):
    """Vera and Pim are themselves. The numbers choose the rest, looking back over whole lives of 30 days or more."""
    def mean(life, what):
        return sum(what(e) for e, _ in life.values()) / len(life)

    name = {i: next(iter(life.values()))[0].creature.name for i, life in lives.items()}
    cast = {name[i].lower(): i for i in lives if name[i]}
    rest = {i: life for i, life in lives.items() if not name[i] and len(life) >= 30}
    rules = [("oldest", lambda i: -max(e.age for e, _ in rest[i].values())),                     # lived longest
             ("tired", lambda i: mean(rest[i], lambda e: e.now / e.creature.metabolism)),        # always nearest to running out
             ("loner", lambda i: mean(rest[i], lambda e: len(e.met)))]                           # had the fewest neighbours
    for role, rule in rules:
        if rest:
            cast[role] = min(rest, key=rule)
            del rest[cast[role]]
    return cast


# ---- one day, as facts
SMALL = dict(enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                       "sixteen seventeen eighteen nineteen twenty".split()))      # numbers as words


def count(n, thing):
    return f"{n} {thing}" if n == 1 else f"{n} {thing}s"


def called(e_or_id, lives):
    return next(iter(lives[e_or_id].values()))[0].creature.name or f"No. {e_or_id}"


def facts(life, day, lives):
    """What this creature could truthfully say about its day, in the first person so the model knows who is speaking."""
    e, paper = life[day]
    c, sugar = e.creature, round(e.now)
    say = [f"Day {day}. I am {count(e.age, 'day')} old. I can see {count(e.sight, 'square')} and I need {c.metabolism} sugar a day."]
    say.append(f"I ate {e.ate}." if e.ate else "I found nothing to eat.")
    say.append(f"I have {sugar} sugar left, " + (f"enough for {count(int(e.now // c.metabolism), 'day')}." if e.now >= c.metabolism else "not enough for tomorrow."))
    same = 1
    while day - same in life and round(life[day - same][0].now) == sugar:
        same += 1
    if same >= 5:
        say.append(f"I have had exactly {sugar} sugar for {same} days.")
    if e.watching:
        say.append("I was on lookout duty, watching for anyone starving.")
    elif e.start == e.end:
        say.append("I stayed on the same square.")
    if e.gave:
        say.append(f"I gave {round(e.gave)} sugar to {called(e.helped, lives)}, who looked close to starving.")
    givers = [i for i, other in lives.items() if day in other and other[day][0].helped == c.id]
    for i in givers:
        say.append(f"{called(i, lives)} gave me {round(lives[i][day][0].gave)} sugar.")
    say.append(" and ".join(called(i, lives) for i in e.met[:2]) + (" was" if len(e.met) == 1 else " were") + " beside me." if e.met else "Nobody was beside me.")
    if e.heard:
        seen = sum(h["east"] ** 2 + h["south"] ** 2 <= e.sight ** 2 for h in e.heard)
        news = "could already see all of it" if seen == len(e.heard) else "could not see it" if not seen else "could already see some of it"
        tellers = called(e.heard[0]["who"], lives) if len(e.heard) == 1 else f"{len(e.heard)} others"
        say.append(f"{tellers} called out to me where sugar was. I {news}.")
    if paper["starved"]:
        say.append(f"The paper says {'one creature' if paper['starved'] == 1 else SMALL[paper['starved']] + ' creatures'} starved yesterday.")
    elif paper["quiet"] >= 5:
        say.append(f"The paper says nobody has starved for {paper['quiet']} days.")
    return " ".join(say)



def word(n):
    return SMALL.get(n, str(n))


def about(sugar, mine):
    """Roughly how much, in words: "about two of my sugar" or "about two sugar"."""
    if sugar < (0.75 if mine else 0.25):
        much = "a little"
    elif sugar < 2.25:
        much = ["about half a", "about one", "about one and a half", "about two"][max(round(sugar * 2), 1) - 1]
    else:
        much = f"about {word(round(sugar))}"
    return f"{much} of my sugar" if mine else f"{much} sugar"


def way(east, south):
    """Which way that is, in words. North is up the map."""
    return "-".join(([] if not south else ["south" if south > 0 else "north"]) + ([] if not east else ["east" if east > 0 else "west"]))


def decided(e, size=40):
    """What it saw and which way it went, as the creature would put it. It says so when nothing favoured one place, but not
    that chance decided: a creature can't know that. If it gives a reason, that's its own invention."""
    c = e.choice
    went = way(e.end % size - e.start % size, e.end // size - e.start // size)
    if not went:
        return ""                                   # `senses` says that it stayed
    if c["followed"]:
        return f"I went {went}, because I remembered being told of sugar that way."
    if c["toss"]:
        return f"Several places looked just as good. I went {went}."
    far = abs(c["east"]) + abs(c["south"])
    if far == 1:
        return f"The best place I could see was just to the {went}. I went there."
    return f"The best place I could see was {word(far)} steps to the {way(c['east'], c['south'])}. I set off {went}."


def scene(e):
    """What it saw when it looked round that morning, before it moved."""
    a = e.around
    piles = [s for s in a["sugar"] if s]
    place = "on top of a hill" if a["height"] == 4 else "on the side of a hill" if a["height"] else "on flat ground"
    share = len(piles) / len(a["sugar"])
    cubes = ("with bare green squares all round" if not piles else "with one pile of white cubes in sight" if len(piles) == 1 else
             "with a few white cubes here and there" if share < 0.4 else "with white cubes on many of the squares" if share < 0.9 else
             "with white cubes all around me")
    also = (["the sea"] if a["sea"] else []) + (["a gravestone"] if a["graves"] == 1 else ["some gravestones"] if a["graves"] else [])
    say = f"This morning I was {place}, {cubes}."
    if also:
        say += f" I could see {' and '.join(also)}."
    return say + (" Nobody else was in sight." if not a["others"] else "")


def senses(life, day, lives):
    """The same day, as it might seem from inside. Nobody tells a creature how far it sees, how much it needs or how the
    ground works. It has its body, what's in front of it, and what it remembers. Everything here is true, and comes only
    from its own days so far. (Inspired by "The Ground Has Kinds", another Claude's walker that doesn't know its own rule.)"""
    e, paper = life[day]
    c, past = e.creature, [life[d][0] for d in sorted(life) if d < day]
    say = ["This is my first day." if not past else f"I have lived {word(len(past) + 1)} days."]

    say.append(scene(e))
    if past and e.sight != past[-1].sight:
        say.append("I could not see as far as I could yesterday." if e.sight < past[-1].sight else "I could see further than I could yesterday.")
    if e.choice and e.choice["moved_on"]:
        say.append("The Committee said I had been on my square long enough.")
    if e.choice and decided(e):
        say.append(decided(e))

    # the ground: what it gave, against what it usually gives
    ate = [p.ate for p in past]
    say.append(f"I ate {word(e.ate)}." if e.ate else "I found nothing to eat.")
    run = next((i for i, a in enumerate(reversed(ate)) if a != e.ate), len(ate)) + 1              # days in a row of this
    before = next((i for i, a in enumerate(reversed(ate)) if a != ate[-1]), len(ate)) if ate else 0    # and of whatever came before
    if past and run == len(past) + 1 and run >= 3:
        say.append("It has been the same every day of my life.")
    elif run >= 4:
        say.append(f"It has been the same for {word(run)} days.")
    elif run == 1 and before >= 4:
        say.append(f"For {word(before)} days before this it was {word(ate[-1]) if ate[-1] else 'nothing'}.")
    elif past and e.ate > max(ate):
        say.append("I have never had so much in a day.")
    elif past and e.ate and e.ate not in ate:
        say.append("The ground has never given that before.")
    if e.choice and e.seen > max(e.ate, e.choice["sugar"]):       # someone was on it, or in the way
        say.append("I saw better ground, but could not get to it.")

    # its body
    change, left = round(e.now) - round(e.had), e.now / c.metabolism
    say.append("I feel " + ("fuller than" if change > 0 else "emptier than" if change < 0 else "just the same as") + " this morning.")
    if left < 1:
        say.append("I am almost empty.")
    elif left < 3:
        say.append("I am very hungry.")
    elif left >= 40:
        say.append("I carry far more than I use.")

    # the others
    if e.watching:
        say.append("I was on lookout, watching for anyone starving.")
    elif e.start == e.end:
        always = all(p.start == p.end for p in past)
        say.append("I stayed on the same square" + (", where I have always been." if past and always else "."))
        if e.choice and not e.choice["toss"]:
            say.append("Nowhere I could go looked better.")
    if e.gave:
        times = sum(p.helped == e.helped for p in past)
        say.append(f"I gave sugar to {called(e.helped, lives)}, who looked close to starving." + (" It was not the first time." if times else ""))
    for i, other in lives.items():
        if day in other and other[day][0].helped == c.id:
            say.append(f"{called(i, lives)} gave me sugar.")
    # the tax, which it knows only as something the Committee does. If sugar was taken and given back in one night, it's told
    # only the difference (Edward's idea, 1 January 2027: being told both left nobody able to say how they were doing)
    for what, sugar, usual in (("took", e.took, [p.took for p in past]), ("gave me", e.given, [p.given for p in past])):
        if sugar:
            run = next((i for i, a in enumerate(reversed(usual)) if not a), len(usual)) + 1
            line = f"The Committee {what} {about(sugar, what == 'took')}"
            if what == "took":                      # Edward's idea: say where it went
                both = bool(e.shared)
                others = sum(i != c.id for i in e.receipt["ahead" if both else "with"])
                if others:
                    line += f" and shared it with {word(others)} other{'s' * (others > 1)}"
                    if not both:
                        line += f", who had less than {word(round(e.receipt['under']))} put by"
                    elif e.receipt["richest"] < e.now - e.shared + e.taxed:
                        line += ", who had less than me"
            say.append(line + "."
                       + (" It had never done that before." if past and not any(usual) else f" It has done that for {word(run)} days." if run >= 4 else ""))
    if e.met:
        say.append(" and ".join(called(i, lives) for i in e.met[:2]) + (" was" if len(e.met) == 1 else " were") + " beside me.")
        if past and not any(p.met for p in past):
            say.append("Nobody ever was before.")
        elif past and len(e.met) == 1:
            times = sum(e.met[0] in p.met for p in past)
            say.append("We had not met before." if not times else "We have met before.")
    else:
        alone = next((i for i, p in enumerate(reversed(past)) if p.met), len(past)) + 1
        say.append("Nobody was beside me." + (" Nobody ever has been." if alone == len(past) + 1 and past else
                                              f" Nobody has been for {word(alone)} days." if alone >= 4 else ""))
    if e.heard:
        seen = [h["east"] ** 2 + h["south"] ** 2 <= e.sight ** 2 for h in e.heard]
        tellers = called(e.heard[0]["who"], lives) if len(e.heard) == 1 else "Several others"
        say.append(f"{tellers} called out to me where sugar was. " + ("I was already looking at it." if all(seen) else
                   "I could not see it myself." if not any(seen) else "I was already looking at some of it."))
    if paper["starved"]:
        say.append(f"The paper says {'one' if paper['starved'] == 1 else word(paper['starved'])} of us starved.")
    elif paper["quiet"] >= 5:
        say.append("The paper says nobody has starved lately.")
    return " ".join(say)


# ---- the words
INTRO = """These are diaries from a small green island with two hills. There is nothing on it but grass, sugar, gravestones, the sea and fifty creatures. Everyone must eat sugar every day or starve. In the evening each creature writes one or two short sentences about its own day. It never makes anything up."""
INSIDE = """These are records kept by small creatures on an island. None of them knows the rules it lives by, how big the island is, or why anything happens. In the evening each one writes one, two or three short sentences about what it noticed or decided. It never makes anything up, and it may wonder."""
WORDS = {w: n for n, w in SMALL.items()}

# Saying the word on the left is a claim, so the facts must contain something on the right.
CLAIMS = [(r"lookout|on watch|on duty|watched", "lookout"), (r"starv", "starv"), (r"\bI('ve| have| had)? starved\b|starved\W+it was me\b", "I starved"),   # it's alive to write this
          (r"\bpaper\b", "paper"), (r"\bcommittee\b|\btax", "Committee"),
          (r"\bI (gave|shared|helped)|\ba box\b", "I gave|gave me|shared it with"),
          (r"(?<!ground )(?<!here )gave me", "gave me"), (r"\bgiven", "gave me|shared it with"),
          (r"\b(told|called|calling|shouted|pointed)\b", "called out"), (r"\bsea\b|\bwater\b|\bwaves?\b", "the sea"), (r"grave", "gravestone"), (r"\bhills?\b", "hill"),
          (r"\b(others|friend|stranger|company|neighbours?)\b", "beside me\.|called out|gave|shared it with"),
          (r"\bsame square|\bstayed\b|\bdidn't move", "same square"), (r"\b(nothing to eat|found nothing|ate nothing|didn't eat)", "nothing to eat")]
NOT_HERE = r"\b(beds?|trees?|forests?|houses?|doors?|tables?|towns?|roads?|boats?|birds?|boys?|girls?|m[ae]n|wom[ae]n|child(ren)?|breakfast|dinner|money)\b"


def opening(speaker):
    text = (HERE / "voices" / f"{speaker}.md").read_text("utf-8-sig")
    return re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()


def not_to_copy(speaker):
    """The example diaries, and each sentence of a first-person opening. The model may learn from them but not repeat them."""
    text = opening(speaker)
    scene = [] if speaker.startswith("numbers/") else re.findall(r"[^.!?]+[.!?]", text.split("Facts:")[0])
    return [t.strip() for t in re.findall(r"^Diary: (.+)", text, re.M) + scene]


def prompt(speaker, day_facts):
    """What the model reads. The examples come first and the creature's own opening last, next to today. The other way
    round, the examples were freshest and the opening hardly counted."""
    text = opening(speaker)
    if speaker.startswith("numbers/"):
        return f"{INTRO}\n\n{text}\n\nFacts: {day_facts}\nDiary:"
    start = text.index("Facts:")
    return f"{INSIDE}\n\n{text[start:]}\n\n{text[:start].strip()}\n\nFacts: {day_facts}\nDiary:"


def most_sentences(speaker):
    """As many as the longest example diary has, and at least two."""
    return max([2] + [len(sentences(d)) for d in re.findall(r"^Diary: (.+)", opening(speaker), re.M)])


def sentences(line):
    return re.findall(r"[^.!?]+(?:[.!?](?=\d)[^.!?]*)*[.!?]+", line.replace("No. ", "No~"))


def tidy(text, most=2):
    """The first line only, no more than `most` sentences, and none left unfinished."""
    line = text.strip().split("\n")[0].strip().strip('"')
    return " ".join(sentences(line)[:most]).replace("No~", "No. ").replace("  ", " ").strip()


def numbers(text):
    """Every number in the text, in figures or words. "One" is left out, because it's usually "someone" or "the one"."""
    text = re.sub(r"No\. \d+", "", text)                 # names are checked separately
    found = {int(n) for n in re.findall(r"\d+", text)}
    return found | {WORDS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in WORDS and w != "one"}


def runs(text, length=5):
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {tuple(words[i:i + length]) for i in range(len(words) - length + 1)}


def problem(text, day_facts, speaker, written):
    """Why this version can't be used, or None. These catch wrong numbers, names and a few claims, not every untruth."""
    if len(text.split()) < 3:
        return "too short or unfinished"
    if re.search(r"\b(facts|diary|diaries)\b|https?:", text, re.I):
        return "talks about the page"
    wrong = numbers(text) - numbers(day_facts)
    if wrong:
        return f"wrong number: {min(wrong)}"
    names = r"No\. \d+|\bVera\b|\bPim\b"
    for name in re.findall(names, text):
        if name not in re.findall(names, day_facts):
            return f"wrong name: {name}"
    for name in re.findall(r"\b(?:north|south|east|west)\b", text.lower()):
        if name not in day_facts:
            return f"wrong way: {name}"
    if "Nobody was beside me" in day_facts and re.search(r"\bbeside me\b", text) and not re.search(r"\b(nobody|no one|none)\b", text, re.I):
        return "nobody was beside it"
    examples = not_to_copy(speaker)
    if any(text in e or runs(text, 4) & runs(e, 4) - runs(day_facts, 4) for e in examples):
        return "copied from its examples or opening"
    for claim, needed in CLAIMS:
        if re.search(claim, text, re.I) and not re.search(needed, day_facts.replace("Nobody was beside me.", "")):
            return f"untrue: {re.search(claim, text, re.I)[0]}"
    if re.search(NOT_HERE, text, re.I):
        return f"not on the island: {re.search(NOT_HERE, text, re.I)[0]}"
    if any(difflib.SequenceMatcher(None, text.lower(), old.lower()).ratio() > 0.75 for old in written[-20:]):
        return "repeats an earlier diary"
    return None


CHOOSING = r"\b(north|south|east|west|several (ways|places)|everywhere|anywhere|cho(ose|osing|sen?|ice)|deci\w+|liked best)\b"


def pick(rows, day_facts, toss):
    """The version to keep. Taking the highest score favours strings of numbers, so it's the most natural of those
    clearly about today. If chance settled where it went, versions that talk about choosing come first, unless they
    mostly repeat the facts. That steers the subject, not what it says about it."""
    good = [r for r in rows if not r["problem"]]
    if toss:
        about_it = [r for r in good if re.search(CHOOSING, r["text"], re.I)
                    and len(runs(r["text"], 3) & runs(day_facts, 3)) < len(runs(r["text"], 3)) / 2]
        good = about_it or good
    most = max((r["about"] for r in good), default=0)          # below zero if none is really about today
    return min((r for r in good if r["about"] >= min(most, most / 2)), key=lambda r: r["strange"], default=None)


class Writer:
    prompt, not_to_copy, most_sentences = map(staticmethod, (prompt, not_to_copy, most_sentences))      # letters.py has its own

    def __init__(self, args):
        sys.path.insert(0, str(HERE / "Golfball+LoRA_Experiments"))
        import lora_author                      # reused: it loads the model onto the graphics card
        import torch
        self.torch, self.device, self.args = torch, lora_author.DEVICE, args
        self.tok, self.model = lora_author.load(args)
        self.model.eval()

    def no_copying(self, speaker, day_facts, start):
        """Stops the model as it writes from using any four tokens in a row out of the examples or the opening,
        unless they are in today's facts too."""
        banned = {}
        for example in self.not_to_copy(speaker):
            for part in re.split(r"No\. \d+|\d+", example):          # names and numbers are fine to use
                ids = self.tok(" " + part.strip())["input_ids"]
                for i in range(len(ids) - 3):
                    if self.tok.decode(ids[i:i + 4]).strip() not in day_facts:
                        banned.setdefault(tuple(ids[i:i + 3]), []).append(ids[i + 3])

        def block(ids, scores):
            for row, so_far in enumerate(ids[:, start:].tolist()):
                for token in banned.get(tuple(so_far[-3:]), []):
                    scores[row, token] = -float("inf")
            return scores
        return [block]

    def read(self, text, copies):
        """Reads a long text once and shares what was read between `copies` lines of writing. Reading it afresh for each
        was much of the work. Returns its tokens and the model's memory of all but the last one."""
        ids = self.tok(text, return_tensors="pt")["input_ids"].to(self.device)
        memory = self.model(input_ids=ids, logits_to_keep=1, use_cache=True).past_key_values
        memory.crop(-1)
        memory.batch_repeat_interleave(copies)
        return ids.expand(copies, -1), memory

    def versions(self, jobs, seed):
        """Several tries at each diary in `jobs`, a list of (speaker, day_facts), all written side by side. They can't see each
        other. Two diaries take no longer than one, because the card is mostly waiting for Python. The memory is set aside
        at its full size first: left to grow, two overflow a 6 GB card and crawl. Three don't fit at all."""
        torch, tok, tries, end = self.torch, self.tok, self.args.tries, self.tok.eos_token_id
        from transformers import StaticCache
        most = [self.most_sentences(speaker) for speaker, _ in jobs]
        steps = 24 * max(most)
        prompts = [tok(self.prompt(*job))["input_ids"] for job in jobs]
        start = max(map(len, prompts))
        blocks = [self.no_copying(*job, 0)[0] for job in jobs]
        torch.manual_seed(seed)
        with torch.inference_mode():
            # read each prompt once, the shorter ones padded on the left
            ids = torch.tensor([[end] * (start - len(p)) + p for p in prompts], device=self.device)
            mask = torch.tensor([[0] * (start - len(p)) + [1] * len(p) for p in prompts], device=self.device)
            read = self.model(input_ids=ids, attention_mask=mask, position_ids=(mask.cumsum(1) - 1).clamp(min=0), logits_to_keep=1, use_cache=True)
            memory = StaticCache(config=self.model.config, max_cache_len=start + steps)
            for fixed, layer in zip(memory.layers, read.past_key_values.layers):
                fixed.update(layer.keys.repeat_interleave(tries, 0), layer.values.repeat_interleave(tries, 0))
                layer.keys = layer.values = None
            scores, mask = read.logits[:, -1].repeat_interleave(tries, 0), mask.repeat_interleave(tries, 0)
            place, rows, done = mask.sum(1, keepdim=True), [[] for _ in mask], [False] * len(mask)
            out = torch.empty((len(mask), 0), dtype=torch.long, device=self.device)
            for step in range(steps):
                scores = scores.float()
                for k, block in enumerate(blocks):
                    scores[k * tries:(k + 1) * tries] = block(out[k * tries:(k + 1) * tries], scores[k * tries:(k + 1) * tries])
                # choose at random among the likeliest words that make up 95% of the chances
                chance, order = (scores / self.args.temperature).softmax(-1).sort(-1, descending=True)
                chance[chance.cumsum(-1) - chance > 0.95] = 0
                new = order.gather(1, torch.multinomial(chance, 1))
                out = torch.cat([out, new], 1)
                for i, token in enumerate(new[:, 0].tolist()):
                    if not done[i]:
                        rows[i].append(token)
                        text = tok.decode(rows[i], skip_special_tokens=True).lstrip()
                        limit = most[i // tries]      # a new line, or a sentence more than `tidy` will keep
                        done[i] = token == end or "\n" in text or len(sentences(text)) > limit or len(rows[i]) >= 24 * limit
                if all(done) or step == steps - 1:
                    break
                mask = torch.cat([mask, mask.new_ones(len(mask), 1)], 1)
                scores = self.model(input_ids=new, attention_mask=mask, position_ids=place, past_key_values=memory, use_cache=True).logits[:, -1]
                place = place + 1
        texts = [tidy(tok.decode(row, skip_special_tokens=True), most[i // tries]) for i, row in enumerate(rows)]
        return [texts[k * tries:(k + 1) * tries] for k in range(len(jobs))]

    def surprise(self, before, texts):
        """How unlikely the model finds each of these texts after `before`, in bits."""
        torch, end = self.torch, self.tok.eos_token_id
        rows = [self.tok(" " + t)["input_ids"] for t in texts]
        longest = max(map(len, rows))
        with torch.inference_mode():
            ids, memory = self.read(before, len(texts))
            x = torch.tensor([[ids[0, -1].item()] + r + [end] * (longest - len(r)) for r in rows]).to(self.device)
            mask = torch.tensor([[1] * len(r) + [0] * (longest - len(r)) for r in rows]).to(self.device)
            logits = self.model(input_ids=x, past_key_values=memory).logits[:, :-1].float()
        bits = torch.nn.functional.cross_entropy(logits.transpose(1, 2), x[:, 1:], reduction="none") / 0.6931
        return (bits * mask).sum(1).tolist()

    def aboutness(self, speaker, day_facts, texts):
        """How much the facts helped: bits saved by knowing this day, compared with being told nothing about it.
        High means it could only be about today. Near zero means it would do for any day.
        Second number: how unnatural the model finds it, in bits a word."""
        told = self.surprise(self.prompt(speaker, day_facts), texts)
        untold = self.surprise(self.prompt(speaker, "A day on the island."), texts)
        return [(round(b - a, 1), round(a / len(t.split()), 1)) for a, b, t in zip(told, untold, texts)]

    def write(self, speaker, day_facts, seed, written, toss=False):
        """One diary: (the version kept, all of them)."""
        return self.choose(self.versions([(speaker, day_facts)], seed)[0], speaker, day_facts, written, toss)

    def choose(self, texts, speaker, day_facts, written, toss):
        rows = [{"text": t, "problem": problem(t, day_facts, speaker, written)} for t in texts]
        good = [r for r in rows if not r["problem"]]
        self.torch.cuda.empty_cache()              # a 6 GB card is nearly full by now, and a full one slows right down
        if good:
            for row, (about, strange) in zip(good, self.aboutness(speaker, day_facts, [r["text"] for r in good])):
                row["about"], row["strange"] = about, strange
        self.torch.cuda.empty_cache()
        best = pick(rows, day_facts, toss)
        return best["text"] if best else None, rows


# ---- a whole world, for the island page
def write_all(args):
    """Every day of the cast's lives, in their own voices, kept in diaries/diaries.db with every version and why it was
    thrown out. Saved after each diary, so it can be stopped at any time: run it again and it carries on. A change to a voice
    or a setting changes `recipe`, so those diaries are written afresh and the old ones stay."""
    lives, rules = live(args.world, 100, args.tax), rules_with(args.tax)[1]
    cast = choose_cast(lives)
    db = sqlite3.connect(HERE / "diaries" / "diaries.db")
    db.execute("""CREATE TABLE IF NOT EXISTS diaries (world INTEGER, creature INTEGER, day INTEGER, voice TEXT, recipe TEXT, toss INTEGER,
                  facts TEXT, text TEXT, versions TEXT, rules TEXT NOT NULL DEFAULT '', PRIMARY KEY (world, creature, day, recipe))""")
    if "rules" not in [column[1] for column in db.execute("PRAGMA table_info(diaries)")]:        # made before there were any
        db.execute("ALTER TABLE diaries ADD COLUMN rules TEXT NOT NULL DEFAULT ''")
    done, history, wanted = 0, {}, []
    for role, i, day in [(role, i, day) for day in range(1, 101) for role, i in cast.items() if day in lives[i] and not lives[i][day][0].died]:
        day_facts, choice = senses(lives[i], day, lives), lives[i][day][0].choice
        wanted.append({"role": role, "creature": i, "day": day, "facts": day_facts, "toss": bool(choice and choice["toss"]), "recipe": recipe_for(role, args)})
    old = {(c, d, recipe): (f, t) for c, d, recipe, f, t in db.execute("SELECT creature, day, recipe, facts, text FROM diaries WHERE world=?", (args.world,))}
    writer, start, n = None, time.time(), 0
    while n < len(wanted):
        job = wanted[n]
        saved = old.get((job["creature"], job["day"], job["recipe"]))
        if saved and saved[0] == job["facts"]:
            pair, texts = [job], [saved[1]]
        else:
            writer = writer or Writer(args)
            pair = [job]                    # with the next one, unless that's by the same creature: it must see this one first, so as not to repeat it
            if n + 1 < len(wanted) and wanted[n + 1]["role"] != job["role"]:
                pair.append(wanted[n + 1])
            tries, texts = writer.versions([(j["role"], j["facts"]) for j in pair], args.seed * 1000 + job["day"]), []
            for j, versions in zip(pair, tries):
                text, rows = writer.choose(versions, j["role"], j["facts"], history.setdefault(j["role"], []), j["toss"])
                texts.append(text)
                db.execute("INSERT OR REPLACE INTO diaries VALUES (?,?,?,?,?,?,?,?,?,?)", (args.world, j["creature"], j["day"], j["role"], j["recipe"],
                           j["toss"], j["facts"], text, json.dumps(rows, ensure_ascii=False), rules))
                done += 1
            db.commit()
            if done % 50 < len(pair):
                print(f"day {job['day']}: {done} written, {(time.time() - start) / done:.1f} seconds each", flush=True)
        for j, text in zip(pair, texts):
            if text:
                history.setdefault(j["role"], []).append(text)
        n += len(pair)
    print(f"World {args.world}{' with ' + rules if rules else ''}: {len(wanted)} days to write about, {sum(map(len, history.values()))} diaries, {done} of the days done this time.")


def recipe_for(role, args):
    """A short code for everything that shapes the words. If it changes, the diaries are out of date."""
    parts = [args.model, args.seed, args.tries, args.temperature, INSIDE, opening(role)] + ([rules_with(args.tax)[1], "the difference"] if args.tax else [])
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:12]


# ---- putting it together
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", type=int, default=26)
    ap.add_argument("--every", type=int, default=10, help="write every this many days")
    ap.add_argument("--days", type=int, nargs="+", help="or just these days")
    ap.add_argument("--seed", type=int, default=1, help="the model's luck. The world doesn't change")
    ap.add_argument("--tries", type=int, default=8, help="versions of each diary to choose from")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--swap", action="store_true", help="only Vera and Pim, each also writing about the other's day")
    ap.add_argument("--facts", action="store_true", help="show the facts and stop")
    ap.add_argument("--numbers", action="store_true", help="tell each creature its eyesight, appetite and days left")
    ap.add_argument("--model", default="Qwen/Qwen3-1.7B-Base")
    ap.add_argument("--all", action="store_true", help="every day of one world, into diaries/diaries.db, without the plain control")
    ap.add_argument("--tax", type=int, default=0, choices=(0, 1, 2, 5, 10), help="with a wealth tax of this many percent a day")
    ap.add_argument("--perfect", dest="tax", action="store_const", const=PERFECT, help="the perfect game, for world 26 only: its rules change from day to day")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")      # Windows consoles need telling
    if args.all:
        return write_all(args)
    days = args.days or list(range(args.every, 101, args.every))

    lives = live(args.world, max(days), args.tax)
    # the cast is chosen from 100 days, whichever days are asked for
    cast = choose_cast(lives if max(days) >= 100 else live(args.world, 100, args.tax))
    who = {role: called(i, lives) if i in lives else f"No. {i}" for role, i in cast.items()}
    if args.swap:
        parts = [(voice, whose) for whose in ("vera", "pim") for voice in ("vera", "pim", "plain")]
    else:
        parts = [(voice, whose) for whose in cast for voice in (whose, "plain")]

    title = f"# World {args.world}{f' with {rules_with(args.tax)[1]}' if args.tax else ''}: diaries"
    page = [title, "", "Cast: " + ", ".join(f"{role} is {name}" if role != name.lower() else name for role, name in who.items()) + ".",
            f"Model seed {args.seed}, temperature {args.temperature}, best of {args.tries}. *Plain* is the same model with no character."
            + (" They are told their own numbers." if args.numbers else " They know only what they have noticed.")]
    writer = None if args.facts else Writer(args)
    records, written, kept, thrown = [], {}, 0, {}
    print("\n".join(page))
    for day in days:
        page += ["", f"## Day {day}"]
        print(f"\n## Day {day}")
        for n, (voice, whose) in enumerate(parts):
            life = lives.get(cast[whose], {})
            if day not in life or life[day][0].died:
                continue                        # not born yet, or gone. The dead don't keep diaries
            day_facts = (facts if args.numbers else senses)(life, day, lives)
            if n == 0 or parts[n - 1][1] != whose:
                page += ["", f"**{who[whose]}** ({whose}). *{day_facts}*", ""]
                print(f"\n{who[whose]} ({whose}): {day_facts}")
            if not writer:
                continue
            choice = life[day][0].choice
            toss = bool(choice and choice["toss"]) and not args.numbers       # the numbers version isn't told about choices
            text, rows = writer.write(("numbers/" if args.numbers else "") + voice, day_facts, args.seed * 1000 + day, written.setdefault((voice, whose), []), toss)
            if text:
                written[voice, whose].append(text)
                kept += 1
            for r in rows:
                if r["problem"]:
                    why = r["problem"].split(":")[0]
                    thrown[why] = thrown.get(why, 0) + 1
            label = f"{voice}'s voice" if voice != "plain" else "plain"
            page.append(f"- {label}: {text or '(nothing usable)'}")
            print(f"  {label}: {text or '(nothing usable)'}", flush=True)
            records.append({"world": args.world, "day": day, "creature": cast[whose], "whose_day": whose, "voice": voice, "numbers": args.numbers,
                            "seed": args.seed, "toss": toss, "facts": day_facts, "text": text, "versions": rows})
    if not writer:
        return
    checked = (f"Checked: {len(records)} diaries asked for, {kept} written, {sum(thrown.values())} of {len(records) * args.tries} "
               f"versions thrown out ({', '.join(f'{k} {v}' for k, v in sorted(thrown.items(), key=lambda t: -t[1])) or 'none'}). "
               "Every number and name kept is in the facts, and so are the claims in CLAIMS. Nothing else was checked.")
    page += ["", checked]
    print("\n" + checked)
    folder, n = HERE / "diaries", 1
    folder.mkdir(exist_ok=True)
    while (folder / f"world{args.world}_{n}.md").exists():
        n += 1
    (folder / f"world{args.world}_{n}.md").write_text("\n".join(page) + "\n", "utf-8")
    with open(folder / f"world{args.world}_{n}.jsonl", "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"saved to diaries/world{args.world}_{n}.md and .jsonl")


if __name__ == "__main__":
    main()
