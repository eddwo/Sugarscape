"""roundtable.py - ask every question to several adapters in turn, like a dinner party.

Keep it next to ask.py and lora_author.py. It reads the same question files as ask.py.

  python roundtable.py Austen_TuringTestQuestions.md
  python roundtable.py Austen_TuringTestQuestions.md --guests austen dickens shakespeare hiawatha base
  python roundtable.py Austen_TuringTestQuestions.md --context fresh --temperature 1.1 --seed 58
  python roundtable.py Austen_TuringTestQuestions.md --context past --labels neutral --order rotate

Who can hear whom (--context):
  fresh   each guest sees only the Initialisation and its own earlier answers in the
          group, so it's the same as separate ask.py runs, side by side (the control)
  past    each guest sees everyone's answers to the EARLIER questions in the group,
          but not the other answers to the question being asked now
  shared  each guest sees everything said so far, including the answers just given
          to this question by the guests who spoke before it (the default)
--fresh is a shortcut for --context fresh.

As in ask.py, questions with no blank line between them are one conversation, and
every group starts again from the Initialisation.

Fair comparison: the random seed is reset before EVERY answer, to the same value for
every guest on the same question, so each guest gets the same random draws. (That
also means results won't match an old ask.py run exactly, as ask.py seeds once.)

--order fixed|rotate|shuffle   who speaks first (rotate moves the first speaker along
                               one place each question; shuffle uses the seed)
--labels named|neutral         "Austen:" or "Guest 1:" in front of each answer

It writes roundtable_<context>_<n>.md to read, and the same name .jsonl with every
answer, prompt mode, order and seed, ready for scoring later.
"""
import argparse
import json
import random
from contextlib import nullcontext
from pathlib import Path

import torch
from peft import PeftModel

import lora_author
from ask import read_file


def load_guests(args):
    tok, model = lora_author.load(args)
    loaded = []
    for g in args.guests:
        if g == "base" or g in loaded:
            continue
        folder = lora_author.adapter_dir(g)
        if not folder.exists():
            raise SystemExit(f"No adapter in {folder}")
        if loaded:
            model.load_adapter(folder, adapter_name=g)
        else:
            model = PeftModel.from_pretrained(model, folder, adapter_name=g)
        loaded.append(g)
    model.eval()
    return tok, model, loaded


def answer(tok, model, loaded, guest, prompt, seed, args):
    torch.manual_seed(seed)
    if guest != "base":
        model.set_adapter(guest)
    plain = model.disable_adapter() if guest == "base" and loaded else nullcontext()
    x = tok(prompt, return_tensors="pt").to(lora_author.DEVICE)
    sampling = ({"do_sample": True, "temperature": args.temperature, "top_p": 0.95}
                if args.temperature > 0 else
                {"do_sample": False, "temperature": None, "top_p": None, "top_k": None})
    with torch.no_grad(), plain:
        out = model.generate(**x, max_new_tokens=args.new, pad_token_id=tok.eos_token_id,
                             stop_strings=["\n"], tokenizer=tok, **sampling)
    a = tok.decode(out[0, x["input_ids"].shape[1]:], skip_special_tokens=True)
    # One line only, and never run on into a new question.
    return a.lstrip().split("\n")[0].split("Q:")[0].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--guests", nargs="+", default=["austen", "dickens", "shakespeare", "hiawatha"],
                    help="adapters to ask, in order; 'base' means no adapter")
    ap.add_argument("--context", choices=["fresh", "past", "shared"], default="shared")
    ap.add_argument("--fresh", action="store_true", help="same as --context fresh")
    ap.add_argument("--order", choices=["fixed", "rotate", "shuffle"], default="rotate")
    ap.add_argument("--labels", choices=["named", "neutral"], default="named")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--new", type=int, default=60, help="longest answer, in tokens")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--model", default="Qwen/Qwen3-1.7B-Base")
    args = ap.parse_args()
    if args.fresh:
        args.context = "fresh"

    opening, groups = read_file(args.file)
    tok, model, loaded = load_guests(args)

    label = {g: (g.title() if args.labels == "named" else f"Guest {i + 1}")
             for i, g in enumerate(args.guests)}
    shuffler = random.Random(args.seed)

    title = (f"# Round table ({', '.join(args.guests)}; context {args.context}, "
             f"order {args.order}, labels {args.labels}, temperature {args.temperature}, "
             f"seed {args.seed})")
    md, records = [title], []
    print(title)

    qn = 0
    last_heading = None
    for heading, questions in groups:
        if heading != last_heading:
            md.append(f"\n## {heading}")
            print(md[-1])
            last_heading = heading
        own = {g: opening for g in args.guests}   # fresh: each guest's own history
        table = opening                           # past/shared: the shared page

        for kind, text in questions:
            if kind != "Q":
                continue   # C: continuations aren't part of the round table
            qn += 1
            seed = args.seed * 1000 + qn
            order = list(args.guests)
            if args.order == "rotate":
                k = (qn - 1) % len(order)
                order = order[k:] + order[:k]
            elif args.order == "shuffle":
                shuffler.shuffle(order)

            md.append(f"\n**Q: {text}**  ")
            print(f"\nQ: {text}", flush=True)
            said_now = []   # this question's answers, in speaking order
            for pos, g in enumerate(order):
                if args.context == "fresh":
                    prompt = f"{own[g]}\n\nQ: {text}\nA:".lstrip()
                else:
                    heard = "".join(f"\n{label[o]}: {a}" for o, a in said_now) \
                        if args.context == "shared" else ""
                    prompt = f"{table}\n\nQ: {text}{heard}\n{label[g]}:".lstrip()
                a = answer(tok, model, loaded, g, prompt, seed, args)
                said_now.append((g, a))
                line = f"{label[g]}: {a}"
                md.append(f"- **{label[g]}:** {a}  ")
                print(f"  {line}", flush=True)
                records.append({"q_number": qn, "group": heading, "question": text,
                                "guest": g, "label": label[g], "position": pos + 1,
                                "order": order, "context": args.context,
                                "temperature": args.temperature, "seed": seed, "answer": a})
                if args.context == "fresh":
                    own[g] = f"{prompt} {a}"
            if args.context != "fresh":
                table = f"{table}\n\nQ: {text}" + "".join(
                    f"\n{label[o]}: {a}" for o, a in said_now)

    n = 1
    while Path(f"roundtable_{args.context}_{n}.md").exists():
        n += 1
    base = f"roundtable_{args.context}_{n}"
    Path(f"{base}.md").write_text("\n".join(md) + "\n", "utf-8")
    with open(f"{base}.jsonl", "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\nsaved to {base}.md and {base}.jsonl")


if __name__ == "__main__":
    main()
