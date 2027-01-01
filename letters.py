"""Letters to the island's newspaper, by the same five creatures who keep the diaries.

    python letters.py                 every world that has diaries
    python letters.py 26 27           just these worlds
    python letters.py 26 --tax 5      with a 5% wealth tax
    python letters.py 26 --days-only  who would write and why, without the model (no graphics card needed)

(Gemini's idea, 30 December 2026.) The numbers decide who writes, when and what about (`post`): something has to have
happened to that creature. The model only finds the words. The signature comes from here too, so it's always right.
They go in a third table, `letters`, in diaries/diaries.db. Afterwards run update_diaries.py to put them in the page.
The example letters are in voices/letters.md, and each creature's character is the opening of its diary file.
"""
import argparse
import difflib
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import closing

import headlines
from experiments import PERFECT, rules_with, tax_named
from voices import HERE, SPEAKERS, called, choose_cast, live, opening, problem, runs, scene, senses, sentences, word

MOST, GAP = 14, 5                   # letters in 100 days, and the fewest days from one to the next
SENTENCES = 3


# ---- who writes, and about what
def moments(life, day, lives):
    """What happened to this creature that might be worth a letter: [(how much it matters, kind, what happened)]. Like its
    diary, it says only what the creature could have noticed, and everything in it is true."""
    e, found = life[day][0], []
    past = [life[d][0] for d in sorted(life) if d < day]
    age, left = len(past) + 1, lambda p: p.now / p.creature.metabolism
    committee = lambda what: re.search(rf"The Committee {what} .*?sugar.*?\.(?: It ha[ds] .*?\.)?", senses(life, day, lives))[0]

    for i in past[-1].met if past else []:
        if day in lives[i] and lives[i][day][0].died == "starved":
            found.append((10, "neighbour", f"{called(i, lives)} starved today. It was beside me yesterday."))
    if left(e) < 1 and all(left(p) >= 1 for p in past):
        found.append((9, "hungry", "I am almost empty." + (" I have never been so empty before." if past else "")))
    if e.took:
        times = sum(p.took > 0 for p in past) + 1
        if times == 1:
            found.append((9, "taxed", committee("took")))
        elif times in (30, 60):
            found.append((5, "taxed", f"{committee('took').split('. It ha')[0].rstrip('.')}. That makes {times} times."))
    if e.given and not any(p.given for p in past):
        found.append((7, "shared", committee("gave me")))
    givers = [i for i, other in lives.items() if day in other and other[day][0].helped == e.creature.id]
    if givers and past and not any(p.got > p.shared + 1e-9 for p in past):
        found.append((8, "given", f"{called(givers[0], lives)} gave me sugar. "
                      + ("No other creature had ever given me any before." if any(p.shared for p in past) else "Nobody had ever given me any before.")))
    if e.gave and not any(p.gave for p in past):
        found.append((8, "gave", f"I gave sugar to {called(e.helped, lives)}, who looked close to starving. I had never done that before."))
    elif e.watching and not any(p.watching for p in past):
        found.append((6, "lookout", "I was on lookout for the first time, watching for anyone starving."))

    alone = next((i for i, p in enumerate(reversed([*past, e])) if p.met), age)          # days up to now with nobody beside it
    if alone in (25, 50, 75):
        still = all(p.start == p.end for p in [*past, e][-alone:])
        found.append((7 if alone == 50 else 5, "alone", (f"Nobody has ever been beside me, in {alone} days." if alone == age else f"Nobody has been beside me for {alone} days.")
                      + (" I have been on the same square the whole time." if still else "")))
    before = next((i for i, p in enumerate(reversed(past)) if p.met), len(past))
    if e.met and before >= 15:
        found.append((7, "company", f"{called(e.met[0], lives)} was beside me. " + (f"Nobody ever was before, in {before} days." if before == len(past)
                      else f"Nobody had been for {word(before)} days.")))
    if left(e) >= 40 and age > 10 and all(left(p) < 40 for p in past):
        found.append((5, "plenty", "I carry far more than I use. I never did before."))
    if e.ate == 4 and age > 10 and all(p.ate < 4 for p in past):
        found.append((5, "feast", "I ate four. I have never had so much in a day."))
    if not e.ate and age > 3 and all(not p.ate for p in past[-2:]) and past[-3].ate:
        found.append((5, "nothing", "I found nothing to eat, for the third day running."))
    if age in (50, 75):
        found.append((3, "age", f"I have lived {age} days."))
    return found


def signature(e, lives):
    """Who it's from and where they were, as it's printed under the letter."""
    place = "on watch" if e.watching else {4: "the hilltop", 0: "the low ground"}.get(e.around["height"], "the hillside")
    return f"{called(e.creature.id, lives)}, {place}"


