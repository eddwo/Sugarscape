"""lora_author.py - fit a LoRA "golf ball" to an author on top of a pretrained model.

Keep this next to golfball.py (it reuses data/<author>.txt and the same held-out split).

  python lora_author.py look
  python lora_author.py eval   --author shakespeare
  python lora_author.py train  --author shakespeare --steps 300
  python lora_author.py eval   --author shakespeare --adapter shakespeare
  python lora_author.py sample --adapter shakespeare --prompt "The fog came down upon the town,"
"""
import os

# Stop transformers downloading and running optional "kernel" speed-ups from the Hub:
# during training one of them needs a package (triton) that isn't there on Windows.
os.environ["USE_HUB_KERNELS"] = "NO"

import argparse, math, random, time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, PeftModel, get_peft_model

import golfball

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def adapter_dir(name):
    return Path("runs") / f"lora_{name}"


def load(args, adapter=None):
    tok = AutoTokenizer.from_pretrained(args.model)
    dtype = torch.bfloat16 if DEVICE == "cuda" else torch.float32
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=dtype).to(DEVICE)
    if adapter:
        if not adapter_dir(adapter).exists():
            raise SystemExit(f"No adapter in {adapter_dir(adapter)} - train it first")
        model = PeftModel.from_pretrained(model, adapter_dir(adapter))
    return tok, model


def tokens(tok, text):
    return torch.tensor(tok(text, add_special_tokens=False)["input_ids"])


@torch.no_grad()
def bits_per_char(tok, model, text, window=256):
    model.eval()
    ids = tokens(tok, text)
    bits, chars = 0.0, 0
    for i in range(0, len(ids) - 1, window):
        x = ids[i:i + window].unsqueeze(0).to(DEVICE)
        if x.shape[1] < 2:
            break
        logits = model(input_ids=x, use_cache=False).logits[0, :-1].float()
        bits += torch.nn.functional.cross_entropy(logits, x[0, 1:], reduction="sum").item() / math.log(2)
        chars += len(tok.decode(x[0, 1:]))
    return bits / chars


def look(args):
    """Show what is inside the model, and what LoRA would add."""
    _, model = load(args)
    print(model)
    total = sum(p.numel() for p in model.parameters())
    model = get_peft_model(model, config(args))
    added = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"\noriginal weights: {total:,}\nLoRA weights:     {added:,} ({100 * added / total:.2f}%)")


def config(args):
    return LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.05,
                      target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
                      task_type="CAUSAL_LM")


def evaluate(args):
    _, val = golfball.split(golfball.load_text(args.author))
    tok, model = load(args, args.adapter)
    score = bits_per_char(tok, model, val[:args.eval_chars])
    ball = f"with the {args.adapter} adapter" if args.adapter else "base model, no adapter"
    print(f"{args.author} held-out text, {ball}: {score:.3f} bits per character")


def train(args):
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    train_text, val = golfball.split(golfball.load_text(args.author))
    tok, model = load(args)
    ids = tokens(tok, train_text)
    before = bits_per_char(tok, model, val[:args.eval_chars])
    print(f"before training: {before:.3f} bits per character (held out)")

    model.config.use_cache = False
    model.gradient_checkpointing_enable()   # saves memory, costs some speed
    model.enable_input_require_grads()      # needed when the base is frozen
    model = get_peft_model(model, config(args))
    model.print_trainable_parameters()
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr)

    out, start = adapter_dir(args.author), time.time()
    for step in range(1, args.steps + 1):
        model.train()
        starts = [rng.randrange(len(ids) - args.window) for _ in range(args.batch)]
        x = torch.stack([ids[s:s + args.window] for s in starts]).to(DEVICE)
        loss = model(input_ids=x, labels=x).loss
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad()
        if step % 50 == 0 or step == args.steps:
            score = bits_per_char(tok, model, val[:args.eval_chars])
            mem = f", peak GPU {torch.cuda.max_memory_allocated() / 1e9:.1f} GB" if DEVICE == "cuda" else ""
            print(f"step {step:>5}  held out {score:.3f} bits/char  {time.time() - start:.0f}s{mem}")
            model.save_pretrained(out)
    print(f"adapter saved in {out}")


@torch.no_grad()
def sample(args):
    tok, model = load(args, args.adapter)
    model.eval()
    x = tok(args.prompt, return_tensors="pt").to(DEVICE)

    def show(title):
        torch.manual_seed(args.seed)
        y = model.generate(**x, max_new_tokens=args.new, do_sample=True,
                           temperature=args.temperature, top_p=0.95,
                           pad_token_id=tok.eos_token_id)
        print(f"\n=== {title} ===\n{tok.decode(y[0], skip_special_tokens=True)}")

    if args.adapter:
        with model.disable_adapter():
            show("base model")
        show(f"{args.adapter} adapter")
    else:
        show("base model")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["look", "eval", "train", "sample"])
    ap.add_argument("--model", default="Qwen/Qwen3-1.7B-Base")
    ap.add_argument("--author", default="shakespeare")
    ap.add_argument("--adapter", help="author name of a trained adapter")
    ap.add_argument("--rank", type=int, default=8)
    ap.add_argument("--steps", type=int, default=300)
    ap.add_argument("--batch", type=int, default=2)
    ap.add_argument("--window", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--eval-chars", type=int, default=20_000)
    ap.add_argument("--prompt", default="The fog came down upon the town,")
    ap.add_argument("--new", type=int, default=150)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    # Typing \n inside --prompt gives a real line break (Windows cmd can't pass one).
    args.prompt = args.prompt.replace("\\n", "\n")
    {"look": look, "eval": evaluate, "train": train, "sample": sample}[args.cmd](args)


if __name__ == "__main__":
    main()
