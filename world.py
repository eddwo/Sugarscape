"""The rules of the world. No graphics, no language model, nothing to install.

This file is the one that counts. world.js is its twin, for the browser, and
test_match.py checks that both give exactly the same world, day by day. So if you
change a rule here, change it there too, and keep random choices in the same order.

    from world import World, Config
    w = World(Config(tax=True), seed=26)
    for _ in range(100):
        day = w.step()          # a record of everything that happened that day
    print(w.report())           # what was checked
"""
from dataclasses import dataclass

DIRS = [(0, -1), (0, 1), (1, 0), (-1, 0)]     # north, south, east, west
HILLS = [(29, 9), (10, 30)]                   # north-east and south-west
BANDS = [3.6, 7.2, 11.2, 15.2]                # radius of the ground holding 4, 3, 2 and 1 sugar


@dataclass
class Config:
    # the world
    size: int = 40
    population: int = 140           # every death is replaced, so this stays constant
    wild: int = 0                   # scatters spots of 1 or 2 sugar so no square is more than this many steps from some. 0: none
    regrow: int = 1                 # sugar grown back per square per day
    start_sugar: int = 15
    start_age: int = 20             # the first generation starts at a random age from 0 to this
    # Vera and Pim
    vera_vision: int = 6
    vera_metabolism: int = 1
    pim_vision: int = 1
    pim_metabolism: int = 4
    # seeing and moving
    view: str = "cross"             # "cross" (straight lines north, south, east and west) or "circle" (all round)
    movement: str = "walk"          # "walk" (one square a day) or "jump" (straight there)
    jump_cost: float = 1            # sugar per square beyond the first, when jumping
    # newcomers
    birthplace: str = "near"        # "near" (within 3 squares of whoever died) or "anywhere"
    estate: str = "child"           # who gets a dead creature's sugar: "child", "young" (all aged 10 or less) or "lost"
    graves_block_births: bool = False
    grave_days: int = 25            # how long a gravestone stands (Vera's and Pim's stay for good)
    # the Committee's rules
    tax: bool = False
    tax_rate: float = 0.10          # taken each day from anything above the threshold
    tax_threshold: float = 25
    tax_needy: float = 15           # shared among everyone with less than this
    share: bool = False
    max_stay: int = 2
    share_by: str = "square"        # "square": step off that square. "hill": the first version, which marches you off the hill
    ban_sight: bool = False
    box_six: bool = False
    # talking: once a day, after moving and eating, each creature can pass on a tip about sugar it can see
    talk: str = "off"               # "off", "announce" (to all in earshot), "one" (anyone near), "poorer" (one much poorer)
                                    # or "struggling" (whoever near looks to have the fewest days left)
    notice: str = "earshot"         # who a teller can reach: "earshot" (anyone close) or "sight" (anyone it can see)
    earshot: int = 3                # how many squares a voice carries, counted in steps
    poorer_than: float = 0.5        # "much poorer" means having less than this share of the teller's sugar
    fine_from: float = 10           # "struggling" only: with this many days left or more, a creature just looks fine
    fitted: bool = True             # the teller allows for the listener's eyes and appetite, instead of assuming its own
    heed: str = "always"            # when a listener follows a tip that promises more than it can see: "always",
                                    # "afford" (its sugar would last the walk), "content" (only if what it can see
                                    # won't cover what it burns) or "both"
    # memory: what each creature has noticed for itself. It's never told where it is, or anyone's eyesight or appetite
    memory: bool = False            # keep notes on its own last steps and on everyone it has seen. Changes nothing by itself
    thanks: bool = False            # a listener says so if it can already see the sugar, and the teller remembers (keeps notes too)
    # lookouts: a rich, far-sighted creature that reads of starvation in the paper goes to watch over the bare land
    lookouts: bool = False
    lookout_top: float = 0.10       # it must be among this share of the richest
    lookout_sight: int = 4          # and see at least this far
    lookout_calm: int = 5           # it goes home after this many days with nobody starving, or if no longer in the richer half
    lookout_days: float = 0         # if set, forget rank: it goes with this many days of sugar in hand, and home at under half that
    lookout_home: float = 0         # goes home with fewer days in hand than this, instead of half. 0: half
    lookout_gives: bool = False     # each day on watch it gives a box of six to whoever it can see with the fewest days left


