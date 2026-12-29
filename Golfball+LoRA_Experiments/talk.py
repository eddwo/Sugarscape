"""talk.py - let two or more adapters talk to each other.

Keep it next to lora_author.py. Each speaker is ADAPTER:NAME (adapter may be base).

  python talk.py dickens:"Mr. Pumblechook" shakespeare:Hamlet
  python talk.py austen:"Mrs. Bennet" hiawatha:Hiawatha --scene "They meet at a bus stop."
  python talk.py dickens:Pumblechook shakespeare:Hamlet --pause

The speakers take turns on one shared page, written like a play. Before each line
the model is switched to that speaker's adapter. With --pause, press Enter for the
next line, type something to add it to the page yourself, or type q to stop.

With --long a turn may run over several lines (for code, say), and only ends
when another speaker's name appears or it reaches --new tokens (default 150).

Guards (on by default): a turn that repeats a recent one, or is full of junk words,
or contains a web address, is thrown away and tried again, a little hotter each time.
Use --no-guard to switch that off.

To steer a scene without pausing, add stage directions that are slipped in as it goes:
  --nudge "Another invention arrives." --nudge "The lord is losing patience."
  --every 8        (one nudge after every 8 turns; the nudges are used in order)
  --ending "The lord opens the cupboard and puts it away. The scene ends."
(--ending goes in three turns before the last one.)
"""
import argparse
import difflib
from contextlib import nullcontext
import re
from pathlib import Path

import torch
from peft import PeftModel

import lora_author


def plain_words(text):
    return re.sub(r"[^a-z0-9' ]+", " ", text.lower()).split()


