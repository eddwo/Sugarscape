"""Copies the kept diaries, headlines and letters from diaries/diaries.db into the island page, and the perfect game's rules.

    python update_diaries.py            every world that has been written
    python update_diaries.py 26         just these worlds

Only the chosen words go in. Every version, and why it was thrown out, stays in the database.
If a creature's diaries have been written more than once, the newest set is used. The first taxed diaries, when lookouts needed
80 days of sugar, are used only until that world's have all been written with 40.
"""
import json
import sqlite3
import sys

from experiments import ISLAND, PERFECT, PERFECT_WORLD, plan, rules_with
from update_island import HERE, PAGE

START, END = "<!-- >>> diaries, copied in by update_diaries.py -->\n", "<!-- <<< end of diaries -->\n"


def chosen(only=()):
    """{world: {creature: {day: words}}}, from the newest set for each creature. A world with a changed rule has its own
    entry, such as "26 tax 0.05"."""
    db = sqlite3.connect(HERE / "diaries" / "diaries.db")
    newest = dict(((w, r, c), recipe) for w, r, c, recipe in db.execute("SELECT world, rules, creature, recipe FROM diaries ORDER BY rowid"))
    out = {}
    for world, rules, creature, day, recipe, text in db.execute("SELECT world, rules, creature, day, recipe, text FROM diaries ORDER BY world, rules, creature, day"):
        if text and recipe == newest[world, rules, creature] and (not only or world in only):
            out.setdefault(f"{world} {rules}".strip(), {}).setdefault(creature, {})[day] = text
    return out



def set_aside(sets):
    """A world may have two taxed sets: "26 tax 0.05", when lookouts needed 80 days of sugar, and "26 tax 0.05 watch 40". This
    names the one to leave out: the first, unless the second is still being written (they're written a day at a time)."""
    last = lambda name: max(day for days in sets[name].values() for day in days)
    return {name if last(f"{name} watch 40") >= last(name) else f"{name} watch 40" for name in sets if f"{name} watch 40" in sets}


def headlines(only=()):
    """{world: {day: words}}, from the newest set for each world."""
    db = sqlite3.connect(HERE / "diaries" / "diaries.db")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'headlines'").fetchone():
        return {}
    newest = {(w, r): recipe for w, r, recipe in db.execute("SELECT world, rules, recipe FROM headlines ORDER BY rowid")}
    out = {}
    for world, rules, day, recipe, text in db.execute("SELECT world, rules, day, recipe, text FROM headlines ORDER BY world, rules, day"):
        if text and recipe == newest[world, rules] and (not only or world in only):
            out.setdefault(f"{world} {rules}".strip(), {})[day] = text
    return out


def letters(only=()):
    """{world: {morning: [words, who sent it, how it's signed]}}, from the newest set for each world."""
    db = sqlite3.connect(HERE / "diaries" / "diaries.db")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'letters'").fetchone():
        return {}
    newest = {(w, r): recipe for w, r, recipe in db.execute("SELECT world, rules, recipe FROM letters ORDER BY rowid")}
    out = {}
    for world, rules, day, recipe, *shown in db.execute("SELECT world, rules, day, recipe, text, creature, signed FROM letters ORDER BY world, rules, day"):
        if shown[0] and recipe == newest[world, rules] and (not only or world in only):
            out.setdefault(f"{world} {rules}".strip(), {})[day] = shown
    return out


def games():
    """{"26 perfect": {day: the rules that change that morning}}. Day 1 has every rule that isn't the island's usual one."""
    days, first = plan(), rules_with(PERFECT)[0]
    out = {1: {name: value for name, value in first.items() if value != ISLAND.get(name)} | days[0]}
    for day in range(2, len(days) + 1):
        new = {name: value for name, value in days[day - 1].items() if value != days[day - 2][name]}
        if new:
            out[day] = new
    return {f"{PERFECT_WORLD} {PERFECT}": out}


if __name__ == "__main__":
    only = [int(a) for a in sys.argv[1:]]
    in_order = lambda it: dict(sorted(it.items(), key=lambda pair: (int(pair[0].split()[0]), pair[0])))
    diaries, news, post = in_order(chosen(only)), headlines(only), letters(only)
    old = set_aside(diaries)
    diaries, news, post = ({name: it for name, it in sets.items() if name not in old} for sets in (diaries, news, post))
    page = PAGE.read_text(encoding="utf-8")
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit(f"Couldn't find the two diary markers in {PAGE.name}, so nothing was changed.")
    before, rest = page.split(START)
    after = rest.split(END)[1]
    pack = lambda it: json.dumps(it, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")      # can't close the script tag
    words = pack(diaries)
    PAGE.write_text(before + START + f'<script type="application/json" id="diaries">{words}</script>\n'
                    + f'<script type="application/json" id="headlines">{pack(news)}</script>\n'
                    + f'<script type="application/json" id="letters">{pack(post)}</script>\n'
                    + f'<script type="application/json" id="games">{pack(games())}</script>\n' + END + after, encoding="utf-8")
    for world, cast in diaries.items():
        print(f"World {world}: {sum(map(len, cast.values()))} diaries by {len(cast)} creatures, {len(news.get(world, {}))} headlines, {len(post.get(world, {}))} letters, {len(words) / 1000:.0f} KB in all.")