CHOICES = {"view": ("cross", "circle"), "notice": ("earshot", "sight"), "movement": ("walk", "jump"), "birthplace": ("near", "anywhere"),
           "estate": ("child", "young", "lost"), "share_by": ("square", "hill"),
           "talk": ("off", "announce", "one", "poorer", "struggling"),
           "heed": ("always", "afford", "content", "both")}


STEPS_KEPT = 20                     # how many of its own days' moves a creature remembers


class Random:
    """A small random number generator (mulberry32), simple enough to write identically in JavaScript."""

    def __init__(self, seed):
        self.state = seed & 0xFFFFFFFF

    def next(self):                                   # a number from 0 up to, but not including, 1
        self.state = a = (self.state + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (1 | a)) & 0xFFFFFFFF
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF) ^ t
        return (t ^ (t >> 14)) / 4294967296

    def whole(self, low, high):                       # a whole number, both ends included
        return low + int(self.next() * (high - low + 1))

    def pick(self, items):
        return items[int(self.next() * len(items))]

    def shuffle(self, items):
        for i in range(len(items) - 1, 0, -1):
            j = self.whole(0, i)
            items[i], items[j] = items[j], items[i]


class Creature:
    def __init__(self, id, square, vision, metabolism, sugar, age, max_age, name=""):
        self.id = id
        self.square = square        # squares are numbered along each row: y * size + x
        self.vision = vision
        self.metabolism = metabolism
        self.sugar = sugar
        self.age = age
        self.max_age = max_age
        self.name = name
        self.inherited = 0          # how much of its first sugar came from whoever it replaced
        self.stay = 0               # days in a row on rich ground (see share_by)
        self.tip = None             # remembered advice: (steps east, steps south, sugar promised), from where it stands

        self.path = []              # its last moves, newest last: (steps east, steps south), (0, 0) for a day it stayed put
        self.notes = {}             # what it knows of others it has come across, by id: see World.note

        self.watch = None           # a lookout's purpose: (step east, step south, day it set out)

    def days_left(self):            # how long its sugar would last if it found no more
        return self.sugar / self.metabolism


class Event:
    """One creature's day."""

    def __init__(self, creature, had):
        self.creature = creature
        self.start = creature.square
        self.end = creature.square
        self.target = creature.square     # the square it was heading for
        self.seen = 0                     # the most sugar it could see on any square, its own included
        self.had = had
        self.travel = 0                   # sugar spent on a long jump
        self.ate = 0
        self.gave = 0                     # box of six
        self.helped = None                # id of the creature it gave to
        self.got = 0                      # from the box of six, a shared-out estate or the tax
        self.taxed = 0
        self.burned = 0
        self.met = []                     # ids of its neighbours, once it had moved
        self.told = []                    # ids of those it gave a tip to
        self.heard = None                 # None: talking is off. []: nobody spoke to it. Otherwise one entry for each tip
        self.mind = None                  # the tip it had in mind when it chose where to go, from where it started
        self.followed = False             # did it walk today because of a tip?
        self.watching = False             # was it a lookout today?
        self.now = had
        self.died = ""                    # "", "starved" or "old age"


