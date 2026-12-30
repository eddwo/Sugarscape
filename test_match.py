"""Checks that world.py and world.js give exactly the same worlds.

    python test_match.py            20 worlds for each set of rules, 100 days each
    python test_match.py 100        more worlds

Each day, both versions boil everything down to one number: every creature, everything it did
that day, every gravestone and the sugar on every square. If the numbers ever differ, this finds
the first day that went wrong and says which creature. It runs the JavaScript in Microsoft Edge,
invisibly, so there is nothing to install. If Node.js is installed it is used instead (Linux, Mac, or
Windows without Edge).
"""
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import update_island
from world import Config, World

HERE = Path(__file__).resolve().parent
EDGE = [Path(os.environ.get(p, "")) / "Microsoft/Edge/Application/msedge.exe" for p in ("ProgramFiles(x86)", "ProgramFiles")]
DAYS = 100
PAGES = 4
SETUPS = {
    "no rules": {},
    "tax": {"tax": True},
    "share, by square": {"share": True},
    "share, by hill": {"share": True, "share_by": "hill"},
    "estates to the young": {"estate": "young", "birthplace": "anywhere"},
    "ban long sight": {"ban_sight": True},
    "box of six": {"box_six": True},
    "everything at once": {"tax": True, "share": True, "share_by": "hill", "box_six": True, "estate": "young",
                           "graves_block_births": True, "movement": "jump", "jump_cost": 0.3},
    "jump": {"movement": "jump"},
    "the island": {"population": 50, "start_age": 0, "pim_vision": 2, "pim_metabolism": 3, "graves_block_births": True},
    "estates lost": {"estate": "lost"},
    "announce": {"talk": "announce"},
    "tell one": {"talk": "one", "earshot": 5},
    "tell one, unfitted": {"talk": "one", "fitted": False},
    "tell someone poorer": {"talk": "poorer"},
    "tips only if affordable": {"talk": "announce", "heed": "afford"},
    "tips only if discontent": {"talk": "announce", "heed": "content"},
    "tips weighed both ways": {"talk": "one", "heed": "both"},
    "tell the struggling": {"talk": "struggling"},
    "tell the struggling, taxed": {"talk": "struggling", "fine_from": 5, "heed": "content", "tax": True},
    "see in a circle": {"view": "circle"},
    "circle, tell anyone in sight": {"view": "circle", "talk": "struggling", "notice": "sight", "heed": "content"},
    "circle, announce, jump, moved on": {"view": "circle", "talk": "announce", "notice": "sight", "movement": "jump",
                                         "jump_cost": 0.5, "share": True, "share_by": "hill"},
    "circle, walk, moved on": {"view": "circle", "talk": "one", "share": True, "share_by": "hill"},
    "lookouts": {"lookouts": True, "view": "circle", "notice": "sight", "talk": "announce", "heed": "content", "population": 50},
    "lookouts, taxed and crowded": {"lookouts": True, "lookout_top": 0.3, "lookout_calm": 1, "tax": True, "talk": "struggling"},
    "wild sugar": {"wild": 2},
    "wild sugar, giving lookouts": {"wild": 1, "lookouts": True, "lookout_gives": True, "box_six": True, "view": "circle",
                                    "notice": "sight", "talk": "announce", "heed": "content", "population": 50},
    "lookouts by days in hand": {"wild": 2, "lookouts": True, "lookout_gives": True, "lookout_days": 30, "view": "circle",
                                 "talk": "struggling", "notice": "sight", "heed": "content"},
    "lookouts who stay out longer": {"wild": 2, "lookouts": True, "lookout_gives": True, "lookout_days": 20, "lookout_home": 5, "movement": "jump",
                                     "estate": "young", "regrow": 2, "view": "circle", "talk": "struggling", "notice": "sight"},
    "giving lookouts, taxed": {"wild": 3, "lookouts": True, "lookout_gives": True, "tax": True},
    "thanks": {"view": "circle", "talk": "struggling", "notice": "sight", "heed": "content", "thanks": True, "population": 50, "wild": 2},
    "thanks, unfitted, straight lines": {"talk": "one", "fitted": False, "earshot": 5, "thanks": True},
    "thanks, announced, long sight banned": {"talk": "announce", "thanks": True, "ban_sight": True, "tax": True},
    "memory only, tell the struggling": {"talk": "struggling", "memory": True, "movement": "jump"},
    "talking and everything else": {"talk": "poorer", "tax": True, "share": True, "share_by": "hill", "box_six": True,
                                    "ban_sight": True, "estate": "young", "movement": "jump"},
}
DIED = {"": 0, "starved": 1, "old age": 2}