def bad_turn(said, recent):
    """Return a reason this turn should be thrown away, or None."""
    if re.search(r"https?://|www\.|\b[a-z0-9-]+\.(?:com|net|org|co\.uk)\b", said, re.I):
        return "web address"
    words = plain_words(said)
    if any(len(w) > 28 for w in words):
        return "junk word"
    if len(words) >= 3:
        mine = " ".join(words)
        for old in recent:
            theirs = " ".join(plain_words(old))
            if mine == theirs or difflib.SequenceMatcher(None, mine, theirs).ratio() > 0.75:
                return "repeat"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("speakers", nargs="+", help="adapter:Name, e.g. shakespeare:Hamlet")
    ap.add_argument("--scene", default="Two strangers meet and fall into conversation.")
    ap.add_argument("--lines", type=int, default=12)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--rep", type=float, default=1.1)
    ap.add_argument("--new", type=int, help="longest turn, in tokens (60, or 150 with --long)")
    ap.add_argument("--long", action="store_true", help="let a turn run over several lines")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--pause", action="store_true")
    ap.add_argument("--nudge", action="append", default=[], help="stage direction to slip in (repeatable)")
    ap.add_argument("--every", type=int, default=8, help="turns between nudges")
    ap.add_argument("--ending", help="stage direction slipped in three turns before the end")
    ap.add_argument("--no-guard", action="store_true", help="accept every turn as it comes")
    ap.add_argument("--model", default="Qwen/Qwen3-1.7B-Base")
    args = ap.parse_args()
    args.new = args.new or (150 if args.long else 60)

    cast = []
    for s in args.speakers:
        adapter, _, who = s.partition(":")
        cast.append((adapter, who or adapter.title()))

    torch.manual_seed(args.seed)
    tok, model = lora_author.load(args)
    loaded = []
    for adapter, _ in cast:
        if adapter == "base" or adapter in loaded:
            continue
        folder = lora_author.adapter_dir(adapter)
        if not folder.exists():
            raise SystemExit(f"No adapter in {folder}")
        if loaded:
            model.load_adapter(folder, adapter_name=adapter)
        else:
            model = PeftModel.from_pretrained(model, folder, adapter_name=adapter)
        loaded.append(adapter)
    model.eval()

    # The model often shortens "Ebenezer Scrooge" to "SCROOGE", so stop at short forms too.
    tags = set()
    for _, who in cast:
        full = who.upper()
        words = full.split(",")[0].split()
        tags.update([full, " ".join(words), words[0], words[-1]])
    tags -= {"A", "AN", "THE", "MR", "MR.", "MRS", "MRS.", "MISS"}
    forms = {f for t in tags for f in (t, t.title(), t.lower())}
    stops = [f"\n{f}:" for f in sorted(forms)] if args.long else ["\n"]
    # A line that looks like someone speaking, in any capitals: "Emma:", "Qwen (smiling):",
    # or a misspelling with one right half, such as "Ebenezerey Scrooge:".
    any_name = "|".join(re.escape(t) for t in sorted(tags, key=len, reverse=True))
    speaker = re.compile(
        rf"^[ \t]*(?:(?!(?:class|def|if|for|in|else|while|with)\b)[A-Za-z]+[ ]+)?"
        rf"(?:{any_name})[ \t]*(?:\([^)\n]*\))?[ \t]*:", re.I | re.M)
    names = " and ".join(who for _, who in cast)
    page = [f"A scene between {names}. {args.scene}"]
    print(page[0])

    for i in range(args.lines):
        if args.pause:
            typed = input("[Enter / your line / q] ").strip()
            if typed == "q":
                break
            if typed:
                page.append(typed)
        if args.nudge and i and i % args.every == 0 and (i // args.every) <= len(args.nudge):
            page.append(f"({args.nudge[i // args.every - 1].strip('()')})")
            print(f"\n{page[-1]}", flush=True)
        if args.ending and i == args.lines - 3:
            page.append(f"({args.ending.strip('()')})")
            print(f"\n{page[-1]}", flush=True)
        adapter, who = cast[i % len(cast)]
        prompt = "\n\n".join([page[0], *page[1:][-20:]]) + f"\n\n{who.upper()}:"
        x = tok(prompt, return_tensors="pt").to(lora_author.DEVICE)
        if adapter != "base":
            model.set_adapter(adapter)
        plain = model.disable_adapter() if adapter == "base" and loaded else nullcontext()
        recent = [e.split(":", 1)[-1] for e in page[1:][-8:] if not e.startswith("(")]
        said = gap = None
        with torch.no_grad(), plain:
            for attempt in range(6):  # try again if blank, repeated, or junk
                temp = args.temperature + 0.15 * attempt
                sampling = ({"do_sample": True, "temperature": temp, "top_p": 0.95}
                            if temp > 0 else
                            {"do_sample": False, "temperature": None, "top_p": None, "top_k": None})
                out = model.generate(**x, max_new_tokens=args.new,
                                     repetition_penalty=args.rep + 0.03 * attempt,
                                     pad_token_id=tok.eos_token_id, stop_strings=stops,
                                     tokenizer=tok, **sampling)
                said = tok.decode(out[0, x["input_ids"].shape[1]:], skip_special_tokens=True)
                if args.long:
                    # Drop its own name if it repeats it, then cut where anyone else starts.
                    said = re.sub(rf"^\s*{re.escape(who)}[ \t]*:", "", said, flags=re.I)
                    first, newline, rest = said.partition("\n")
                    found = speaker.search(rest)
                    if found:
                        said = first + newline + rest[:found.start()]
                    if speaker.match(said.lstrip("\n")) and said.startswith("\n"):
                        said = ""
                    # Drop a half-written name left on the last line, such as "QW".
                    head, newline, last = said.rstrip().rpartition("\n")
                    if newline and last.strip() and any(t.startswith(last.strip().upper()) for t in tags):
                        said = head
                    # Keep indentation; note whether it started on a fresh line (as code does).
                    gap = "\n" if said.lstrip(" ").startswith("\n") else " "
                    said = said.strip("\n").rstrip()
                    if gap == " ":
                        said = said.lstrip()
                else:
                    gap, said = " ", said.strip().split("\n")[0].strip()
                said = re.sub(r"https?://\S*|www\.\S*|\S+\.(?:com|net|org)\S*", "", said).rstrip()
                if not said:
                    continue
                why = None if args.no_guard else bad_turn(said, recent)
                if not why:
                    break
                print(f"   (trying again: {why})", flush=True)
        page.append(f"{who.upper()}:{gap}{said or '...'}")
        print(f"\n{page[-1]}", flush=True)

    n = 1
    while Path(f"talk_{n}.md").exists():
        n += 1
    Path(f"talk_{n}.md").write_text("\n\n".join(page) + "\n", "utf-8")
    print(f"\nsaved to talk_{n}.md")


if __name__ == "__main__":
    main()