def post(seed, tax=0, days=100):
    """The letters a world would send: [{the morning it's printed, who, what about...}]. Written in the evening, printed next day.
    The moments that matter most go first. Each further letter by the same creature, or on the same subject, matters less."""
    lives = live(seed, days, tax)
    cast = choose_cast(lives)
    waiting = [{"day": day + 1, "creature": i, "voice": role, "kind": kind, "matters": matters, "what": what}
               for role, i in cast.items() for day in sorted(lives[i]) if not lives[i][day][0].died
               for matters, kind, what in moments(lives[i], day, lives)]
    chosen = []
    while waiting and len(chosen) < MOST:
        worth = lambda m: m["matters"] - 2 * sum(c["voice"] == m["voice"] for c in chosen) - 1.5 * sum(c["kind"] == m["kind"] for c in chosen)
        best = max(waiting, key=lambda m: (worth(m), -m["day"], -SPEAKERS.index(m["voice"])))
        if worth(best) <= 0:
            break
        chosen.append(best)
        waiting = [m for m in waiting if abs(m["day"] - best["day"]) >= GAP]
    for m in chosen:
        life, evening = lives[m["creature"]], m["day"] - 1
        e = life[evening][0]
        aged = "" if m["kind"] == "age" or f"in {len([d for d in life if d <= evening])} days" in m["what"] else senses(life, evening, lives).split(". ")[0] + ". "
        m["facts"] = f"{aged}{scene(e)} {m['what']}"
        m["signed"] = signature(e, lives)
    return sorted(chosen, key=lambda m: m["day"])


# ---- the words
def examples():
    """The letters in voices/letters.md: (what the paper is, [(who, facts, letter)])."""
    text = re.sub(r"<!--.*?-->", "", (HERE / "voices" / "letters.md").read_text("utf-8-sig"), flags=re.S).strip()
    start = text.index("## ")
    out = []
    for part in re.split(r"^## ", text[start:], flags=re.M)[1:]:
        out += [(part.split("\n")[0].strip(), *pair) for pair in re.findall(r"^Facts: (.+)\nLetter: (.+)", part, re.M)]
    return text[:start].strip(), out


def prompt(voice, facts):
    """Everybody's example letters, this creature's own last, then its character, then what happened."""
    about, letters = examples()
    letters = sorted(letters, key=lambda x: x[0] == voice)
    character = opening(voice).split("Facts:")[0].strip()
    return "\n\n".join([about, *(f"Facts: {f}\nLetter: {t}" for _, f, t in letters), character, f"Facts: {facts}\nLetter:"])


def with_last(facts, last):
    """The facts, and the letter printed before this one: (who sent it, what it said). They may answer it or not."""
    return facts if not last else f'{facts} The last letter in the paper was from {last[0]}. It said: "{last[1]}"'


def wrong(text, facts, voice, written):
    """Why this version can't be printed, or None. The diaries' checks, and a few more."""
    if len(sentences(text)) < 2:
        return "too short"
    if headlines.numbers(text) - headlines.numbers(facts):
        return "wrong number"
    if any(runs(text, 5) & runs(letter, 5) - runs(facts, 5) for _, _, letter in examples()[1]):
        return "copied from its examples"
    if any(difflib.SequenceMatcher(None, text.lower(), old.lower()).ratio() > 0.6 for old in written):
        return "repeats an earlier letter"
    if "It said:" in facts and runs(text, 4) & (runs(facts.split("It said:")[1], 4) - runs(facts.split("It said:")[0], 4)):
        return "repeats the letter it read"
    if len(runs(text, 3) & runs(facts, 3)) > 0.6 * len(runs(text, 3)):
        return "only repeats the facts"
    return problem(text, facts + " This is for the paper. Somebody called out.", voice, [])       # a letter may speak of the paper, others and being told


def letter(writer, m, seed, written):
    """Writes several, throws out the bad ones, and keeps the most natural of those clearly about what happened."""
    job = (m["voice"], m["facts"])
    texts = [re.sub(r"^\W*(dear (sir|editor|paper)|to the editor|sir)\b[^,.:]{0,20}[,.:]\s*", "", t, flags=re.I)
             for half in (0, 1) for t in writer.versions([job], seed * 2 + half)[0]]      # sixteen at once don't fit the card
    rows = [{"text": t} for t in texts]
    for row in rows:
        row["problem"] = wrong(row["text"], m["facts"], m["voice"], written)
    good = [row for row in rows if not row["problem"]]
    for n in range(0, len(good), 4):
        writer.torch.cuda.empty_cache()
        for row, (about, strange) in zip(good[n:n + 4], writer.aboutness(*job, [row["text"] for row in good[n:n + 4]])):
            row["about"], row["strange"] = about, strange
    writer.torch.cuda.empty_cache()
    return headlines.keep(rows), rows