def creature_rows(world, day):
    """What each creature is like and what it did, as plain numbers."""
    rows = [[c.id, c.square, c.vision, c.metabolism, c.sugar, c.age, c.max_age, c.inherited, c.stay,
             *(c.tip or (0, 0, 0)), *(c.watch or (0, 0, 0)), *[n for step in c.path for n in step],
             *[n for i, p in c.notes.items() for n in (i, p["days"], p["struggling"], p["sees"], p["most"] or 0, p["last"])]] for c in world.creatures]
    for e in day["events"]:
        rows.append([e.creature.id, e.start, e.end, e.target, e.seen, e.had, e.travel, e.ate, e.gave, e.helped or 0,
                     e.got, e.taxed, e.burned, e.now, DIED[e.died], *e.met,
                     *(e.mind or (0, 0, 0)), e.followed, e.watching, len(e.told), *e.told, -1 if e.heard is None else len(e.heard),
                     *[n for h in e.heard or [] for n in (h["who"], h["goal"], h["east"], h["south"], h["sugar"], h["kept"], h["thanks"])]])
    return rows


def digest(world, day):
    numbers = [n for row in creature_rows(world, day) for n in row]
    numbers += [n for g in day["graves"] for n in (g["square"], g["id"], g["day"])]
    numbers += day["sugar_eaten"] + day["sugar_night"] + day["born"] + day["paper"]["wealth"] + [day["paper"]["starved"], day["paper"]["quiet"], world.starved, world.old_age, world.gini()]
    return zlib.crc32(struct.pack(f"<{len(numbers)}d", *numbers))


JS = """
const DIED = { '': 0, starved: 1, 'old age': 2 };
const TABLE = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
function rows(w, day) {
  return [...w.creatures.map(c => [c.id, c.square, c.vision, c.metabolism, c.sugar, c.age, c.max_age, c.inherited, c.stay, ...(c.tip || [0, 0, 0]), ...(c.watch || [0, 0, 0]),
      ...c.path.flat(), ...[...c.notes].flatMap(([i, p]) => [i, p.days, p.struggling, p.sees, p.most || 0, p.last])]),
    ...day.events.map(e => [e.creature.id, e.start, e.end, e.target, e.seen, e.had, e.travel, e.ate, e.gave, e.helped || 0,
      e.got, e.taxed, e.burned, e.now, DIED[e.died], ...e.met,
      ...(e.mind || [0, 0, 0]), +e.followed, +e.watching, e.told.length, ...e.told, e.heard ? e.heard.length : -1,
      ...(e.heard || []).flatMap(h => [h.who, h.goal, h.east, h.south, h.sugar, +h.kept, +h.thanks])])];
}
function digest(w, day) {
  const numbers = [...rows(w, day).flat(), ...day.graves.flatMap(g => [g.square, g.id, g.day]),
    ...day.sugar_eaten, ...day.sugar_night, ...day.born, ...day.paper.wealth, day.paper.starved, day.paper.quiet, w.starved, w.old_age, w.gini()];
  let c = 0xFFFFFFFF;
  for (const b of new Uint8Array(new Float64Array(numbers).buffer)) c = TABLE[(c ^ b) & 255] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
function days(settings, seed, count) { const w = new World(settings, seed); return Array.from({ length: count }, () => digest(w, w.step())); }
function one(settings, seed, count) { const w = new World(settings, seed); let day; for (let i = 0; i < count; i++) day = w.step(); return rows(w, day); }
"""


