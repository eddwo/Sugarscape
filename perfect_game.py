"""Play the island as well as I can find, changing the rules between days, knowing the future.

    python perfect_game.py             World 26
    python perfect_game.py 5           another world
    python perfect_game.py 26 --life 10     a life is worth 10 sugar (default 1000: lives first)
    python perfect_game.py 26 --width 100   search harder, and slower
    python perfect_game.py 26 --from w26_nobody_starves.json    start from a schedule already found

Put it beside world.py and experiments.py. How it works:
1. Search. Each night it copies the most promising islands, tries small rule changes on each copy, lives one more
   day, and keeps the best. It is a search, not a proof: a better game may exist.
2. Prune. It undoes each rule change in turn and leaves out any that made no difference, or made things worse.
3. Play. It starts a fresh world, prints each change as it is made, and saves the game as perfect_game_<world>.json.
world.py isn't altered, and its daily checks run throughout. No rule here is new.
"""
import argparse
import copy
import json
import random
import time

from experiments import ISLAND
from world import Config, Random, World

BASE = {**ISLAND, "lookout_days": 40}
CHOICES = {
    "tax_rate": [0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1], "tax_threshold": [5, 8, 10, 12, 15, 20, 25, 30, 40, 60],
    "tax_needy": [4, 5, 6, 8, 10, 12, 15, 20], "estate": ["child", "young"], "ban_sight": [False, True],
    "max_stay": [1, 2, 3, 99], "box_six": [False, True], "talk": ["off", "announce", "one", "struggling"],
    "heed": ["always", "afford", "content", "both"], "lookout_days": [20, 40, 80, 1000]}
IN_ORDER = {"tax_rate", "tax_threshold", "tax_needy", "max_stay", "lookout_days"}      # these move a notch at a time
FIRST = dict(tax_rate=1, tax_threshold=5, tax_needy=10, estate="young", ban_sight=False, max_stay=99, box_six=False,
             talk="announce", heed="always", lookout_days=40)
ALWAYS = dict(tax=True, share=True)      # switched on, but a rate of 0 or a max_stay of 99 makes them do nothing


def new_world(seed):
    return World(Config(**{**BASE, **ALWAYS, **FIRST}), seed)


def live_a_day(w, rules):
    for name, value in rules.items():
        setattr(w.config, name, value)
    w.step()


def twin(w):
    """A copy that can live a different tomorrow."""
    t = copy.copy(w)
    t.config = copy.copy(w.config)
    for name in ("setup", "daily", "births", "voices"):
        r = Random(0)
        r.state = getattr(w, name).state
        setattr(t, name, r)
    t.sugar, t.graves, t.deaths, t.at = list(w.sugar), dict(w.graves), dict(w.deaths), [None] * len(w.at)
    t.creatures = [copy.copy(c) for c in w.creatures]
    for c in t.creatures:
        t.at[c.square] = c
    return t


def tweak(rules, rng):
    new = dict(rules)
    for _ in range(1 + (rng.random() < 0.35)):
        name = rng.choice(list(CHOICES))
        options = CHOICES[name]
        if name in IN_ORDER:
            i = options.index(new[name]) + rng.choice([-1, 1])
            new[name] = options[max(0, min(len(options) - 1, i))]
        else:
            new[name] = rng.choice(options)
    return new


def held(w):
    return sum(c.sugar for c in w.creatures)


def search(seed, days, width, tries, life):
    rng = random.Random(seed)
    best = [(new_world(seed), FIRST, None)]                     # an island, today's rules, and how it got here
    for day in range(1, days + 1):
        found = {}
        for w, rules, past in best:
            for k in range(tries if day > 1 else width):
                r = rules if k == 0 else tweak(rules, rng)
                t = twin(w)
                live_a_day(t, r)
                left = [c.days_left() for c in t.creatures]
                danger = sum(1 if d <= 1 else 0.3 if d < 2 else 0 for d in left) if day < days else 0
                score = held(t) - life * t.starved - min(life, 60) * 0.3 * danger
                key = tuple(c.square for c in t.creatures)      # same places: keep only the better of the two
                if key not in found or score > found[key][0]:
                    found[key] = (score, t, r, (past, r))
        best = [f[1:] for f in sorted(found.values(), key=lambda f: -f[0])[:width]]
        if day % 20 == 0:
            print(f"  searched to day {day}: best so far {best[0][0].starved} starved, {held(best[0][0]):.0f} sugar", flush=True)
    plan, past = [], best[0][2]
    while past:
        past, r = past
        plan.append(r)
    return plan[::-1]


def result(seed, plan):
    w = new_world(seed)
    for rules in plan:
        live_a_day(w, rules)
    return w.starved, held(w)


def changes(plan):
    return [(d, name) for d in range(1, len(plan)) for name in CHOICES if plan[d][name] != plan[d - 1][name]]


def prune(seed, plan, life):
    def worth(p):
        starved, sugar = result(seed, p)
        return sugar - life * starved

    value = worth(plan)
    for d, name in reversed(changes(plan)):
        if plan[d][name] == plan[d - 1][name]:
            continue
        trial, was, i = [dict(r) for r in plan], plan[d][name], d
        while i < len(plan) and plan[i][name] == was:            # carry on with the old value until the next change
            trial[i][name] = plan[d - 1][name]
            i += 1
        v = worth(trial)
        if v >= value - 1e-6:
            plan, value = trial, v
    return plan


def play(seed, plan):
    w = new_world(seed)
    print(f"\nWorld {seed}. Day 1 rules: " + ", ".join(f"{k}={plan[0][k]}" for k in CHOICES))
    for d, rules in enumerate(plan):
        if d:
            turned = [f"{k} {plan[d - 1][k]} -> {rules[k]}" for k in CHOICES if rules[k] != plan[d - 1][k]]
            if turned:
                print(f"  before day {d + 1:3} ({w.starved} starved, {held(w):5.0f} sugar):  " + ", ".join(turned))
        live_a_day(w, rules)
    print(f"Day {w.day}: {w.starved} starved, {held(w):.0f} sugar held, {len(changes(plan))} rule changes.\nChecked: {w.report()}.")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("world", type=int, nargs="?", default=26)
    a.add_argument("--life", type=float, default=1000)
    a.add_argument("--width", type=int, default=30)
    a.add_argument("--tries", type=int, default=5)
    a.add_argument("--days", type=int, default=100)
    a.add_argument("--from", dest="file")
    a = a.parse_args()
    began = time.time()
    if a.file:
        with open(a.file) as f:
            plan = [{k: r[k] for k in CHOICES} for r in json.load(f)]
    else:
        plan = search(a.world, a.days, a.width, a.tries, a.life)
    before = len(changes(plan))
    plan = prune(a.world, plan, a.life)
    print(f"Pruned {before} rule changes to {len(changes(plan))}. Took {time.time() - began:.0f} seconds.")
    play(a.world, plan)
    with open(f"perfect_game_{a.world}.json", "w") as f:
        json.dump(plan, f)