class World:
    def __init__(self, config=None, seed=0):
        self.config = config = config or Config()
        for setting, allowed in CHOICES.items():
            if getattr(config, setting) not in allowed:
                raise ValueError(f"{setting} must be one of {', '.join(allowed)}")
        self.seed = seed
        # separate streams, so a rule that changes one doesn't reshuffle the others
        self.setup, self.daily, self.births = (Random(seed * 3 + n) for n in range(3))
        self.voices = Random(seed + 2000000000)
        self.views = {}                                # worked out once for each strength of eyesight
        self.day = 0
        self.next_id = 1
        self.starved = self.old_age = 0
        self.deaths = {}                               # name -> (day, cause)
        n = config.size
        self.land = [self.level(i % n, i // n) for i in range(n * n)]      # the hills
        self.cap = list(self.land)                     # the most sugar each square can hold
        if config.wild:
            self.scatter(Random(seed + 3000000000))
        self.sugar = list(self.cap)
        self.at = [None] * (n * n)                     # who is on each square
        self.creatures = []                            # everyone alive, oldest arrival first
        self.graves = {}                               # square -> {square, id, name, day}

        middling = [i for i in range(n * n) if 1 <= self.land[i] <= 2]
        for name, vision, metabolism in [("Vera", config.vera_vision, config.vera_metabolism),
                                         ("Pim", config.pim_vision, config.pim_metabolism)]:
            square = self.setup.pick([i for i in middling if self.at[i] is None])
            self.add(square, vision, metabolism, config.start_sugar, 0, 100, name)
        while len(self.creatures) < config.population:
            square = self.setup.pick([i for i in range(n * n) if self.at[i] is None])
            age = self.setup.whole(0, config.start_age)
            self.stranger(self.setup, square, config.start_sugar, age)
        self.quiet = -1                                # days since anyone starved; printing the first paper makes it 0
        self.paper = self.print_paper(0)

    @staticmethod
    def level(x, y):
        nearest = min((x - hx) ** 2 + (y - hy) ** 2 for hx, hy in HILLS)
        return sum(nearest <= r * r for r in BANDS)

    def scatter(self, random):
        """Go over the bare squares in random order, planting wherever there's no sugar close enough yet."""
        n, reach = self.config.size, self.config.wild
        around = [(dx, dy) for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1) if abs(dx) + abs(dy) <= reach]
        bare = [i for i in range(n * n) if self.land[i] == 0]
        random.shuffle(bare)
        for i in bare:
            x, y = i % n, i // n
            if not any(0 <= x + dx < n and 0 <= y + dy < n and self.cap[(y + dy) * n + x + dx] for dx, dy in around):
                self.cap[i] = random.whole(1, 2)

    def add(self, square, vision, metabolism, sugar, age, max_age, name=""):
        c = Creature(self.next_id, square, vision, metabolism, sugar, age, max_age, name)
        c.stay = 1 if self.cap[square] >= 3 else 0
        self.next_id += 1
        self.at[square] = c
        self.creatures.append(c)
        return c

    def stranger(self, random, square, sugar, age):
        vision = random.whole(1, 6)
        metabolism = random.whole(1, 4)
        return self.add(square, vision, metabolism, sugar, age, random.whole(60, 100))

    # ---- choosing where to go
    def choose(self, c):
        """Head for the most sugar in sight, then the nearest, then at random.
        A tip wins if it promises more than anything in sight.
        Returns (where it ends up today, what it was heading for, travel cost, most sugar seen, following a tip?)."""
        config, n, here = self.config, self.config.size, c.square
        x, y = here % n, here // n
        vision = 1 if config.ban_sight else c.vision
        moved_on = config.share and self.cap[here] >= 3 and c.stay >= config.max_stay

        avoid_rich = moved_on and config.share_by == "hill"

        seen = self.sugar[here]
        best_value, best_far, ties = -1, 0, []
        if not moved_on:
            best_value, ties = self.sugar[here], [(here, here, 0)]
        for dx, dy, far in self.view(vision):
            tx, ty = x + dx, y + dy
            if not (0 <= tx < n and 0 <= ty < n):
                continue
            target = ty * n + tx
            seen = max(seen, self.sugar[target])
            if self.at[target] is not None or (avoid_rich and self.cap[target] >= 3):
                continue
            cost = 0 if config.movement == "walk" else config.jump_cost * (far - 1)
            if cost and cost >= c.sugar:
                continue                               # can't afford the trip
            value = self.sugar[target] - cost
            if ties and (value < best_value or (value == best_value and far > best_far)):
                continue
            end = target
            if config.movement == "walk":
                end = self.step_towards(here, dx, dy, False)
                if end is None:
                    continue                           # someone is in the way
            if value > best_value or far < best_far or not ties:
                best_value, best_far, ties = value, far, []
            ties.append((end, target, cost))
        if c.tip:
            east, south, promised = c.tip
            if self.in_sight(east, south, vision):
                c.tip = None                           # from here it can see for itself
            elif promised > best_value and self.worth_it(c, east, south, best_value):
                step = self.step_towards(here, east, south, avoid_rich)
                if step is not None:
                    return step, here + south * n + east, 0, seen, True
        if not ties:                                   # told to move on, with nowhere allowed in sight
            free = [i for i in self.neighbours(here) if self.at[i] is None]
            ties = [(i, i, 0) for i in free] or [(here, here, 0)]
        end, target, cost = ties[0] if len(ties) == 1 else self.daily.pick(ties)
        return end, target, cost, seen, False

    def view(self, vision):
        """The squares a creature can see, as (east, south, steps away)."""
        if vision not in self.views:
            if self.config.view == "cross":
                squares = [(dx * far, dy * far) for dx, dy in DIRS for far in range(1, vision + 1)]
            else:
                squares = [(dx, dy) for dy in range(-vision, vision + 1) for dx in range(-vision, vision + 1)
                           if 0 < dx * dx + dy * dy <= vision * vision]
            self.views[vision] = [(dx, dy, abs(dx) + abs(dy)) for dx, dy in squares]
        return self.views[vision]

    def in_sight(self, east, south, vision):
        if self.config.view == "cross":
            return (east == 0 or south == 0) and abs(east) + abs(south) <= vision
        return east * east + south * south <= vision * vision

    def step_towards(self, here, east, south, avoid_rich):
        """The next square on the way there: the longer way first, or the other if someone is in the way."""
        ways = [here + (1 if east > 0 else -1)] if east else []
        if south:
            ways.insert(0 if abs(south) > abs(east) else 1, here + (self.config.size if south > 0 else -self.config.size))
        for step in ways:
            if self.at[step] is None and not (avoid_rich and self.cap[step] >= 3):
                return step
        return None

    def neighbours(self, square):
        n = self.config.size
        x, y = square % n, square // n
        return [(y + dy) * n + x + dx for dx, dy in DIRS if 0 <= x + dx < n and 0 <= y + dy < n]

    # ---- the newspaper, and what it makes some creatures do
    def print_paper(self, starved):
        """What everyone can read in the morning: yesterday's deaths, and how wealth was spread."""
        self.quiet = 0 if starved else self.quiet + 1
        return {"day": self.day, "starved": starved, "quiet": self.quiet, "wealth": sorted(c.sugar for c in self.creatures)}

    def place(self, c):
        """The share of creatures poorer than this one, as it can work out from the paper."""
        wealth = self.paper["wealth"]
        return sum(s < c.sugar for s in wealth) / len(wealth)

    def make_up_mind(self, c):
        """Become a lookout, carry on being one, or go home?"""
        config, place = self.config, self.place(c)
        rich, poor = place >= 1 - config.lookout_top, place < 0.5
        if config.lookout_days:
            rich, poor = c.days_left() >= config.lookout_days, c.days_left() < (config.lookout_home or config.lookout_days / 2)
        if c.watch:
            if self.paper["quiet"] >= config.lookout_calm or poor:
                c.watch = None
        elif self.paper["starved"] and rich and c.vision >= config.lookout_sight:
            c.watch = (*self.voices.pick(DIRS), self.day)

    def patrol(self, c):
        """Walk one way until the land ahead is bare, then stand there. At the sea, try another way."""
        n, here = self.config.size, c.square
        dx, dy, since = c.watch
        x, y = here % n + dx, here // n + dy
        if not (0 <= x < n and 0 <= y < n):
            c.watch = (*self.voices.pick([d for d in DIRS if d != (dx, dy)]), since)
            return here
        ahead = y * n + x
        return here if self.land[ahead] == 0 or self.at[ahead] is not None else ahead

    def give(self, c, friend, events):
        """A box of six, though the giver always keeps 20."""
        e = events[c.id]
        e.gave, e.helped = min(6, c.sugar - 20), friend.id
        c.sugar -= e.gave
        friend.sugar += e.gave
        events[friend.id].got += e.gave

    # ---- memory
    def note(self, c, o):
        """What c remembers of o. A blank page if they're new to each other."""
        if o.id not in c.notes:
            c.notes[o.id] = {"days": 0,          # days c has had it in sight
                             "struggling": 0,    # and how many of those it looked close to running out
                             "sees": 1,          # it can see at least this far, going by what it has said
                             "most": None,       # and no further than this. None: no idea
                             "last": c.age}      # how old c was when it last came across it
        return c.notes[o.id]

    def look_round(self, c):
        """Once a day, after moving: note who is in sight and how they look."""
        n, vision = self.config.size, 1 if self.config.ban_sight else c.vision
        for o in self.creatures:
            if o is not c and self.at[o.square] is o and self.in_sight(o.square % n - c.square % n, o.square // n - c.square // n, vision):
                page = self.note(c, o)
                page["days"] += 1
                page["struggling"] += o.days_left() < self.config.fine_from
                page["last"] = c.age

    def sight_needed(self, east, south):
        """How far you must be able to see to see a square this many steps away. None: no eyesight would do."""
        if self.config.view == "cross" and east and south:
            return None
        needed = 1
        while not self.in_sight(east, south, needed):
            needed += 1
        return needed

    def learn(self, c, o, goal, can_see):
        """c told o about a square, and o either said it could see it already or didn't. Both learn a little about the other's eyes."""
        n = self.config.size
        told, heard = self.note(c, o), self.note(o, c)
        told["last"], heard["last"] = c.age, o.age
        needed = self.sight_needed(goal[0] - c.square % n, goal[1] - c.square // n)
        heard["sees"] = max(heard["sees"], needed)               # c must be able to see what it's talking about
        needed = self.sight_needed(goal[0] - o.square % n, goal[1] - o.square // n)
        if self.config.thanks and needed:
            if can_see:
                told["sees"] = max(told["sees"], needed)
            else:
                told["most"] = needed - 1 if told["most"] is None else min(told["most"], needed - 1)

    # ---- talking
    def worth_it(self, c, east, south, in_view):
        """Does this creature think a tip is worth following? If not, it still remembers it."""
        heed = self.config.heed
        if heed in ("afford", "both") and c.sugar <= c.metabolism * (abs(east) + abs(south)):
            return False                               # it would starve on the way, if it found nothing to eat
        if heed in ("content", "both") and in_view >= c.metabolism:
            return False                               # it can live on what it sees already
        return True

    def speak(self, c, events):
        """Pass on a tip about sugar this creature can see."""
        config, n = self.config, self.config.size
        x, y = c.square % n, c.square // n
        vision = 1 if config.ban_sight else c.vision

        def reaches(east, south):
            return self.in_sight(east, south, vision) if config.notice == "sight" else abs(east) + abs(south) <= config.earshot

        near = [o for o in self.creatures if o is not c and self.at[o.square] is o
                and reaches(o.square % n - x, o.square // n - y)
                and (config.talk != "poorer" or o.sugar < c.sugar * config.poorer_than)]
        if config.talk == "struggling":                # all it can tell about the others is how many days they have left,
            near = [o for o in near if o.days_left() < config.fine_from]       # and not even that if they look fine
            fewest = min((o.days_left() for o in near), default=0)
            near = [o for o in near if o.days_left() == fewest]
        if not near:
            return
        known = []                                     # squares it can see with sugar on and nobody there
        for dx, dy, _ in self.view(vision):
            tx, ty = x + dx, y + dy
            if 0 <= tx < n and 0 <= ty < n and self.sugar[ty * n + tx] > 0 and self.at[ty * n + tx] is None:
                known.append((tx, ty))
        if config.talk == "announce":
            listeners, goal = near, self.best_for(c, vision, self.config.size * 2, known, False)
        else:
            o = near[0] if len(near) == 1 else self.voices.pick(near)
            if config.talk == "struggling":            # everyone can see one square, so it assumes no more than that
                eyes, lasts = 1, o.days_left()
            elif config.fitted:
                eyes, lasts = o.vision, o.days_left()
            else:
                eyes, lasts = c.vision, o.sugar / c.metabolism
            if config.thanks and o.id in c.notes:      # it goes by what o has said before
                page = c.notes[o.id]
                eyes = max(eyes, page["sees"])
                if page["most"] is not None:
                    eyes = min(eyes, page["most"])
            listeners, goal = [o], self.best_for(o, 1 if config.ban_sight else eyes, lasts, known, True)
        if goal is None:
            return
        sugar = self.sugar[goal[1] * n + goal[0]]
        for o in listeners:
            tip = (goal[0] - o.square % n, goal[1] - o.square // n, sugar)
            kept = o.tip is None or sugar >= o.tip[2]
            if kept:
                o.tip = tip
            events[c.id].told.append(o.id)
            can_see = self.in_sight(tip[0], tip[1], 1 if config.ban_sight else o.vision)
            if config.memory or config.thanks:
                self.learn(c, o, goal, can_see)
            events[o.id].heard.append({"who": c.id, "goal": goal[1] * n + goal[0], "east": tip[0], "south": tip[1], "sugar": sugar, "kept": kept,
                                       "thanks": config.thanks and can_see})      # did it say "I can see it, thank you"?

    def best_for(self, o, eyes, lasts, known, only_news):
        """The richest of these squares that o could reach in the days it lasts, then the nearest, then at random.
        If they're all too far, the nearest. only_news leaves out squares o should be able to see already."""
        n = self.config.size
        best, ties = None, []
        for x, y in known:
            east, south = x - o.square % n, y - o.square // n
            if only_news and self.in_sight(east, south, eyes):
                continue
            far = abs(east) + abs(south)
            reachable = far < lasts
            score = (1 if reachable else 0, self.sugar[y * n + x] if reachable else 0, -far)
            if best is None or score > best:
                best, ties = score, []
            if score == best:
                ties.append((x, y))
        return None if not ties else ties[0] if len(ties) == 1 else self.voices.pick(ties)

    # ---- one day
    def step(self):
        config, n = self.config, self.config.size
        before = self.total()
        morning, graves = list(self.sugar), list(self.graves.values())
        self.day += 1
        burned = lost = grown = brought = 0
        events, dead = {}, []

        order = list(self.creatures)
        self.daily.shuffle(order)
        for c in order:
            events[c.id] = Event(c, c.sugar)
            if config.talk != "off":
                events[c.id].heard = []
        for c in order:
            e = events[c.id]
            # move
            if config.lookouts:
                self.make_up_mind(c)
            if c.watch:
                e.watching = True
                e.end = e.target = self.patrol(c)
                e.seen = self.sugar[e.end]
            else:
                e.mind = c.tip
                e.end, e.target, e.travel, e.seen, e.followed = self.choose(c)
            same = e.end == c.square
            if c.tip:                                  # count off the steps
                c.tip = (c.tip[0] - (e.end % n - c.square % n), c.tip[1] - (e.end // n - c.square // n), c.tip[2])
            if config.memory or config.thanks:
                c.path = [*c.path, (e.end % n - c.square % n, e.end // n - c.square // n)][-STEPS_KEPT:]
            self.at[c.square] = None
            self.at[e.end] = c
            c.square = e.end
            if self.cap[c.square] < 3:
                c.stay = 0
            elif same or config.share_by == "hill":
                c.stay += 1
            else:
                c.stay = 1
            around = [self.at[i] for i in self.neighbours(c.square) if self.at[i] is not None]
            e.met = [o.id for o in around]
            # eat
            e.ate = self.sugar[c.square]
            self.sugar[c.square] = 0
            c.sugar += e.ate - e.travel
            burned += e.travel
            # box of six: someone comfortable quietly gives to the hungriest creature nearby
            if c.watch and config.lookout_gives and c.sugar >= 30:
                vision = 1 if config.ban_sight else c.vision
                needy = [o for o in self.creatures if o is not c and self.at[o.square] is o and o.days_left() < config.fine_from
                         and self.in_sight(o.square % n - c.square % n, o.square // n - c.square // n, vision)]
                if needy:
                    self.give(c, min(needy, key=lambda o: o.days_left()), events)
            elif config.box_six and c.sugar >= 30:
                needy = [o for o in self.creatures if o is not c and self.at[o.square] is o and o.sugar <= 8
                         and abs(o.square % n - c.square % n) + abs(o.square // n - c.square // n) <= 3]
                if needy:
                    self.give(c, min(needy, key=lambda o: o.sugar), events)
            if config.memory or config.thanks:
                self.look_round(c)
            if config.talk != "off":
                self.speak(c, events)
            # burn
            e.burned = min(c.metabolism, c.sugar)
            c.sugar -= e.burned
            burned += e.burned
            c.age += 1
            if c.sugar <= 0 or c.age >= c.max_age:
                e.died = "starved" if c.sugar <= 0 else "old age"
                if e.died == "starved":
                    self.starved += 1
                else:
                    self.old_age += 1
                if c.name:
                    self.deaths[c.name] = (self.day, e.died)
                self.at[c.square] = None
                dead.append(c)
        sugar_eaten = list(self.sugar)
        if dead:
            gone = {c.id for c in dead}
            self.creatures = [c for c in self.creatures if c.id not in gone]

        # gravestones: the newest replaces an older one, but never Vera's or Pim's
        for c in dead:
            old = self.graves.get(c.square)
            if c.name or old is None or not old["name"]:
                self.graves[c.square] = {"square": c.square, "id": c.id, "name": c.name, "day": self.day}
        self.graves = {i: g for i, g in self.graves.items() if g["name"] or self.day - g["day"] < config.grave_days}

        # newcomers
        pool, born = 0, []
        for parent in dead:
            sugar, inherited = self.births.whole(5, 15), 0
            if config.estate == "young":
                pool += parent.sugar
            elif config.estate == "child" and parent.sugar >= sugar:
                sugar = inherited = parent.sugar
            else:
                lost += parent.sugar
            baby = self.stranger(self.births, self.birth_square(parent), sugar, 0)
            baby.inherited = inherited
            brought += sugar - inherited
            born.append(baby.id)
        if pool > 0:
            self.split(pool, [c for c in self.creatures if c.age <= 10], 0.20, events)

        if config.tax:
            pool = 0
            for c in self.creatures:
                if c.sugar > config.tax_threshold:
                    levy = (c.sugar - config.tax_threshold) * config.tax_rate
                    c.sugar -= levy
                    pool += levy
                    if c.id in events:
                        events[c.id].taxed = levy
            if pool > 0:
                self.split(pool, [c for c in self.creatures if c.sugar < config.tax_needy], 0.25, events)

        for i in range(n * n):
            more = min(config.regrow, self.cap[i] - self.sugar[i])
            self.sugar[i] += more
            grown += more

        for e in events.values():
            e.now = e.creature.sugar
        self.check(before + grown + brought - burned - lost)
        self.paper = self.print_paper(sum(e.died == "starved" for e in events.values()))
        return {"day": self.day, "paper": self.paper, "events": list(events.values()), "born": born, "graves": graves,
                "sugar_morning": morning, "sugar_eaten": sugar_eaten, "sugar_night": list(self.sugar)}

    def birth_square(self, parent):
        n = self.config.size

        def free(i):
            return self.at[i] is None and not (self.config.graves_block_births and i in self.graves)

        if self.config.birthplace == "near":
            x, y = parent.square % n, parent.square // n
            near = [j * n + i for j in range(max(0, y - 3), min(n, y + 4)) for i in range(max(0, x - 3), min(n, x + 4))
                    if free(j * n + i)]
            if near:
                return self.births.pick(near)
        return self.births.pick([i for i in range(n * n) if free(i)])

    def split(self, pool, people, fallback, events):
        if not people:                                 # nobody qualifies, so the poorest few get it
            poorest = sorted(self.creatures, key=lambda c: c.sugar)
            people = poorest[:max(1, int(len(poorest) * fallback))]
        each = pool / len(people)
        for c in people:
            c.sugar += each
            if c.id in events:
                events[c.id].got += each

    # ---- checks and measurements
    def total(self):
        t = 0
        for s in self.sugar:
            t += s
        for c in self.creatures:
            t += c.sugar
        return t

    def check(self, expected):
        """Run every day. Stops with the seed, the day and the creature if anything is wrong."""
        where = f"World {self.seed}, day {self.day}: "
        squares = {}
        for c in self.creatures:
            if c.square in squares:
                raise AssertionError(f"{where}creatures {squares[c.square]} and {c.id} share square {c.square}")
            squares[c.square] = c.id
            if self.at[c.square] is not c:
                raise AssertionError(f"{where}creature {c.id} isn't where the map says")
            if c.sugar <= 0:
                raise AssertionError(f"{where}creature {c.id} is alive with {c.sugar} sugar")
        if len(self.creatures) != self.config.population:
            raise AssertionError(f"{where}{len(self.creatures)} creatures, not {self.config.population}")
        for i, s in enumerate(self.sugar):
            if not 0 <= s <= self.cap[i]:
                raise AssertionError(f"{where}square {i} holds {s}, but its cap is {self.cap[i]}")
        if abs(self.total() - expected) > 1e-6:
            raise AssertionError(f"{where}there is {self.total()} sugar, but there should be {expected}")

    def report(self):
        return (f"World {self.seed}, days 1-{self.day}: {self.config.population} creatures, no shared squares, "
                "no square over its cap, nobody alive without sugar, no sugar from nowhere")

    def gini(self):
        """0 when everyone has the same, close to 1 when one creature has everything."""
        v = sorted(c.sugar for c in self.creatures)
        n = len(v)
        top = total = 0
        for i, s in enumerate(v):  # plain adding, like world.js: Python 3.12's sum() rounds differently
            top += (2 * (i + 1) - n - 1) * s
            total += s
        return top / (n * total)
