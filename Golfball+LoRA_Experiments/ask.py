"""ask.py - put the questions in a markdown file to the model, one at a time.

Keep it next to lora_author.py.

  python ask.py TuringTestQuestions.md
  python ask.py TuringTestQuestions.md --adapter hiawatha --temperature 0.7
  python ask.py TuringTestQuestions.md --fresh

The Q:/A: pairs under '## Initialisation' start every prompt. Questions that sit
together (no blank line between them) are one conversation, so "Why?" can see the
question before it. --fresh asks every question on its own instead.

A line starting C: is not a question: the model just carries on from your text,
with no "A:" added. Type \\n inside it where you want a line break.
"""
import argparse
from pathlib import Path

import torch

import lora_author


def read_file(path):
    """Return (opening text, groups of (heading, [(kind, text)]))."""
    opening, groups, current = [], [], []
    section, heading = "", ""

    def close():
        if current:
            groups.append((heading, list(current)))
            current.clear()

    for line in Path(path).read_text("utf-8-sig").splitlines():
        line = line.strip()
        if line.startswith("#"):
            close()
            heading = line.lstrip("# ")
            if line.startswith("## "):
                section = heading.lower()
        elif section.startswith("init"):
            if line.startswith(("Q:", "A:")):
                opening.append(line)
                if line.startswith("A:"):
                    opening.append("")
        elif line.startswith(("Q:", "C:")):
            current.append((line[0], line[2:].strip()))
        else:
            close()
    close()
    return "\n".join(opening).strip(), groups


def generate(model, tok, prompt, new, stop, args):
    x = tok(prompt, return_tensors="pt").to(lora_author.DEVICE)
    sampling = ({"do_sample": True, "temperature": args.temperature, "top_p": 0.95}
                if args.temperature > 0 else
                {"do_sample": False, "temperature": None, "top_p": None, "top_k": None})
    with torch.no_grad():
        out = model.generate(**x, max_new_tokens=new, pad_token_id=tok.eos_token_id,
                             stop_strings=[stop], tokenizer=tok, **sampling)
    return tok.decode(out[0, x["input_ids"].shape[1]:], skip_special_tokens=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--model", default=None)
    ap.add_argument("--adapter", help="e.g. shakespeare; leave out for the base model")
    ap.add_argument("--temperature", type=float, default=0.0, help="0 = always the likeliest word")
    ap.add_argument("--new", type=int, default=60, help="longest answer, in tokens")
    ap.add_argument("--cont", type=int, default=150, help="length of a C: continuation, in tokens")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--fresh", action="store_true", help="no history between questions")
    args = ap.parse_args()
    args.model = args.model or "Qwen/Qwen3-1.7B-Base"

    opening, groups = read_file(args.file)
    torch.manual_seed(args.seed)
    tok, model = lora_author.load(args, args.adapter)
    model.eval()

    name = args.adapter or "base"
    results = [f"# Answers ({name}, temperature {args.temperature})"]
    print(results[0])
    last_heading = None
    for heading, questions in groups:
        if heading != last_heading:
            results.append(f"\n## {heading}")
            print(results[-1])
            last_heading = heading
        results.append("")
        print()
        history = opening
        for kind, text in questions:
            if kind == "Q":
                prompt = f"{history}\n\nQ: {text}\nA:".lstrip()
                # An answer is one line, and must not run on into a new question.
                a = generate(model, tok, prompt, args.new, "\n", args)
                a = a.lstrip().split("\n")[0].split("Q:")[0].strip()
                shown = f"Q: {text}  \nA: {a}  "
                done = f"{prompt} {a}"
            else:
                text = text.replace("\\n", "\n")
                prompt = f"{history}\n\n{text}".lstrip()
                # A continuation may run over several lines; stop if it starts a "Q:".
                more = generate(model, tok, prompt, args.cont, "\nQ:", args)
                more = more.removesuffix("\nQ:").rstrip()
                # Two spaces before each newline keep the line breaks in markdown.
                shown = "\n**C:** " + (text + more).replace("\n", "  \n") + "\n"
                done = prompt + more
            results.append(shown)
            print(shown, flush=True)
            if not args.fresh:
                history = done

    out = Path(f"answers_{name}.md")
    out.write_text("\n".join(results) + "\n", "utf-8")
    print(f"\nsaved to {out}")


if __name__ == "__main__":
    main()