def in_node(node, expression):
    """Work out a JavaScript expression with Node.js and bring back the answer."""
    rules = (HERE / "world.js").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        script = Path(folder) / "run.js"
        script.write_text(f"{rules}\n{JS}\nconsole.log(JSON.stringify({expression}));", encoding="utf-8")
        done = subprocess.run([node, str(script)], capture_output=True, text=True, encoding="utf-8", timeout=300)
    answer = done.stdout.strip() or done.stderr.strip() or "no answer from Node"
    if not answer.startswith("["):
        sys.exit(f"NOT CHECKED: world.js didn't finish. {answer[:500]}")
    return json.loads(answer)


def in_edge(expression):
    """Work out a JavaScript expression in Node.js if there is one, else in a hidden Edge page."""
    node = shutil.which("node")
    if node:
        return in_node(node, expression)
    edge = next((p for p in EDGE if p.exists()), None)
    if not edge:
        sys.exit("NOT CHECKED: neither Node.js nor Microsoft Edge was found, so world.js could not be run.")
    # pasted into the page, because Edge hides the details of errors from a separate local file
    rules = (HERE / "world.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page = Path(folder) / "page.html"
        page.write_text(f"""<!DOCTYPE html><meta charset="utf-8"><pre id="out">nothing ran</pre>
<script>onerror = (m, f, line) => {{ document.getElementById('out').textContent = m; }};</script>
<script>{rules}
{JS}
document.getElementById('out').textContent = JSON.stringify({expression});</script>""", encoding="utf-8")
        done = subprocess.run([str(edge), "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={folder}/profile",
                               "--dump-dom", page.as_uri()], capture_output=True, text=True, encoding="utf-8", timeout=300)
    found = re.search(r'<pre id="out">(.*?)</pre>', done.stdout, re.S)
    answer = html.unescape(found[1]) if found else "no answer from Edge"
    if not answer.startswith("["):
        sys.exit(f"NOT CHECKED: world.js didn't finish. {answer}")
    return json.loads(answer)


def python_days(job):
    settings, seed = job
    world = World(Config(**settings), seed)
    return [digest(world, world.step()) for _ in range(DAYS)]


def explain(name, settings, seed, day):
    """Find the first creature that differs on the first day that differs."""
    world = World(Config(**settings), seed)
    for _ in range(day):
        record = world.step()
    ours, theirs = creature_rows(world, record), in_edge(f"one({json.dumps(settings)}, {seed}, {day})")
    print(f"DIFFERENT: {name}, world {seed}, day {day}")
    for a, b in zip(ours, theirs):
        if a != b:
            print(f"  first difference is creature {a[0]}\n  world.py: {a}\n  world.js: {b}")
            return
    print("  the creatures agree, so look at the sugar on the squares, the gravestones or the births")


def main():
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    started = time.time()
    jobs = [(settings, seed) for settings in SETUPS.values() for seed in range(seeds)]
    with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 2))) as pool:
        waiting = pool.map(python_days, jobs, chunksize=4)
        # deal the worlds out to a few Edge pages, then put the answers back in order
        hands = [jobs[i::PAGES] for i in range(PAGES)]
        with ThreadPoolExecutor(PAGES) as pages:
            dealt = list(pages.map(lambda hand: in_edge(
                f"{json.dumps(hand)}.map(([settings, seed]) => days(settings, seed, {DAYS}))"), hands))
        theirs = [dealt[i % PAGES][i // PAGES] for i in range(len(jobs))]
        ours = list(waiting)
    names = [name for name in SETUPS for _ in range(seeds)]
    for name, (settings, seed), a, b in zip(names, jobs, ours, theirs):
        if a != b:
            explain(name, settings, seed, next(d + 1 for d in range(DAYS) if a[d] != b[d]))
            sys.exit(1)
    print(f"MATCH: world.py and world.js agree exactly on {len(jobs)} worlds ({len(SETUPS)} sets of rules, "
          f"{seeds} seeds each), days 1-{DAYS}: every creature, every move, every gravestone and every square. "
          f"Both also passed their own daily checks. {time.time() - started:.0f} seconds.")
    if not update_island.up_to_date():
        sys.exit("BUT the island page has an older world.js. Run: python update_island.py")
    print("The island page has the current world.js.")


if __name__ == "__main__":
    main()
