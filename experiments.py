"""Tools for asking questions of the world: compare rules, follow one creature, read its diary, draw the map.

They live here and not in the notebook because Windows runs each parallel worker as a fresh
copy of Python, and a fresh copy can import a file but not a notebook cell.
"""
import json
import os
import sqlite3
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from functools import lru_cache
from pathlib import Path

from world import Config, World

# The same settings as ISLAND in the island page, so world 26 here is world 26 there.
ISLAND = dict(population=50, start_age=0, pim_vision=2, pim_metabolism=3, graves_block_births=True, wild=2,
              view="circle", talk="struggling", notice="sight", heed="content",
              lookouts=True, lookout_days=80, lookout_gives=True)



def rules_with(tax=0, watch=None):
    """The island's rules, with a wealth tax of so many percent if you like, and a short name for them ("" is the usual rules).
    The page uses the same names to find the diaries that fit what it's showing.

    Under a tax hardly anyone ever has 80 days of sugar in hand, so lookouts set out with 40 and go home below 20.
    watch=80 is how it was at first, when nobody in a taxed world went on watch. Its name is just "tax 0.05".
    "perfect" instead of a percentage is the best game found for world 26, which starts with its first day's rules."""
    if not tax:
        return dict(ISLAND), ""
    if tax == PERFECT:
        return {**ISLAND, "tax": True, "share": True, **plan()[0]}, PERFECT
    watch = watch or 40
    return ({**ISLAND, "tax": True, "tax_rate": tax / 100, "lookout_days": watch, "lookout_home": watch / 2},
            f"tax {tax / 100:g}" + (f" watch {watch:g}" if watch != 80 else ""))


# A game whose rules change from day to day: the best one found for world 26 (perfect_game.py), where nobody starves.
PERFECT, PERFECT_WORLD = "perfect", 26


@lru_cache
def plan():
    """The perfect game's rules, one set for each of its 100 days."""
    return json.loads((Path(__file__).parent / "w26_best_game.json").read_text(encoding="utf-8"))


def before_dawn(world, tax):
    """Call this before each step: in the perfect game, it puts tomorrow's rules in place. Otherwise it does nothing."""
    if tax == PERFECT:
        if world.seed != PERFECT_WORLD:
            raise ValueError(f"The perfect game was made for world {PERFECT_WORLD}, not world {world.seed}.")
        for name, value in plan()[min(world.day, len(plan()) - 1)].items():
            setattr(world.config, name, value)


def tax_named(rules):
    """The other way round from rules_with: "tax 0.05 watch 40" is 5, and "perfect" is "perfect"."""
    return rules or 0 if rules in ("", PERFECT) else round(100 * float(rules.split()[1]))


def run_world(job):
    """Live through one world and sum it up."""
    config, seed, days = job
    w = World(config, seed)
    for _ in range(days):
        w.step()
    row = {"starved": w.starved, "gini": w.gini()}
    for name in ("Pim", "Vera"):
        row[f"{name} days"] = w.deaths.get(name, (days,))[0]
    row["Pim reaches 100 %"] = 100 * (row["Pim days"] >= 100)
    return row


def compare(setups, seeds=100, days=100, workers=None):
    """Run the same seeds under each set of rules, several worlds at once.

    setups is a dictionary: {"no rules": Config(), "tax": Config(tax=True)}. The first one is the
    yardstick: "vs first" is the change in starvation on the same seeds, and "give or take" is how
    far that could be out by chance (95%). If it's bigger than the change, don't believe the change.
    """
    import pandas as pd
    jobs = [(config, seed, days) for config in setups.values() for seed in range(seeds)]
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) // 2)) as pool:
        rows = list(pool.map(run_world, jobs, chunksize=5))
    every = pd.DataFrame(rows, index=pd.MultiIndex.from_product([setups, range(seeds)], names=["rules", "seed"]))
    table = every.groupby("rules", sort=False).mean()
    change = every["starved"].unstack("seed") - every["starved"].loc[next(iter(setups))]
    table.insert(1, "vs first", change.mean(axis=1))
    table.insert(2, "give or take", 1.96 * change.std(axis=1) / seeds ** 0.5)
    print(f"{len(jobs)} worlds of {days} days. Each passed its checks every day: population steady, no shared squares, "
          "no square over its cap, nobody alive without sugar, no sugar from nowhere.")
    return table.round(2)


