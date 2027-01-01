"""Headlines for the island's newspaper, by the same small model that writes the diaries.

    python headlines.py                 every world that has diaries
    python headlines.py 26 27           just these worlds
    python headlines.py 26 --tax 5      with a 5% wealth tax
    python headlines.py 26 --days-only  what counts as news, without the model (no graphics card needed)

The numbers decide which mornings have a headline and what it's about (`news`). The model only finds the words.
They go in a second table, `headlines`, in diaries/diaries.db. Afterwards run update_diaries.py to put them in the page.
The paper's own voice, and its examples, are in voices/paper.md.
"""
import argparse
import hashlib
import json
import re
import sqlite3
from contextlib import closing

from experiments import PERFECT, before_dawn, rules_with, tax_named
from voices import HERE, NOT_HERE, SMALL, WORDS
from world import Config, World

MOST_WORDS = 9
DEATH = r"\b(starv\w*|die[sd]?|dead|death\w*|lost|loss(es)?|lose[sr]?|gone|farewell|goodbye|perish\w*|mourn\w*|grave\w*|funeral\w*)\b"


NUMBER = {**WORDS, **{w: n for n, w in enumerate("thirty forty fifty sixty seventy eighty ninety hundred".split(), 3) for n in [n * 10]}}
SPANS = {"week": (7, 7), "fortnight": (14, 14), "month": (28, 31), "century": (100, 100)}      # what a stretch of time means, in days
NOBODY = r"\b(no|nobody|none|no one|not|never|without|free|zero|nothing)\b"


def numbers(text):
    return {int(n) for n in re.findall(r"\d+", text)} | {NUMBER[w] for w in re.findall("[a-z]+", text.lower()) if w in NUMBER and w != "one"}


def spans(text):
    """How many days the text mentions: {7} for "seven days", "seven good days" or "day seven"."""
    words, found = re.findall(r"[a-z0-9]+", text.lower()), set()
    for i, w in enumerate(words):
        if w in ("day", "days"):
            found |= numbers(" ".join(words[max(0, i - 2):i] + (words[i + 1:i + 2] if w == "day" else [])))
    return found


def few(n):
    return SMALL.get(n, str(n))


