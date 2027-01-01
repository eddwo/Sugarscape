"""The best plans found for the island, 30 December 2026. Put this beside world.py and experiments.py.

    python island_strategy.py          World 26 under each plan
    python island_strategy.py 150      averages over worlds 0 to 149

No rule here is new to world.py: the plans only turn settings that are already there, some of them partway through.
Every world still goes through world.py's own daily checks.
"""
import json
import sys
from pathlib import Path

from experiments import ISLAND
from world import Config, World


def plan(first_day, look_up, rate, threshold, needy):
    """Week one: see far and tell everyone. After that: see one square, except every look_up-th day."""
    def rules(day):
        settled = day >= first_day
        return dict(tax=True, tax_rate=rate, tax_threshold=threshold, tax_needy=needy, estate="young",
                    ban_sight=settled and day % look_up != 0,
                    talk="struggling" if settled else "announce", heed="content" if settled else "always")
    return rules


def tuned(name):
    """A list of 100 days of settings, fitted to World 26 with foreknowledge."""
    days = json.loads((Path(__file__).parent / name).read_text())
    return lambda day: days[day - 1]


PLANS = {"no tax": lambda day: {},
         "5% over 25": lambda day: dict(tax=True, tax_rate=0.05),
         "equal shares": plan(6, 10, 1, 5, 10),
         "light tax": plan(8, 10, 0.1, 20, 15)}
TUNED = {"daily, nobody starves": "w26_nobody_starves.json", "daily, 4 starve": "w26_four_starve.json",
         "daily, most sugar": "w26_most_sugar.json"}


def live(rules, seed, days=100):
    w = World(Config(**{**ISLAND, "lookout_days": 40}), seed)
    for day in range(1, days + 1):
        for setting, value in rules(day).items():
            setattr(w.config, setting, value)
        w.step()
    return w.starved, sum(c.sugar for c in w.creatures)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    for name, rules in PLANS.items():
        rows = [live(rules, s) for s in (range(n) if n else [26])]
        print(f"{name:24}{sum(r[0] for r in rows) / len(rows):7.1f} starved{sum(r[1] for r in rows) / len(rows):8.0f} sugar")
    if not n:
        for name, file in TUNED.items():
            starved, sugar = live(tuned(file), 26)
            print(f"{name:24}{starved:7.1f} starved{sugar:8.0f} sugar")