def diary(name, seed, config=None, days=100):
    """One creature's life, a row for each day, from the world's own record. `name` is "Pim", "Vera" or a creature's number."""
    import pandas as pd
    w = World(config, seed)
    n, names, rows = w.config.size, {}, []
    for _ in range(days):
        day = w.step()
        for e in day["events"]:
            c = e.creature
            names[c.id] = c.name or f"no. {c.id}"
        for e in day["events"]:
            if name in (e.creature.name, e.creature.id):
                rows.append({"day": day["day"], "x": e.end % n, "y": e.end // n, "moved": e.start != e.end,
                             "had": e.had, "best seen": e.seen, "ate": e.ate, "burned": e.burned, "now": e.now,
                             "met": ", ".join(names[i] for i in e.met), "died": e.died})
    return pd.DataFrame(rows).set_index("day")


DIARIES = Path(__file__).resolve().parent / "diaries" / "diaries.db"


def read_diaries(world, who=None, versions=False, tax=0, watch=None, file=DIARIES):
    """The written diaries of one world, straight from the database, as a table.

    who is a voice ("pim", "vera", "oldest", "tired", "loner"), a creature's number, or nothing for everyone.
    tax="perfect" gives the ones written for world 26's perfect game. tax=5 gives the ones written with a 5% wealth tax. With watch=80 too, the first set, when lookouts needed 80 days of sugar to set out.
    versions=True gives every version that was tried, with why it was thrown out and whether it was the one kept.
    If a creature's diaries have been written more than once, this is the newest set, the same as on the page.
    The file is opened for reading only, so nothing here can change it.
    """
    import pandas as pd
    with closing(sqlite3.connect(f"{Path(file).resolve().as_uri()}?mode=ro", uri=True)) as db:
        rows = pd.read_sql_query("SELECT rowid AS n, * FROM diaries WHERE world = ? AND rules = ? ORDER BY rowid", db, params=(world, rules_with(tax, watch)[1]))
        worlds = [f"{w} with {r}" if r else w for w, r in db.execute("SELECT DISTINCT world, rules FROM diaries ORDER BY world, rules")]
    if rows.empty:
        raise ValueError(f"No diaries for world {world}{f' with {rules_with(tax)[1]}' if tax else ''}. Worlds written so far: {worlds}")
    rows = rows[rows["recipe"] == rows.groupby("creature")["recipe"].transform("last")]
    if who is not None:
        wrote = rows[["voice", "creature"]].drop_duplicates()
        rows = rows[rows["creature"] == who] if isinstance(who, int) else rows[rows["voice"] == who.lower()]
        if rows.empty:
            raise ValueError(f"{who} wrote nothing in world {world}. These did: " + ", ".join(f"{v} (no. {c})" for v, c in wrote.values))
    rows = rows.sort_values(["creature", "day"]).rename(columns={"toss": "by chance", "text": "diary"})
    rows["by chance"] = rows["by chance"].astype(bool)
    if not versions:
        return rows.set_index("day")[["creature", "voice", "by chance", "facts", "diary"]]
    tries = [{"day": day, "creature": creature, "voice": voice, "version": n, "kept": v["text"] == kept, "thrown out because": v["problem"] or "", "words": v["text"]}
             for day, creature, voice, kept, every in rows[["day", "creature", "voice", "diary", "versions"]].itertuples(index=False, name=None)
             for n, v in enumerate(json.loads(every), 1)]
    return pd.DataFrame(tries).set_index(["day", "version"])


def draw(world, ax=None):
    """The map from above: sugar in yellow, creatures in grey, Vera teal, Pim orange, gravestones as crosses."""
    import matplotlib.pyplot as plt
    n = world.config.size
    ax = ax or plt.subplots(figsize=(6, 6))[1]
    ax.imshow([world.sugar[i * n:(i + 1) * n] for i in range(n)], cmap="YlOrBr", vmin=0, vmax=6)
    for square in world.graves:
        ax.plot(square % n, square // n, "+", color="#6b7280", ms=5)
    for c in world.creatures:
        ax.plot(c.square % n, c.square // n, "o", ms=9 if c.name else 4,
                color={"Vera": "#0b7f86", "Pim": "#c8480c"}.get(c.name, "#34495e"))
        if c.name:
            ax.annotate(c.name, (c.square % n, c.square // n), xytext=(7, 6), textcoords="offset points", weight="bold")
    ax.set(xticks=[], yticks=[], title=f"World {world.seed}, day {world.day}: {world.starved} starved, Gini {world.gini():.2f}")
    return ax