def news(seed, days=101, tax=0):
    """The mornings worth a headline: [(day, kind, what happened)]. All of it is true of the paper printed that morning,
    which is about the day before. If several things happened, the first in this order is the news."""
    world, out = World(Config(**rules_with(tax)[0]), seed), []
    worst = longest = total = streak = 0
    rich, uneven, counted, last = 50, False, 0, -9
    died = []                                       # Vera or Pim, if yesterday was their last day
    for day in range(1, days + 1):
        paper = world.paper                         # this morning's, about yesterday
        starved, wealth, found = paper["starved"], paper["wealth"], []
        people = "creature" if starved == 1 else "creatures"
        for cause, how in (("starved", "starved"), ("old age", "died of old age")):
            names = " and ".join(sorted((e.creature.name for e in died if e.died == cause), reverse=True))
            if names:
                found.append(("farewell", f"{names} {how} yesterday, after {few(day - 1)} days."))
        if starved:
            total += starved
            if total == starved:
                found.append(("first", f"{few(starved).capitalize()} {people} starved yesterday. Nobody had ever starved before."))
            elif starved > worst and starved >= 3:
                found.append(("worst", f"{few(starved).capitalize()} creatures starved yesterday, the most in one day so far."))
            elif streak >= 5:
                found.append(("broken", f"{few(starved).capitalize()} {people} starved yesterday. Before that, nobody had starved for {few(streak)} days."))
            if total // 25 > counted:
                counted = total // 25
                found.append(("toll", f"{total} creatures have starved since the first day."))
            worst, longest, streak = max(worst, starved), max(longest, streak), 0
        elif total:                                 # a run without starvation only means something once there has been one
            streak = paper["quiet"]
            if streak >= 5 and (streak == longest + 1 or (streak > longest and (streak == 5 or streak % 10 == 0))):
                found.append(("record", f"Nobody has starved for {few(streak)} days. That is the longest time yet."))
        if wealth[-1] >= rich + 50:
            rich = int(wealth[-1] // 50 * 50)
            found.append(("rich", f"The richest creature now has {rich} sugar or more. The one in the middle has {few(round(wealth[len(wealth) // 2]))}."))
        if not uneven and sum(wealth[-5:]) > sum(wealth) / 2:
            uneven = True
            found.append(("uneven", "The five richest creatures now hold more than half of all the sugar."))
        if found and (found[0][0] in ("farewell", "first", "worst", "broken") or day - last >= 3):      # small news waits its turn; the end of a good run can't,
                                                                                                    # or the paper would go on saying nobody has starved
            out.append((day, *found[0]))
            last = day
        before_dawn(world, tax)
        died = [e for e in world.step()["events"] if e.died and e.creature.name]
    return out


def paper():
    return (HERE / "voices" / "paper.md").read_text(encoding="utf-8").strip()


def problem(text, kind, what, written):
    """Why a headline can't be used, or None."""
    words = re.findall(r"[a-z0-9'\u2019]+", text.lower())
    if not 2 <= len(words) <= MOST_WORDS:
        return "wrong length"
    if numbers(text) - numbers(what) or spans(text) - spans(what):          # "50 days" isn't "50 creatures"
        return "wrong number"
    for word, (low, high) in SPANS.items():
        times = numbers(text) or {1}
        if re.search(rf"\b{word}s?\b", text, re.I) and not any(low * n <= days <= high * n for n in times for days in spans(what)):
            return "wrong length of time"
    if re.search(r"years?\b|centuries|decade", text, re.I):
        return "wrong length of time"
    if re.search(r"\b(days?|weeks?) of (starv|death|hunger)|starv\w* (for|after) (?!the)(\w+) (days?|weeks?)|starving", text, re.I) and not re.search(NOBODY, text, re.I) \
            and not (kind == "farewell" and "after" in text.lower()):
        return "untrue"
    if kind == "broken" and re.search(NOBODY + r".*starv", text, re.I):       # somebody just did
        return "untrue"
    if kind in ("first", "worst", "broken", "toll", "farewell") and re.search(r"all (still )?(here|well)|everybody|everyone", text, re.I):
        return "untrue"
    if any(name in text and name not in what for name in ("Vera", "Pim")) or "No." in text:
        return "wrong name"
    if kind == "farewell" and any(name in what and name not in text for name in ("Vera", "Pim")):
        return "doesn't say who"
    if kind == "record" and re.search(r"\b(over|ends?|ended|gone|passed)\b", text, re.I):      # it's still going
        return "untrue"
    if re.search(NOT_HERE, text, re.I):
        return "not on the island"
    if kind in ("rich", "uneven") and re.search(DEATH, text, re.I):
        return "untrue"
    if kind == "record" and re.search(DEATH, text, re.I) and not re.search(NOBODY, text, re.I):
        return "untrue"
    if kind not in ("record", "rich", "uneven") and re.search(r"\b(nobody|no one|none|no|zero)\b.*\b(starv|die|dead|death|lost)", text, re.I) and kind not in ("broken", "first"):
        return "untrue"
    three = lambda t: {tuple(w[i:i + 3]) for w in [re.findall(r"[a-z0-9']+", t.lower())] for i in range(len(w) - 2)}
    if three(text) & (three(" ".join(re.findall(r"Headline: (.*)", paper()))) - three(what)):
        return "copied from its examples"
    if any(text.lower() == old.lower() for old in written):
        return "repeats an earlier headline"
    return None


def headline(writer, kind, what, seed, written):
    """Writes several, throws out the bad ones, and keeps the most natural among the half most clearly about this news."""
    torch, tok, tries = writer.torch, writer.tok, writer.args.tries
    before = f"{paper()}\n\nNews: {what}\nHeadline:"
    ids = tok(before, return_tensors="pt").to(writer.device)
    torch.manual_seed(seed)
    with torch.inference_mode():
        out = writer.model.generate(**ids, max_new_tokens=20, do_sample=True, temperature=writer.args.temperature, top_p=0.95,
                                    num_return_sequences=tries, stop_strings=["\n"], tokenizer=tok, pad_token_id=tok.eos_token_id)
    texts = [tok.decode(row[ids["input_ids"].shape[1]:], skip_special_tokens=True) for row in out]
    rows = [{"text": t.strip().split("\n")[0].strip().strip('".')} for t in texts]
    for row, t in zip(rows, texts):
        row["problem"] = problem(row["text"], kind, what, written) if "\n" in t.lstrip() else "unfinished"
    good = [row for row in rows if not row["problem"]]
    if not good:
        return None, rows
    told = writer.surprise(before, [row["text"] for row in good])
    untold = writer.surprise(f"{paper()}\n\nNews: Something happened on the island.\nHeadline:", [row["text"] for row in good])
    for row, a, b in zip(good, told, untold):
        row["about"], row["strange"] = round(b - a, 1), round(a / len(row["text"].split()), 1)
    return keep(rows), rows


def keep(rows):
    good = [row for row in rows if not row["problem"]]
    best = sorted(good, key=lambda row: -row["about"])[:(len(good) + 1) // 2]
    return min(best, key=lambda row: row["strange"])["text"] if best else None


def write(worlds, args):
    db = sqlite3.connect(HERE / "diaries" / "diaries.db", timeout=30)
    db.execute("""CREATE TABLE IF NOT EXISTS headlines (world INTEGER, day INTEGER, kind TEXT, recipe TEXT, facts TEXT, text TEXT, versions TEXT,
                  rules TEXT NOT NULL DEFAULT '', PRIMARY KEY (world, day, recipe))""")
    if "rules" not in [column[1] for column in db.execute("PRAGMA table_info(headlines)")]:
        db.execute("ALTER TABLE headlines ADD COLUMN rules TEXT NOT NULL DEFAULT ''")
    writer = None
    for world, tax in worlds:
        rules = rules_with(tax)[1]
        parts = [args.model, args.seed, args.tries, args.temperature, paper()] + ([rules] if rules else [])
        recipe = hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:12]
        old = {day: (facts, text) for day, facts, text in db.execute("SELECT day, facts, text FROM headlines WHERE world=? AND recipe=?", (world, recipe))}
        today, written, done = news(world, tax=tax), [], 0
        for day in set(old) - {day for day, _, _ in today}:             # no longer counts as news
            db.execute("DELETE FROM headlines WHERE world=? AND recipe=? AND day=?", (world, recipe, day))
        db.commit()
        for day, kind, what in today:
            if day in old and old[day][0] == what:
                text = old[day][1]
            else:
                if writer is None:
                    from voices import Writer
                    writer = Writer(args)
                text, rows = headline(writer, kind, what, args.seed * 1000 + day, written)
                db.execute("INSERT OR REPLACE INTO headlines VALUES (?,?,?,?,?,?,?,?)", (world, day, kind, recipe, what, text, json.dumps(rows, ensure_ascii=False), rules))
                db.commit()
                done += 1
            written += [text] if text else []
            print(f"  day {day:3}  {text or '(none good enough)'}   <- {what}", flush=True)
        print(f"World {world}{' with ' + rules if rules else ''}: {len(today)} mornings with news, {len(written)} headlines, {done} written this time.", flush=True)
    db.close()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("worlds", type=int, nargs="*", help="which worlds (default: every one with diaries)")
    p.add_argument("--days-only", action="store_true", help="just list the news, without the model")
    p.add_argument("--model", default="Qwen/Qwen3-1.7B-Base")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--tries", type=int, default=24)
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--tax", type=int, default=0, choices=(0, 1, 2, 5, 10), help="with a wealth tax of this many percent a day")
    p.add_argument("--perfect", dest="tax", action="store_const", const=PERFECT, help="world 26's perfect game, whose rules change from day to day")
    args = p.parse_args()
    args.rank, args.alpha, args.dropout = 8, 16, 0.0             # lora_author.load wants these
    jobs = [(world, args.tax) for world in args.worlds]
    if not jobs:
        with closing(sqlite3.connect(HERE / "diaries" / "diaries.db")) as db:
            jobs = [(world, tax_named(rules))
                    for world, rules in db.execute("SELECT DISTINCT world, rules FROM diaries ORDER BY world, rules")]
            jobs = list(dict.fromkeys(jobs))              # a tax may have been tried with two rules for lookouts. This writes for today's
    if args.days_only:
        for world, tax in jobs:
            print(f"World {world}{f' with {rules_with(tax)[1]}' if tax else ''}", *(f"  day {day:3}  {kind}: {what}" for day, kind, what in news(world, tax=tax)), sep="\n")
    else:
        write(jobs, args)


if __name__ == "__main__":
    main()
