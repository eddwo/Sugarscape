"""chat.py - chat with the base model, switching between your adapters.

Keep it next to lora_author.py and ask.py.

  python chat.py              start with the base model
  python chat.py hiawatha     start with an adapter

Each character reads its opening from <name>_prompt.md (base_prompt.md for the
base model). That can be a '## Initialisation' section as used by ask.py, or
just plain text. Type /help inside the chat for the commands.
"""
import argparse
from pathlib import Path

import torch
from peft import PeftModel

import ask
import lora_author

HELP = """  /use NAME     switch character (an adapter name, or base); starts a new chat
  /c TEXT       no Q: or A:, just carry on from TEXT (\\n makes a line break)
  /retry        try the last reply again
  /reset        forget the conversation and re-read the prompt file
  /temp 0.7     temperature (0 = always the likeliest word)
  /rep 1.1      repetition penalty (1 = off)
  /show         show exactly what the model is being given
  /save         save this conversation to a file
  /quit"""


def read_prompt(name):
    path = Path(f"{name}_prompt.md")
    if not path.exists():
        print(f"  (no {path}, so starting with an empty page)")
        return ""
    text = path.read_text("utf-8-sig").strip()
    if any(line.lower().startswith("## init") for line in text.splitlines()):
        text = ask.read_file(path)[0]
    print(f"  (read {path})")
    return text


def found_adapters():
    return sorted(p.parent.name.removeprefix("lora_")
                  for p in Path("runs").glob("lora_*/adapter_config.json"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="?", default="base")
    ap.add_argument("--model", default="Qwen/Qwen3-1.7B-Base")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--rep", type=float, default=1.0, help="repetition penalty")
    ap.add_argument("--new", type=int, default=100, help="longest reply, in tokens")
    ap.add_argument("--cont", type=int, default=150, help="length of a /c continuation")
    ap.add_argument("--turns", type=int, default=12, help="how many past exchanges to keep")
    args = ap.parse_args()

    tok, model = lora_author.load(args)
    adapters = found_adapters()
    for i, a in enumerate(adapters):
        if i == 0:
            model = PeftModel.from_pretrained(model, lora_author.adapter_dir(a), adapter_name=a)
        else:
            model.load_adapter(lora_author.adapter_dir(a), adapter_name=a)
    model.eval()
    names = ["base"] + adapters

    def generate(prompt, new, stop):
        x = tok(prompt, return_tensors="pt").to(lora_author.DEVICE)
        sampling = ({"do_sample": True, "temperature": args.temperature, "top_p": 0.95}
                    if args.temperature > 0 else
                    {"do_sample": False, "temperature": None, "top_p": None, "top_k": None})
        with torch.no_grad():
            kw = dict(**x, max_new_tokens=new, pad_token_id=tok.eos_token_id,
                      repetition_penalty=args.rep, stop_strings=[stop], tokenizer=tok, **sampling)
            if name == "base" and adapters:
                with model.disable_adapter():
                    out = model.generate(**kw)
            else:
                out = model.generate(**kw)
        return tok.decode(out[0, x["input_ids"].shape[1]:], skip_special_tokens=True)

    name, opening, history = "base", "", []

    def switch(new_name):
        nonlocal name, opening, history
        if new_name not in names:
            print(f"  no such character. Choose from: {', '.join(names)}")
            return
        name = new_name
        if name != "base":
            model.set_adapter(name)
        opening, history = read_prompt(name), []
        print(f"  now talking to: {name}")

    def page(entry):
        """Opening + recent exchanges + the new entry."""
        return "\n\n".join(p for p in [opening, *history[-args.turns:], entry] if p)

    def say(kind, text):
        if kind == "Q":
            prompt = page(f"Q: {text}\nA:")
            reply = generate(prompt, args.new, "\n").lstrip().split("\n")[0].split("Q:")[0].strip()
            print(f"{name}> {reply}")
            history.append(f"Q: {text}\nA: {reply}")
        else:
            text = text.replace("\\n", "\n")
            more = generate(page(text), args.cont, "\nQ:").removesuffix("\nQ:").rstrip()
            print(text + more)
            history.append(text + more)

    print(f"  characters: {', '.join(names)}    (/help for commands)")
    switch(args.name if args.name in names else "base")
    last = None
    while True:
        try:
            line = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not line:
            continue
        cmd, _, rest = line.partition(" ")
        rest = rest.strip()
        try:
            if not line.startswith("/"):
                last = ("Q", line)
                say(*last)
            elif cmd == "/quit":
                break
            elif cmd == "/help":
                print(HELP)
            elif cmd == "/use":
                switch(rest)
                last = None
            elif cmd == "/c" and rest:
                last = ("C", rest)
                say(*last)
            elif cmd == "/retry" and last and history:
                history.pop()
                say(*last)
            elif cmd == "/reset":
                switch(name)
                last = None
            elif cmd == "/temp":
                args.temperature = float(rest)
            elif cmd == "/rep":
                args.rep = float(rest)
            elif cmd == "/show":
                print(page("") or "  (empty)")
            elif cmd == "/save":
                n = 1
                while Path(f"chat_{name}_{n}.md").exists():
                    n += 1
                whole = "\n\n".join(p for p in [opening, *history] if p)
                Path(f"chat_{name}_{n}.md").write_text(whole + "\n", "utf-8")
                print(f"  saved to chat_{name}_{n}.md")
            else:
                print(HELP)
        except ValueError as e:
            print(f"  {e}")


if __name__ == "__main__":
    main()