def pen(args):
    """The diaries' writer, with the letters' own prompt and examples."""
    from voices import Writer

    class Letters(Writer):
        prompt, most_sentences = staticmethod(prompt), staticmethod(lambda voice: SENTENCES)
        not_to_copy = staticmethod(lambda voice: [t for _, _, t in examples()[1]])
    return Letters(args)


def write(worlds, args):
    db = sqlite3.connect(HERE / "diaries" / "diaries.db", timeout=30)
    db.execute("""CREATE TABLE IF NOT EXISTS letters (world INTEGER, day INTEGER, creature INTEGER, voice TEXT, kind TEXT, recipe TEXT, facts TEXT,
                  text TEXT, signed TEXT, versions TEXT, rules TEXT NOT NULL DEFAULT '', PRIMARY KEY (world, day, recipe))""")
    writer = None
    for world, tax in worlds:
        rules = rules_with(tax)[1]
        parts = [args.model, args.seed, args.tries, args.temperature, *([] if args.apart else ["answering"]), examples(), [opening(v).split("Facts:")[0] for v in SPEAKERS], rules, *(["the difference"] if tax else [])]
        recipe = hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:12]
        old = {day: (facts, signed, text) for day, facts, signed, text in
               db.execute("SELECT day, facts, signed, text FROM letters WHERE world=? AND recipe=?", (world, recipe))}
        today, written, done, last = post(world, tax), [], 0, None
        for day in set(old) - {m["day"] for m in today}:                # no longer worth a letter
            db.execute("DELETE FROM letters WHERE world=? AND recipe=? AND day=?", (world, recipe, day))
        db.commit()
        for m in today:
            if last and last[2] != m["creature"] and not args.apart:
                m["facts"] = with_last(m["facts"], last)
            if old.get(m["day"], ())[:2] == (m["facts"], m["signed"]):
                text = old[m["day"]][2]
            else:
                if writer is None:
                    writer = pen(args)
                text, rows = letter(writer, m, args.seed * 1000 + m["day"], written)
                db.execute("INSERT OR REPLACE INTO letters VALUES (?,?,?,?,?,?,?,?,?,?,?)", (world, m["day"], m["creature"], m["voice"], m["kind"], recipe,
                           m["facts"], text, m["signed"], json.dumps(rows, ensure_ascii=False), rules))
                db.commit()
                done += 1
            if text:
                written.append(text)
                last = (m["signed"].split(",")[0], text, m["creature"])
            print(f"  day {m['day']:3}  {text or '(none good enough)'}  {m['signed']}\n           <- {m['voice']}, {m['kind']}: {m['what']}", flush=True)
        print(f"World {world}{' with ' + rules if rules else ''}: {len(today)} moments, {len(written)} letters, {done} written this time.", flush=True)
    db.close()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("worlds", type=int, nargs="*", help="which worlds (default: every one with diaries)")
    p.add_argument("--days-only", action="store_true", help="just list who would write and why, without the model")
    p.add_argument("--apart", action="store_true", help="don't show each writer the letter before theirs")
    p.add_argument("--model", default="Qwen/Qwen3-1.7B-Base")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--tries", type=int, default=8, help="half the versions of each letter to choose from")
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--tax", type=int, default=0, choices=(0, 1, 2, 5, 10), help="with a wealth tax of this many percent a day")
    p.add_argument("--perfect", dest="tax", action="store_const", const=PERFECT, help="world 26's perfect game, whose rules change from day to day")
    args = p.parse_args()
    args.rank, args.alpha, args.dropout = 8, 16, 0.0             # lora_author.load wants these
    sys.stdout.reconfigure(encoding="utf-8")
    jobs = [(world, args.tax) for world in args.worlds]
    if not jobs:
        with closing(sqlite3.connect(HERE / "diaries" / "diaries.db")) as db:
            jobs = list(dict.fromkeys((world, tax_named(rules))
                                      for world, rules in db.execute("SELECT DISTINCT world, rules FROM diaries ORDER BY world, rules")))
    if args.days_only:
        for world, tax in jobs:
            print(f"World {world}{f' with {rules_with(tax)[1]}' if tax else ''}")
            for m in post(world, tax):
                print(f"  day {m['day']:3}  {m['voice']:6} {m['kind']:9} {m['facts']}  [{m['signed']}]")
    else:
        write(jobs, args)


if __name__ == "__main__":
    main()
