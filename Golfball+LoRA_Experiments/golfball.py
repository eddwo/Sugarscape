#!/usr/bin/env python3
"""
golfball.py - Shakespeare and Dickens "golf balls".

Small character-level language models plugged into a real arithmetic coder,
following 3Blue1Brown's "Information theory, part 3".

Commands (run them in this order the first time):

  python golfball.py download          fetch Shakespeare + Dickens from Project Gutenberg
  python golfball.py train             train one golf ball per author (GPU if available)
  python golfball.py table             cross-compression table + authorship attribution
  python golfball.py swap              encode Dickens, decode with Shakespeare, then recover it
  python golfball.py monkey            random keystrokes through the Shakespeare golf ball
  python golfball.py bash              YOU are the monkey: type Y/N live, watch Shakespeare appear
  python golfball.py compress "text"   bits per word under each golf ball, plus the actual codes
  python golfball.py decode YNNY...    turn a code back into text with either golf ball
  python golfball.py grow YNNY...      grow a short seed into a long passage (try --flip 5)
  python golfball.py embed             align word embeddings, find words whose meaning moved
  python golfball.py sweep             the U-curve: model size vs total (Hutter-style) size

  python golfball.py all               download, train, table, swap, monkey, embed

Requirements: torch, numpy, matplotlib (matplotlib only for the plots).
Everything is written to ./data and ./runs next to wherever you run it.
"""

import argparse
import bz2
import gzip
import json
import lzma
import math
import random
import re
import sys
import time
from tracemalloc import start
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

DATA_DIR = Path("data")
RUN_DIR = Path("runs")

# Project Gutenberg ebook numbers.
SOURCES = {
    "shakespeare": {
        100: "The Complete Works of William Shakespeare"
    },
    "dickens": {
        766: "David Copperfield",
        1023: "Bleak House",
        1400: "Great Expectations",
        730: "Oliver Twist",
        98: "A Tale of Two Cities",
        786: "Hard Times",
        46: "A Christmas Carol",
    },
}
# More Dickens, fetched only by 'download --all-dickens' and used only by
# 'embed --all-dickens'. The golf balls always use the trimmed seven above.
EXTRA_DICKENS = {
    580: "The Pickwick Papers",
    967: "Nicholas Nickleby",
    700: "The Old Curiosity Shop",
    917: "Barnaby Rudge",
    968: "Martin Chuzzlewit",
    821: "Dombey and Son",
    963: "Little Dorrit",
    883: "Our Mutual Friend",
    564: "The Mystery of Edwin Drood",
}
SOURCES["austen"] = {
    1342: "Pride and Prejudice",
    158: "Emma",
    161: "Sense and Sensibility",
    141: "Mansfield Park",
    105: "Persuasion",
    121: "Northanger Abbey",
}
SOURCES["hiawatha"] = {
    30795: "The Song of Hiawatha"
}


AUTHORS = list(SOURCES)            # shakespeare, dickens, austen

# A famous opening line per author, used as default messages.
OPENINGS = {
    "shakespeare": "To be, or not to be, that is the question.",
    "dickens": "It was the best of times, it was the worst of times, it was the age of wisdom, "
               "it was the age of foolishness.",
    "austen": "It is a truth universally acknowledged, that a single man in possession of a good "
              "fortune, must be in want of a wife.",
}

# One shared alphabet for both golf balls, so either can decode the other's
# bits: newline plus printable ASCII. Newline doubles as the "start" symbol.
VOCAB = "\n" + "".join(chr(i) for i in range(32, 127))
STOI = {c: i for i, c in enumerate(VOCAB)}
BOS = STOI["\n"]
LN2 = math.log(2)

# name: (n_layer, n_head, n_embd). Parameter counts are printed when built.
SIZES = {
    "xxs": (2, 2, 32),
    "xs": (2, 4, 64),
    "s": (4, 4, 64),      # roughly a 400 KB golf ball at 16 bits per weight
    "m": (4, 4, 128),     # default, about 1.6 MB
    "l": (6, 6, 192),
    "xl": (6, 8, 256),
}

# recommended stdout configuration for UTF-8 encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------

def gutenberg_urls(n):
    """The main site first, then mirrors. Gutenberg asks scripts to use mirrors,
    and the main site often answers automated requests with 503."""
    d = str(n)
    mirror_dir = "/".join(d[:-1]) + f"/{d}" if len(d) > 1 else f"0/{d}"
    urls = [f"https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt",
            f"https://www.gutenberg.org/ebooks/{n}.txt.utf-8"]
    for host in ("https://aleph.pglaf.org", "https://gutenberg.pglaf.org", "https://mirrors.xmission.com/gutenberg"):
        urls += [f"{host}/{mirror_dir}/{n}-0.txt", f"{host}/{mirror_dir}/{n}.txt"]
    return urls


def find_raw(raw_dir, n):
    """Accept the names a browser might save a manual download under."""
    pat = re.compile(rf"^(pg)?{n}(-0)?( ?\(\d+\))?\.txt(\.utf-8)?$", re.I)
    for p in sorted(raw_dir.iterdir()):
        if pat.match(p.name):
            return p
    return None


def strip_gutenberg(text):
    start = re.search(r"\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG[^\n]*", text, re.I)
    if start:
        text = text[start.end():]
    end = re.search(r"\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG", text, re.I)
    if end:
        text = text[:end.start()]
    return text


REPLACEMENTS = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "—": "--", "–": "-", "…": "...", " ": " ", "﻿": "",
}


def normalise(text, unwrap=False):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    for a, b in REPLACEMENTS.items():
        text = text.replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.replace("\t", "    ")
    text = "".join(c for c in text if c == "\n" or 32 <= ord(c) < 127)
    text = re.sub(r"[ ]+\n", "\n", text)
    if unwrap:
        # Prose is hard-wrapped at ~70 columns; join lines within a paragraph.
        text = re.sub(r"(?<=\S)\n(?=\S)", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def fetch(n, path):
    for url in gutenberg_urls(n):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (golfball.py; personal study)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1)
            continue
        if b"PROJECT GUTENBERG" in data[:20000].upper():   # not an error page
            path.write_bytes(data)
            return url
        last = "got a page that isn't the book"
    raise RuntimeError(last)


def title_matches(path, title):
    """Guard against a wrong ebook number: the title should be in the header."""
    head = path.read_text("utf-8", errors="ignore")[:5000].lower()
    key = max(re.findall(r"[a-z]+", title.lower()), key=len)
    return key in head


def download(args):
    DATA_DIR.mkdir(exist_ok=True)
    raw_dir = DATA_DIR / "raw"
    raw_dir.mkdir(exist_ok=True)
    wanted = [(n, t) for books in SOURCES.values() for n, t in books.items()]
    if getattr(args, "all_dickens", False):
        wanted += list(EXTRA_DICKENS.items())
    missing = []
    for n, title in wanted:
        if find_raw(raw_dir, n):
            print(f"  have   {title}")
            continue
        print(f"  fetch  {title} ...", end="", flush=True)
        try:
            url = fetch(n, raw_dir / f"pg{n}.txt")
            print(f" ok ({url.split('/')[2]})")
        except Exception as e:  # noqa: BLE001
            print(f" FAILED ({e})")
            missing.append((n, title))
    for n, title in wanted:
        p = find_raw(raw_dir, n)
        if p and not title_matches(p, title):
            print(f"  WARNING: {p.name} doesn't look like '{title}' - check that file")

    if missing:
        print("\n  Couldn't download these. In your browser, open each page, click 'Plain Text UTF-8',")
        print(f"  and save the file into {raw_dir.resolve()}:")
        for n, title in missing:
            print(f"    https://www.gutenberg.org/ebooks/{n}   {title}")
    if not find_raw(raw_dir, 100) or not any(find_raw(raw_dir, n) for n in SOURCES["dickens"]):
        sys.exit("\n  Need Shakespeare and at least one Dickens novel. Then run 'python golfball.py download' again.")
    if missing:
        print("\n  Carrying on with the novels that are present.")

    def read(n, unwrap):
        p = find_raw(raw_dir, n)
        return normalise(strip_gutenberg(p.read_text("utf-8", errors="ignore")), unwrap=unwrap) if p else None

    # Clean, and cut Dickens down to the same length as Shakespeare so the
    # comparison is fair, taking an equal share from each novel.
    shakes = read(100, False)
    books = [b for b in (read(n, True) for n in SOURCES["dickens"]) if b]
    total = sum(len(b) for b in books)
    trimmed = [b[: int(len(b) * len(shakes) / total)] for b in books] if total > len(shakes) else books
    dickens = "\n\n".join(trimmed)
    (DATA_DIR / "shakespeare.txt").write_text(shakes, "utf-8")
    (DATA_DIR / "dickens.txt").write_text(dickens, "utf-8")
    print(f"\n  shakespeare.txt  {len(shakes):,} characters")
    print(f"  dickens.txt      {len(dickens):,} characters ({len(books)} novels, trimmed to match)")

    # Austen: her six novels together are a little shorter than Shakespeare, so
    # they are used whole rather than trimmed.
    austen = [b for b in (read(n, True) for n in SOURCES["austen"]) if b]
    if austen:
        text = "\n\n".join(austen)
        (DATA_DIR / "austen.txt").write_text(text, "utf-8")
        print(f"  austen.txt       {len(text):,} characters ({len(austen)} novels, untrimmed)")
    else:
        print("  austen.txt       skipped: no Austen novels downloaded")

    hiawatha = read(30795, False)   # False keeps the line breaks
    hiawatha = re.sub(r"[ ]{2,}\d+[ ]*$", "", hiawatha, flags=re.M) # Remove trailing line numbers
    start = hiawatha.index("    Should you ask me")
    end = hiawatha.index("THE SKELETON IN ARMOR.")
    hiawatha = re.sub(r"\[Illustration[^\]]*\]", "", hiawatha[start:end])
    hiawatha = re.sub(r"(?m)^(\s*(\*\s*)+|[IVXL]+\.|[A-Z' \-]+\.)\n", "", hiawatha)
    hiawatha = re.sub(r"\n{3,}", "\n\n", hiawatha)
    if hiawatha:
        (DATA_DIR / "hiawatha.txt").write_text(hiawatha, "utf-8")

    # Every Dickens novel present, untrimmed, for 'embed --all-dickens'.
    extra = [b for b in (read(n, True) for n in EXTRA_DICKENS) if b]
    full = "\n\n".join(books + extra)
    (DATA_DIR / "dickens_full.txt").write_text(full, "utf-8")
    print(f"  dickens_full.txt {len(full):,} characters ({len(books) + len(extra)} novels, untrimmed, for embed --all-dickens)")


def clean_input(text):
    """Clean text typed at the command line the same way the training text was
    cleaned, so curly quotes become straight ones instead of vanishing."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    for a, b in REPLACEMENTS.items():
        text = text.replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return "".join(c for c in text if c in STOI)


def available(size):
    """Authors with a trained golf ball of this size."""
    return [a for a in AUTHORS if ckpt_path(a, size).exists()]


def load_text(author):
    path = DATA_DIR / f"{author}.txt"
    if not path.exists():
        sys.exit(f"{path} not found - run 'python golfball.py download' first")
    return path.read_text("utf-8")


def split(text, chunk=10_000, every=10):
    """Every 10th 10k-character chunk is held out, so validation text is
    spread across all the works rather than being one play or one novel."""
    train, val = [], []
    for i in range(0, len(text), chunk):
        (val if (i // chunk) % every == every - 1 else train).append(text[i:i + chunk])
    return "".join(train), "".join(val)


def encode_text(s):
    return [STOI[c] for c in s if c in STOI]


def decode_ids(ids):
    return "".join(VOCAB[i] for i in ids)


# --------------------------------------------------------------------------
# The golf ball: a tiny GPT
# --------------------------------------------------------------------------

class Block(nn.Module):
    def __init__(self, n_head, n_embd, dropout):
        super().__init__()
        self.n_head = n_head
        self.ln1 = nn.LayerNorm(n_embd)
        self.qkv = nn.Linear(n_embd, 3 * n_embd)
        self.proj = nn.Linear(n_embd, n_embd)
        self.ln2 = nn.LayerNorm(n_embd)
        self.mlp = nn.Sequential(nn.Linear(n_embd, 4 * n_embd), nn.GELU(), nn.Linear(4 * n_embd, n_embd))
        self.drop = nn.Dropout(dropout)
        self.dropout = dropout

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = self.qkv(self.ln1(x)).split(C, dim=2)
        q, k, v = (t.view(B, T, self.n_head, C // self.n_head).transpose(1, 2) for t in (q, k, v))
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True,
                                           dropout_p=self.dropout if self.training else 0.0)
        x = x + self.drop(self.proj(a.transpose(1, 2).reshape(B, T, C)))
        return x + self.drop(self.mlp(self.ln2(x)))


class GolfBall(nn.Module):
    def __init__(self, n_layer, n_head, n_embd, block_size=256, dropout=0.1):
        super().__init__()
        self.config = dict(n_layer=n_layer, n_head=n_head, n_embd=n_embd, block_size=block_size, dropout=dropout)
        self.block_size = block_size
        self.tok = nn.Embedding(len(VOCAB), n_embd)
        self.pos = nn.Embedding(block_size, n_embd)
        self.blocks = nn.Sequential(*[Block(n_head, n_embd, dropout) for _ in range(n_layer)])
        self.ln = nn.LayerNorm(n_embd)
        self.head = nn.Linear(n_embd, len(VOCAB), bias=False)
        self.head.weight = self.tok.weight  # weight tying
        self.drop = nn.Dropout(dropout)
        self.apply(self._init)
        for name, p in self.named_parameters():   # scaled init for residual projections (GPT-2)
            if name.endswith("proj.weight") or name.endswith("mlp.2.weight"):
                nn.init.normal_(p, 0.0, 0.02 / math.sqrt(2 * n_layer))

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, 0.0, 0.02)
        if isinstance(m, nn.Linear) and m.bias is not None:
            nn.init.zeros_(m.bias)

    def forward(self, idx):
        T = idx.shape[1]
        x = self.drop(self.tok(idx) + self.pos(torch.arange(T, device=idx.device)))
        return self.head(self.ln(self.blocks(x)))

    def n_params(self):
        return sum(p.numel() for p in self.parameters())


def pick_device():
    return "cuda" if torch.cuda.is_available() else "cpu"


def ckpt_path(author, size):
    return RUN_DIR / f"{author}_{size}.pt"


def save_ball(model, author, size, stats):
    RUN_DIR.mkdir(exist_ok=True)
    torch.save({"config": model.config, "state": model.state_dict(), "stats": stats}, ckpt_path(author, size))


def load_ball(author, size, device="cpu"):
    path = ckpt_path(author, size)
    if not path.exists():
        sys.exit(f"{path} not found - run 'python golfball.py train --size {size}' first")
    ck = torch.load(path, map_location=device, weights_only=True)
    model = GolfBall(**ck["config"]).to(device)
    model.load_state_dict(ck["state"])
    model.eval()
    return model


def train_ball(author, size, iters, batch=64, lr=None, block_size=256, device=None, quiet=False, seed=1337):
    device = device or pick_device()
    torch.manual_seed(seed)
    train_text, val_text = split(load_text(author))
    tr = torch.tensor(encode_text(train_text), dtype=torch.long, device=device)
    va = torch.tensor(encode_text(val_text), dtype=torch.long, device=device)
    n_layer, n_head, n_embd = SIZES[size]
    model = GolfBall(n_layer, n_head, n_embd, block_size).to(device)
    lr = lr or (2e-3 if n_embd <= 128 else 1e-3)
    n = model.n_params()
    if not quiet:
        print(f"\n[{author} / {size}] {n:,} parameters = {n * 2 / 1024:,.0f} KB golf ball at 16 bits per weight, "
              f"training on {len(tr):,} characters ({device})")
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.1, betas=(0.9, 0.99))
    use_amp = device == "cuda"
    warmup = min(200, iters // 10)

    def batch_of(data):
        ix = torch.randint(len(data) - block_size - 1, (batch,), device=device)
        offs = torch.arange(block_size, device=device)
        return data[ix[:, None] + offs], data[ix[:, None] + offs + 1]

    @torch.no_grad()
    def val_bpc(batches=20):
        model.eval()
        losses = []
        for _ in range(batches):
            x, y = batch_of(va)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=use_amp):
                logits = model(x)
            losses.append(F.cross_entropy(logits.float().view(-1, logits.size(-1)), y.view(-1)).item())
        model.train()
        return sum(losses) / len(losses) / LN2

    t0 = time.time()
    model.train()
    for it in range(iters + 1):
        frac = it / max(1, iters)
        cur_lr = lr * it / warmup if it < warmup else 0.05 * lr + 0.95 * lr * 0.5 * (1 + math.cos(math.pi * frac))
        for g in opt.param_groups:
            g["lr"] = cur_lr
        if it % max(1, iters // 10) == 0 and not quiet:
            print(f"  step {it:5d}  val {val_bpc():.3f} bits/char  ({time.time() - t0:.0f}s)")
        if it == iters:
            break
        x, y = batch_of(tr)
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=use_amp):
            logits = model(x)
        loss = F.cross_entropy(logits.float().view(-1, logits.size(-1)), y.view(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

    model.eval()
    stats = {"params": n, "iters": iters, "train_seconds": time.time() - t0}
    return model, stats


def train(args):
    who = getattr(args, "author", "all")
    authors = AUTHORS if who == "all" else [who]
    for author in authors:
        if not (DATA_DIR / f"{author}.txt").exists():
            print(f"\n  skipping {author}: data/{author}.txt not found (run 'python golfball.py download')")
            continue
        model, stats = train_ball(author, args.size, args.iters)
        save_ball(model, author, args.size, stats)
        print(f"  saved {ckpt_path(author, args.size)}")
        print("  sample: " + sample(model.cpu(), 200).replace("\n", "\n          "))


# --------------------------------------------------------------------------
# Measuring bits
# --------------------------------------------------------------------------

@torch.no_grad()
def char_bits(model, text, device=None, batch=64):
    """Bits the model spends on each character of text (-log2 p), with the
    start symbol as initial context and sliding windows for long text."""
    device = device or next(model.parameters()).device
    ids = [BOS] + encode_text(text)
    n = len(ids) - 1
    B = model.block_size
    starts = [0]
    while starts[-1] + B < n:
        starts.append(starts[-1] + B // 2)
    bits = np.zeros(n)
    for k in range(0, len(starts), batch):
        chunk = starts[k:k + batch]
        xs, ys, lens = [], [], []
        for s in chunk:
            x = ids[s:s + B]
            y = ids[s + 1:s + B + 1]
            lens.append(len(y))
            xs.append(x + [BOS] * (B - len(x)))
            ys.append(y + [0] * (B - len(y)))
        x = torch.tensor(xs, device=device)
        y = torch.tensor(ys, device=device)
        lp = F.log_softmax(model(x).float(), dim=-1)
        tb = (-lp.gather(-1, y[..., None])[..., 0] / LN2).cpu().numpy()
        for j, s in enumerate(chunk):
            first = 0 if s == 0 else B // 2   # only score positions with plenty of context
            bits[s + first:s + lens[j]] = tb[j, first:lens[j]]
    return bits


def baseline_bpc(text):
    raw = text.encode("ascii")
    return {
        "gzip": 8 * len(gzip.compress(raw, 9)) / len(raw),
        "bz2": 8 * len(bz2.compress(raw, 9)) / len(raw),
        "lzma": 8 * len(lzma.compress(raw, preset=9)) / len(raw),
    }


def table(args):
    device = pick_device()
    authors = available(args.size)
    if len(authors) < 2:
        sys.exit(f"Need golf balls of size '{args.size}' for at least two authors; have: {', '.join(authors) or 'none'}")
    balls = {a: load_ball(a, args.size, device) for a in authors}
    vals = {a: split(load_text(a))[1][: args.chars] for a in authors}
    w = max(14, max(len(a) for a in authors) + 6)

    print(f"\nCross-compression: bits per character on held-out text ({args.chars:,} chars each)\n")
    print(f"  {'text':<14}" + "".join(f"{a + ' ball':>{w}}" for a in authors) + f"{'gzip':>9}{'bz2':>9}{'lzma':>9}")
    grid = {}
    for t in authors:
        row = f"  {t:<14}"
        for m in authors:
            grid[t, m] = char_bits(balls[m], vals[t]).mean()
            row += f"{grid[t, m]:>{w}.3f}"
        b = baseline_bpc(vals[t])
        row += f"{b['gzip']:>9.2f}{b['bz2']:>9.2f}{b['lzma']:>9.2f}"
        print(row)
    print("\n  Cost of using the wrong golf ball (extra bits per character, roughly the KL divergence):")
    for t in authors:
        for m in authors:
            if m != t:
                print(f"    {t.title()} text through the {m.title()} ball:".ljust(52)
                      + f"{grid[t, m] - grid[t, t]:+.3f}")

    # Authorship attribution: whichever ball compresses a passage smallest wins.
    print("\nAuthorship attribution - guess the author by which ball needs fewer bits\n")
    rng = random.Random(0)
    for length in (16, 32, 64, 128, 256):
        correct = total = 0
        per_author = {}
        for t in authors:
            v = vals[t]
            passages = [v[i:i + length] for i in (rng.randrange(len(v) - length) for _ in range(300))]
            ids = torch.tensor([[BOS] + encode_text(p)[:-1] for p in passages], device=device)
            tgt = torch.tensor([encode_text(p) for p in passages], device=device)
            with torch.no_grad():
                scores = torch.stack([
                    -F.log_softmax(balls[m](ids).float(), dim=-1).gather(-1, tgt[..., None])[..., 0].sum(1)
                    for m in authors])
            right = int((scores.argmin(0) == authors.index(t)).sum())
            per_author[t] = 100 * right / len(passages)
            correct += right
            total += len(passages)
        detail = ", ".join(f"{a} {per_author[a]:.0f}%" for a in authors)
        print(f"  {length:>4} characters: {100 * correct / total:5.1f}% correct   ({detail})")


# --------------------------------------------------------------------------
# Arithmetic coding (integer version, Witten-Neal-Cleary style)
# --------------------------------------------------------------------------

PRECISION = 32
FULL = 1 << PRECISION
HALF = FULL >> 1
QUARTER = FULL >> 2
FREQ_TOTAL = 1 << 16


class Predictor:
    """Wraps a golf ball so the encoder and decoder see *identical* integer
    frequency tables. It always runs on the CPU, one step at a time, with the
    same context window, because a single differently-rounded probability
    would make the receiver's slices differ from the sender's."""

    def __init__(self, model):
        self.model = model.cpu().float().eval()
        self.B = model.block_size

    @torch.no_grad()
    def cumfreq(self, history):
        ctx = ([BOS] + history)[-self.B:]
        logits = self.model(torch.tensor([ctx]))[0, -1].double()
        p = torch.softmax(logits, dim=-1).numpy()
        f = np.floor(p * (FREQ_TOTAL - len(VOCAB))).astype(np.int64) + 1   # every symbol keeps a sliver
        return np.concatenate([[0], np.cumsum(f)])


class Encoder:
    def __init__(self):
        self.low, self.high, self.pending = 0, FULL - 1, 0
        self.bits = []

    def _emit(self, b):
        self.bits.append(b)
        self.bits.extend([1 - b] * self.pending)
        self.pending = 0

    def encode(self, sym, cum):
        total = int(cum[-1])
        rng = self.high - self.low + 1
        self.high = self.low + rng * int(cum[sym + 1]) // total - 1
        self.low = self.low + rng * int(cum[sym]) // total
        while True:
            if self.high < HALF:
                self._emit(0)
            elif self.low >= HALF:
                self._emit(1)
                self.low -= HALF
                self.high -= HALF
            elif self.low >= QUARTER and self.high < 3 * QUARTER:
                self.pending += 1
                self.low -= QUARTER
                self.high -= QUARTER
            else:
                break
            self.low = 2 * self.low
            self.high = 2 * self.high + 1

    def finish(self):
        self.pending += 1
        self._emit(0 if self.low < QUARTER else 1)
        return self.bits


class Decoder:
    def __init__(self, bits, pad=None):
        """pad(i) supplies bit i once the real bits run out (zeros by default)."""
        self.src, self.pad, self.pos = bits, pad or (lambda i: 0), 0
        self.low, self.high, self.value = 0, FULL - 1, 0
        for _ in range(PRECISION):
            self.value = 2 * self.value + self._next()

    def _next(self):
        b = self.src[self.pos] if self.pos < len(self.src) else self.pad(self.pos)
        self.pos += 1
        return b

    def decode(self, cum):
        total = int(cum[-1])
        rng = self.high - self.low + 1
        scaled = ((self.value - self.low + 1) * total - 1) // rng
        sym = int(np.searchsorted(cum, scaled, side="right")) - 1
        self.high = self.low + rng * int(cum[sym + 1]) // total - 1
        self.low = self.low + rng * int(cum[sym]) // total
        while True:
            if self.high < HALF:
                pass
            elif self.low >= HALF:
                self.value -= HALF
                self.low -= HALF
                self.high -= HALF
            elif self.low >= QUARTER and self.high < 3 * QUARTER:
                self.value -= QUARTER
                self.low -= QUARTER
                self.high -= QUARTER
            else:
                break
            self.low = 2 * self.low
            self.high = 2 * self.high + 1
            self.value = 2 * self.value + self._next()
        return sym


def compress_text(pred, text):
    ids = encode_text(text)
    enc = Encoder()
    for i, s in enumerate(ids):
        enc.encode(s, pred.cumfreq(ids[:i]))
    return enc.finish(), len(ids)


def decompress_bits(pred, bits, n_chars, pad=None):
    dec = Decoder(bits, pad)
    out = []
    for _ in range(n_chars):
        out.append(dec.decode(pred.cumfreq(out)))
    return decode_ids(out)


def hide(pred, secret_bits, rng, extra=60):
    """Steganography: treat the secret bits as keystrokes for this golf ball,
    and keep typing until the text alone pins down every secret bit.
    A shadow encoder runs alongside; once it has emitted len(secret_bits)
    bits, re-compressing the cover text is guaranteed to reproduce them."""
    dec = Decoder(secret_bits, pad=lambda i: rng.getrandbits(1))
    shadow = Encoder()
    out = []
    after = 0
    while True:
        if len(shadow.bits) >= len(secret_bits):
            # Every secret bit is pinned down; type on to a natural stopping point.
            after += 1
            if (after > 1 and VOCAB[out[-1]] in ".!?\n") or after > extra:
                break
        cum = pred.cumfreq(out)
        s = dec.decode(cum)
        shadow.encode(s, cum)
        out.append(s)
    return decode_ids(out)


def sample(model, n, seed=0):
    pred = Predictor(model)
    rng = random.Random(seed)
    return decompress_bits(pred, [], n, pad=lambda i: rng.getrandbits(1))


def bits_str(bits, width=64):
    s = "".join(map(str, bits))
    return "\n    ".join(s[i:i + width] for i in range(0, len(s), width))


def show(label, text):
    print(f"  {label}:")
    print("    " + text.strip().replace("\n", "\n    "))


# --------------------------------------------------------------------------
# Demos
# --------------------------------------------------------------------------

def swap(args):
    src, dst = getattr(args, "sender", "dickens"), getattr(args, "receiver", "shakespeare")
    if src == dst:
        sys.exit("--from and --to must be different authors.")
    S, R = src.title(), dst.title()
    send = Predictor(load_ball(src, args.size))
    recv = Predictor(load_ball(dst, args.size))
    message = clean_input(args.text) if args.text else OPENINGS[src]
    print(f"\n1. The sender compresses a message with the {S.upper()} golf ball\n")
    show("message", message)
    bits, n = compress_text(send, message)
    print(f"\n  {len(bits)} bits for {n} characters = {len(bits) / n:.2f} bits/char "
          f"(plain ASCII would be {8 * n})")
    print("    " + bits_str(bits))

    print(f"\n2. The receiver has the wrong golf ball and decodes with {R.upper()}\n")
    wrong = decompress_bits(recv, bits, n)
    same = next((i for i, (a, b) in enumerate(zip(message, wrong)) if a != b), min(len(message), len(wrong)))
    show("what comes out", wrong)
    print(f"\n  The first {same} character(s) survived, then the two balls sliced the interval differently.")

    print(f"\n3. ...but nothing was lost. Hide the bits in {R}, then recover them\n")
    cover = hide(recv, bits, random.Random(args.seed))
    show(f"cover text (typed by the {R} ball, driven by the {S} bits)", cover)
    recovered_bits, _ = compress_text(recv, cover)
    recovered_bits = recovered_bits[:len(bits)]
    print(f"\n  Re-compressing the cover text with the {R} ball gives back the first "
          f"{len(bits)} bits: {'identical' if recovered_bits == bits else 'DIFFERENT (bug!)'}")
    back = decompress_bits(send, recovered_bits, n)
    show(f"decoded with the {S} ball", back)
    print(f"\n  Round trip {'exact' if back == message else 'FAILED'}. The meaning was in the bits + ball pair, "
          f"not in either alone.")


def monkey(args):
    who = getattr(args, "author", "shakespeare")
    pred = Predictor(load_ball(who, args.size))
    rng = random.Random(args.seed)
    n = args.chars
    print("\nA monkey bashing the Y (1) and N (0) keys at random...\n")
    keystrokes = [rng.getrandbits(1) for _ in range(64)]
    print("    keystrokes: " + "".join("Y" if b else "N" for b in keystrokes) + " ...\n")
    show(f"through the {who.title()} golf ball", decompress_bits(pred, keystrokes, n, pad=lambda i: rng.getrandbits(1)))
    print()
    show("the same monkey with no golf ball (every key equally likely)",
         "".join(rng.choice(VOCAB[1:] + " " * 15) for _ in range(n)))
    print()
    asleep = decompress_bits(pred, [], 120, pad=lambda i: 0)
    label = "the monkey fell asleep on the N key (all zeros = the far left of the number line)"
    if len(set(asleep)) == 1:
        show(label, f"{len(asleep)} x {asleep[0]!r} - the leftmost symbol, chosen every time, "
                    f"so the typewriter just feeds blank paper")
    else:
        show(label, repr(asleep))


def determined_text(pred, bits, cache, limit=1_000_000):
    """The characters fixed by the bits typed so far: every number that starts
    with these bits decodes to the same prefix, so decode the lowest (pad 0s)
    and highest (pad 1s) completions together and keep what they agree on."""
    lo, hi = Decoder(bits, lambda i: 0), Decoder(bits, lambda i: 1)
    out = []
    while len(out) < limit:   # limit only guards against a runaway; real output stops when lo and hi disagree
        if len(out) not in cache:
            cache[len(out)] = pred.cumfreq(out)
        cum = cache[len(out)]
        a, b = lo.decode(cum), hi.decode(cum)
        if a != b:
            break
        out.append(a)
    return decode_ids(out)


def read_key():
    """One keypress, without waiting for Enter."""
    try:
        import msvcrt  # Windows
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):   # arrow / function keys send two codes
            msvcrt.getwch()
            return ""
        return ch
    except ImportError:
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def bash(args):
    pred = Predictor(load_ball(args.author, args.size))
    print(f"\nYou are the monkey. The {args.author.title()} golf ball is fitted.")
    if args.any_key:
        print("Bash ANY keys: each keypress becomes one bit (its character code, odd = 1, even = 0).")
    else:
        print("Press Y for 1 and N for 0.")
    print("Characters appear as soon as your bits pin them down. Esc or Ctrl+C to stop.\n")
    keys = iter(args.keys) if args.keys is not None else None   # scripted keys, for testing
    bits, cache, shown = [], {}, ""
    try:
        while True:
            ch = next(keys, "\x1b") if keys is not None else read_key()
            if ch in ("\x1b", "\x03"):
                break
            if args.any_key:
                if not ch:
                    continue
                bits.append(ord(ch) & 1)
            elif ch.lower() in ("y", "1"):
                bits.append(1)
            elif ch.lower() in ("n", "0"):
                bits.append(0)
            else:
                continue
            text = determined_text(pred, bits, cache, limit=len(shown) + 2000)
            print(text[len(shown):], end="", flush=True)
            shown = text
    except KeyboardInterrupt:
        pass
    n = len(shown)
    print(f"\n\n  {len(bits)} keystrokes gave {n} characters"
          + (f" = {len(bits) / n:.2f} bits per character" if n else "") + ".")
    if args.keys is not None:
        return shown, bits


def compress_cmd(args):
    raw = args.text or OPENINGS["shakespeare"]
    text = clean_input(raw)
    authors = available(args.size)
    if not authors:
        sys.exit(f"No golf balls of size '{args.size}' yet - run 'python golfball.py train --size {args.size}' first")
    balls = {a: load_ball(a, args.size, pick_device()) for a in authors}
    per = {a: char_bits(balls[a], text) for a in authors}
    if text != raw:
        print("\n  (curly quotes and other characters outside the golf ball's alphabet were converted or dropped)")
    print(f'\n  "{text}"\n')
    w = max(12, max(len(a) for a in authors) + 2)
    print(f"  {'':<20}" + "".join(f"{a.title():>{w}}" for a in authors))
    for m in re.finditer(r"\S+\s*", text):
        a, b = m.start(), m.end()
        print(f"  {m.group().strip():<20}" + "".join(f"{per[x][a:b].sum():>{w}.1f}" for x in authors))
    print(f"  {'TOTAL bits':<20}" + "".join(f"{per[x].sum():>{w}.1f}" for x in authors))
    print(f"  {'bits per char':<20}" + "".join(f"{per[x].mean():>{w}.2f}" for x in authors))
    codes = {a: compress_text(Predictor(balls[a]), text) for a in authors}
    print(f"  {'real coder output':<20}" + "".join(f"{len(codes[x][0]):>{w}}" for x in authors)
          + f"   (ASCII: {8 * len(text)})")
    for a in authors:
        bits, n = codes[a]
        yn = "".join("Y" if b else "N" for b in bits)
        print(f"\n  {a.title()} ball: {len(bits)} bits for {n} characters")
        print("    Y/N:      " + "\n              ".join(yn[i:i + 64] for i in range(0, len(yn), 64)))
        print(f"    integer:  {int(yn.replace('Y', '1').replace('N', '0'), 2)}   ({len(bits)} bits, so leading zeros count)")
        from decimal import Decimal, getcontext
        getcontext().prec = 40
        point = Decimal(int(yn.replace('Y', '1').replace('N', '0'), 2)) / (Decimal(2) ** len(bits))
        print(f"    number:   {point:.30f}...  (the point on the number line, as in the video)")
        size = "" if args.size == "m" else f" --size {args.size}"
        print(f"    decode:   python golfball.py decode {yn} --author {a}{size}")


def parse_code(code, bits_len=None):
    """A Y/N string, a 0/1 string, or an integer plus its length in bits -> list of bits."""
    code = code.strip().replace(" ", "")
    if bits_len is not None:
        if not code.isdigit():
            sys.exit("With --bits, give the code as an integer.")
        n = int(code)
        if n.bit_length() > bits_len:
            sys.exit(f"{n} needs {n.bit_length()} bits, more than --bits {bits_len}.")
        return [int(c) for c in format(n, f"0{bits_len}b")]
    if code and set(code.upper()) <= {"Y", "N"}:
        return [1 if c == "Y" else 0 for c in code.upper()]
    if code and set(code) <= {"0", "1"}:
        return [int(c) for c in code]
    sys.exit("Give a Y/N string, a 0/1 string, or an integer with --bits (its length in bits).")


def yn(bits, flipped=()):
    """Bits as Y/N, with flipped positions in lower case so they stand out."""
    return "".join(("y" if b else "n") if i in flipped else ("Y" if b else "N") for i, b in enumerate(bits))


def grow_cmd(args):
    """Grow a short seed into a long passage: the seed's bits are fed in first,
    then looped (or used to seed a random stream) for as long as needed."""
    pred = Predictor(load_ball(args.author, args.size))
    if args.text:
        seed_text = clean_input(args.text)
        bits, n = compress_text(pred, seed_text)
        print(f'\n  Seed text "{seed_text}" compressed by the {args.author.title()} ball to {len(bits)} bits.')
    elif args.code:
        bits = parse_code(args.code, args.bits)
        print(f"\n  Seed: {len(bits)} bits.")
    else:
        sys.exit('Give a seed: a Y/N code, or --text "some words" to compress first.')

    def padder(seed_bits):
        if args.pad == "loop":
            return lambda i: seed_bits[i % len(seed_bits)]
        rng = random.Random("".join(map(str, seed_bits)))   # same seed bits -> same stream, every time
        return lambda i: rng.getrandbits(1)

    flips = sorted({int(f) - 1 for f in args.flip.split(",")}) if args.flip else []
    for f in flips:
        if not 0 <= f < len(bits):
            sys.exit(f"--flip positions run from 1 to {len(bits)}.")

    what = "looped" if args.pad == "loop" else "used to seed a random stream"
    print(f"  After the seed runs out, its bits are {what}. Growing {args.chars} characters...\n")
    print("    seed:   " + yn(bits))
    text = decompress_bits(pred, bits, args.chars, pad=padder(bits))
    if not flips:
        print("\n    " + text.replace("\n", "\n    "))
        return

    other = list(bits)
    for f in flips:
        other[f] ^= 1
    print("    flip:   " + yn(other, set(flips)) + f"   (bit{'s' if len(flips) > 1 else ''} "
          + ", ".join(str(f + 1) for f in flips) + " changed, shown in lower case)")
    text2 = decompress_bits(pred, other, args.chars, pad=padder(other))
    same = next((i for i, (a, b) in enumerate(zip(text, text2)) if a != b), min(len(text), len(text2)))
    print(f"\n  The two versions agree for {same} characters, then diverge at the >>> mark.\n")
    for label, t in (("ORIGINAL", text), ("FLIPPED", text2)):
        marked = t[:same] + " >>> " + t[same:]
        print(f"  {label}:")
        print("    " + marked.replace("\n", "\n    ") + "\n")


def decode_cmd(args):
    """Turn a code from 'compress' back into text with the chosen golf ball."""
    bits = parse_code(args.code, args.bits)
    pred = Predictor(load_ball(args.author, args.size))
    if args.chars:
        text = decompress_bits(pred, bits, args.chars)
        note = f"{args.chars} characters, as asked"
    else:
        text = determined_text(pred, bits, {})
        note = ("every character these bits pin down; the coder's last bits fix the whole message, "
                "and occasionally a near-certain character or two after it")
    print(f"\n  {len(bits)} bits through the {args.author.title()} ball ({note}):\n")
    print("    " + text.replace("\n", "\n    "))


# --------------------------------------------------------------------------
# Word embeddings: PPMI + SVD, then orthogonal Procrustes alignment
# --------------------------------------------------------------------------

# Shakespeare's leading-apostrophe elisions ('tis, 'twas, ...) count as words.
ELISIONS = r"'(?:tis|twas|twere|twill|twould|gainst|em|tween|twixt|scape|mongst)\b"
WORD = re.compile(ELISIONS + r"|[a-z]+(?:'[a-z]+)*")


def words_of(text):
    """Lower-case words, keeping contractions whole (don't, won't, o'er,
    thou'lt) but splitting off 's, which is ambiguous between a possessive
    (king's) and 'is' (it's), so that "king's" still counts as "king"."""
    out = []
    for w in WORD.findall(text.lower()):
        if w.endswith("'s") and len(w) > 2:
            out += [w[:-2], "'s"]
        else:
            out.append(w)
    return out


def embed_corpus(words, vocab, window=4, dims=100, device="cpu"):
    idx = {w: i for i, w in enumerate(vocab)}
    ids = np.array([idx.get(w, -1) for w in words])
    V = len(vocab)
    M = np.zeros(V * V, dtype=np.float64)
    for k in range(1, window + 1):
        a, b = ids[:-k], ids[k:]
        keep = (a >= 0) & (b >= 0)
        a, b = a[keep], b[keep]
        M += np.bincount(a * V + b, minlength=V * V) + np.bincount(b * V + a, minlength=V * V)
    M = M.reshape(V, V).astype(np.float32)
    # Positive pointwise mutual information, with context smoothing (alpha 0.75).
    total = M.sum()
    pw = M.sum(1) / total
    pc = M.sum(0) ** 0.75
    pc /= pc.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log((M / total) / (pw[:, None] * pc[None, :]))
    ppmi = torch.tensor(np.maximum(np.nan_to_num(pmi, nan=0.0, neginf=0.0), 0.0), device=device)
    del M, pmi
    U, S, _ = torch.svd_lowrank(ppmi, q=dims, niter=6)
    return (U * S.sqrt()).cpu().numpy()


def unit(E):
    E = E - E.mean(0)
    return E / (np.linalg.norm(E, axis=1, keepdims=True) + 1e-9)


def neighbours(E, vocab, w, k=8):
    i = vocab.index(w)
    sims = E @ E[i]
    order = np.argsort(-sims)
    return [vocab[j] for j in order if j != i][:k]


def analogy(E, vocab, a, b, c, exclude=True):
    """a - b + c, e.g. king - man + woman."""
    if not all(x in vocab for x in (a, b, c)):
        return None
    ix = {w: i for i, w in enumerate(vocab)}
    v = E[ix[a]] - E[ix[b]] + E[ix[c]]
    sims = E @ (v / np.linalg.norm(v))
    for j in np.argsort(-sims):
        if not exclude or vocab[j] not in (a, b, c):
            return vocab[j]


def frequency_trend(freq, shift, bins=15):
    """Typical shift (median) and spread (scaled MAD) for words of similar
    frequency, from equal-count bins in log-frequency, interpolated."""
    lf = np.log10(freq)
    edges = np.quantile(lf, np.linspace(0, 1, bins + 1))
    xs, med, mad = [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (lf >= lo) & (lf <= hi)
        if m.sum() < 5:
            continue
        md = np.median(shift[m])
        xs.append(np.median(lf[m]))
        med.append(md)
        mad.append(1.4826 * np.median(np.abs(shift[m] - md)))
    expected = np.interp(lf, xs, med)
    spread = np.maximum(np.interp(lf, xs, mad), 1e-3)
    return expected, spread, (10 ** np.array(xs), np.array(med), np.array(mad))


def place_labels(fig, ax, items, fontsize=8, avoid=()):
    """Label points without overlaps: try offsets further and further away,
    most important label first, with a thin leader line when moved."""
    from matplotlib.text import Text
    renderer = fig.canvas.get_renderer()
    placed = list(avoid)
    offsets = [(4, 2)] + [(4, d * s) for d in range(9, 90, 9) for s in (1, -1)]
    for x, y, text in items:
        for dx, dy in offsets:
            ann = ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=fontsize,
                              arrowprops=None if dy == 2 else dict(arrowstyle="-", lw=0.4, color="#999"))
            ann.update_positions(renderer)
            bb = Text.get_window_extent(ann, renderer).expanded(1.04, 1.2)
            if not any(bb.overlaps(p) for p in placed):
                placed.append(bb)
                break
            ann.remove()


def embed(args):
    device = pick_device()
    pair = [x.strip() for x in args.pair.split(",")]
    if len(pair) != 2 or pair[0] == pair[1] or not set(pair) <= set(AUTHORS):
        sys.exit(f"--pair needs two different authors from: {', '.join(AUTHORS)}")
    p0, p1 = pair
    N0, N1 = p0.title(), p1.title()
    texts = {}
    for a in pair:
        if a == "dickens" and args.all_dickens:
            full = DATA_DIR / "dickens_full.txt"
            if not full.exists():
                sys.exit(f"{full} not found - run 'python golfball.py download --all-dickens' first")
            texts[a] = full.read_text("utf-8")
        else:
            texts[a] = load_text(a)
    all_d = args.all_dickens and "dickens" in pair
    words = {a: words_of(texts[a]) for a in pair}
    counts = {a: Counter(words[a]) for a in pair}
    vocabs, spaces = {}, {}
    print(f"  settings: vocab {args.vocab}, window {args.window}, dims {args.dims}, min count {args.min_count}"
          f"{', all Dickens novels' if all_d else ''}")
    for a in pair:
        vocabs[a] = [w for w, c in counts[a].most_common(args.vocab) if c >= args.min_count]
        print(f"  {a}: {len(words[a]):,} words, embedding the top {len(vocabs[a]):,}")
        spaces[a] = unit(embed_corpus(words[a], vocabs[a], args.window, args.dims, device))

    S, D = spaces[p0], spaces[p1]
    vS, vD = vocabs[p0], vocabs[p1]
    setD = set(vD)
    shared = [w for w in vS if w in setD and w != "'s"]
    iS = {w: i for i, w in enumerate(vS)}
    iD = {w: i for i, w in enumerate(vD)}
    A = S[[iS[w] for w in shared]]
    Bm = D[[iD[w] for w in shared]]
    # Orthogonal Procrustes: the rotation R minimising |A R - B|.
    U, _, Vt = np.linalg.svd(A.T @ Bm)
    S_rot = unit(S @ (U @ Vt))
    A = S_rot[[iS[w] for w in shared]]
    cos = (A * Bm).sum(1) / (np.linalg.norm(A, axis=1) * np.linalg.norm(Bm, axis=1))
    freq = np.array([min(counts[p0][w], counts[p1][w]) for w in shared])
    shift = 1 - cos
    expected, spread, trend = frequency_trend(freq, shift)
    z = (shift - expected) / spread
    pos = {w: i for i, w in enumerate(shared)}
    print(f"\n  {len(shared):,} words shared by both, aligned with one rotation. Mean cosine after alignment: {cos.mean():.3f}")

    def uses(w):
        return f"{counts[p0][w]:>5}/{counts[p1][w]:<5}"

    frequent = [i for i in range(len(shared)) if freq[i] >= args.min_freq]
    print(f"\n  Most MOVED for their frequency, among words used at least {args.min_freq} times by both.")
    print("  (z = how many typical spreads above the usual shift for words that common)\n")
    print(f"    {'word':<14}{'z':>6}{'shift':>8}{'usual':>8}   uses {N0[0]}/{N1[0]}")
    for i in sorted(frequent, key=lambda i: -z[i])[:args.top]:
        print(f"    {shared[i]:<14}{z[i]:>6.1f}{shift[i]:>8.2f}{expected[i]:>8.2f}   {uses(shared[i])}")
    print("\n  Most STABLE (lowest raw shift):")
    print("    " + ", ".join(shared[i] for i in sorted(frequent, key=lambda i: shift[i])[:30]))

    spot = [w.strip() for w in args.words.split(",") if w.strip()]
    print("\n  Spotlight words - nearest neighbours in each author's space:")
    for w in spot:
        if w in pos:
            j = pos[w]
            print(f"\n    {w}  (shift {shift[j]:.2f}, z {z[j]:+.1f}, uses {N0[0]}/{N1[0]} {counts[p0][w]}/{counts[p1][w]})")
            print(f"      {N0 + ':':<13}" + ", ".join(neighbours(S_rot, vS, w)))
            print(f"      {N1 + ':':<13}" + ", ".join(neighbours(D, vD, w)))
        else:
            print(f"\n    {w}  (not in both vocabularies - try a larger --vocab or smaller --min-count)")

    print("\n  Analogies (a - b + c), with and without excluding the input words:")
    for a, b, c in [("king", "man", "woman"), ("lord", "man", "woman"), ("he", "him", "her"), ("father", "son", "daughter")]:
        for name, E, v in ((N0, S_rot, vS), (N1, D, vD)):
            r1, r2 = analogy(E, v, a, b, c, True), analogy(E, v, a, b, c, False)
            if r1:
                print(f"    {name:<12} {a} - {b} + {c} = {r1:<12} (without exclusion: {r2})")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n  (pip install matplotlib for the plot)")
        return
    RUN_DIR.mkdir(exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))
    tx, tmed, tmad = trend
    tx = np.concatenate([[freq.min()], tx, [freq.max()]])   # carry the trend to both edges
    tmed = np.concatenate([[tmed[0]], tmed, [tmed[-1]]])
    tmad = np.concatenate([[tmad[0]], tmad, [tmad[-1]]])
    ax1.scatter(freq, shift, s=6, alpha=0.3, color="#4a6fa5", edgecolors="none")
    ax1.plot(tx, tmed, color="#c0392b", lw=1.5, label="usual shift for that frequency")
    ax1.fill_between(tx, tmed - tmad, tmed + tmad, color="#c0392b", alpha=0.12, lw=0, label="typical spread")
    ax1.set_ylabel("shift after alignment (1 - cosine)")
    ax1.set_title("Raw shift: rare words are noisy")
    legend = ax1.legend(frameon=False, loc="lower left", fontsize=8)
    ax2.scatter(freq, z, s=6, alpha=0.3, color="#4a6fa5", edgecolors="none")
    ax2.axhline(0, color="#c0392b", lw=1)
    ax2.set_ylabel("shift relative to words of similar frequency (z)")
    ax2.set_title("Adjusted for frequency: what really moved")
    for ax in (ax1, ax2):
        ax.set_xscale("log")
        ax.set_xlabel("uses in the rarer of the two corpora (log scale)")
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"{N0} vs {N1}: how far each word moved" + (" (all Dickens novels)" if all_d else ""))
    fig.tight_layout()
    fig.canvas.draw()
    top = sorted(frequent, key=lambda i: -z[i])[:args.top]
    low = sorted(frequent, key=lambda i: shift[i])[:6]
    spot_i = [pos[w] for w in spot if w in pos]
    place_labels(fig, ax1, [(freq[i], shift[i], shared[i]) for i in dict.fromkeys(spot_i + top[:10] + low)],
                 avoid=[legend.get_window_extent(fig.canvas.get_renderer())])
    place_labels(fig, ax2, [(freq[i], z[i], shared[i]) for i in dict.fromkeys(top + spot_i)])
    name = "embedding_shift" if pair == ["shakespeare", "dickens"] else f"embedding_shift_{p0}_{p1}"
    out = RUN_DIR / (name + ("_all_dickens" if all_d else "") + ".png")
    fig.savefig(out, dpi=150)
    print(f"\n  plot saved to {out}")


# --------------------------------------------------------------------------
# The U-curve
# --------------------------------------------------------------------------

def sweep(args):
    author = args.author
    text = load_text(author)
    _, val = split(text)
    val = val[: args.chars]
    N = len(text)
    base = baseline_bpc(text)
    results = []
    for size in args.sizes.split(","):
        model, stats = train_ball(author, size, args.iters)
        bpc = char_bits(model, val).mean()
        model_bytes = stats["params"] * 2
        data_bytes = bpc * N / 8
        results.append(dict(size=size, params=stats["params"], bpc=float(bpc),
                            model_bytes=model_bytes, data_bytes=data_bytes, total_bytes=model_bytes + data_bytes))
        print(f"  -> {size}: {bpc:.3f} bits/char; ball {model_bytes / 1e6:.2f} MB + data {data_bytes / 1e6:.2f} MB "
              f"= {(model_bytes + data_bytes) / 1e6:.2f} MB")
    RUN_DIR.mkdir(exist_ok=True)
    (RUN_DIR / f"sweep_{author}.json").write_text(json.dumps({"results": results, "baselines_bpc": base, "chars": N}, indent=2))

    print(f"\n  {author}: {N:,} characters. Baselines for the whole text:")
    for k, v in base.items():
        print(f"    {k:<5} {v:.2f} bits/char = {v * N / 8 / 1e6:.2f} MB")
    print(f"\n  {'size':<6}{'params':>12}{'bits/char':>11}{'ball MB':>10}{'data MB':>10}{'TOTAL MB':>10}")
    for r in results:
        print(f"  {r['size']:<6}{r['params']:>12,}{r['bpc']:>11.3f}{r['model_bytes'] / 1e6:>10.2f}"
              f"{r['data_bytes'] / 1e6:>10.2f}{r['total_bytes'] / 1e6:>10.2f}")
    best = min(results, key=lambda r: r["total_bytes"])
    print(f"\n  Smallest total: '{best['size']}' with {best['params']:,} parameters.")
    print("  (Data size uses held-out bits/char, so the ball can't win by memorising.)")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    p = [r["params"] for r in results]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.plot(p, [r["total_bytes"] / 1e6 for r in results], "o-", color="#c0392b", label="golf ball + compressed text")
    ax.plot(p, [r["data_bytes"] / 1e6 for r in results], "o--", color="#4a6fa5", label="compressed text only")
    ax.plot(p, [r["model_bytes"] / 1e6 for r in results], "o:", color="#7f8c8d", label="golf ball only (16-bit)")
    for j, (k, v) in enumerate(sorted(base.items(), key=lambda kv: kv[1])):
        mb = v * N / 8 / 1e6
        ax.axhline(mb, color="#999", lw=0.8)
        # lowest label sits under its line, the rest above, so close lines don't collide
        ax.text(p[-1], mb, f"{k} {mb:.2f} MB ", ha="right", va="top" if j == 0 else "bottom",
                fontsize=8, color="#666")
    ax.set_xscale("log")
    ax.set_xlabel("parameters")
    ax.set_ylabel("MB")
    ax.set_title(f"How small can a {author.title()} golf ball be?")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = RUN_DIR / f"sweep_{author}.png"
    fig.savefig(out, dpi=150)
    print(f"  plot saved to {out}")


# --------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, **kw):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        p.add_argument("--size", default="m", choices=SIZES)
        p.add_argument("--seed", type=int, default=0)
        for k, v in kw.items():
            p.add_argument(f"--{k.replace('_', '-')}", **v)
        return p

    add("download", download, all_dickens=dict(action="store_true",
        help="also fetch nine more Dickens novels (used only by embed --all-dickens)"))
    add("train", train, iters=dict(type=int, default=6000),
        author=dict(default="all", choices=["all"] + AUTHORS, help="train one author, or all (default)"))
    add("table", table, chars=dict(type=int, default=200_000))
    add("swap", swap, text=dict(default=None),
        **{"from": dict(dest="sender", default="dickens", choices=AUTHORS, help="the sender's golf ball"),
           "to": dict(dest="receiver", default="shakespeare", choices=AUTHORS, help="the receiver's (wrong) golf ball")})
    add("monkey", monkey, chars=dict(type=int, default=400),
        author=dict(default="shakespeare", choices=AUTHORS, help="which golf ball the monkey types through"))
    p = add("decode", decode_cmd, author=dict(default="shakespeare", choices=AUTHORS, help="which golf ball decodes"),
            chars=dict(type=int, default=None, help="characters to decode (default: all the bits determine)"),
            bits=dict(type=int, default=None, help="bit length, when the code is given as an integer"))
    p.add_argument("code", help="Y/N string, 0/1 string, or integer (with --bits)")
    p = add("grow", grow_cmd, author=dict(default="shakespeare", choices=AUTHORS, help="which golf ball to use"),
            text=dict(default=None, help="seed text, compressed by the ball first"),
            bits=dict(type=int, default=None, help="bit length, when the seed code is an integer"),
            chars=dict(type=int, default=600, help="how many characters to grow"),
            pad=dict(default="loop", choices=["loop", "random"],
                     help="after the seed: loop its bits (default), or use them to seed a random stream"),
            flip=dict(default=None, help="bit positions to flip (from 1), comma-separated; shows both versions"))
    p.add_argument("code", nargs="?", default=None, help="seed as a Y/N string, 0/1 string, or integer (with --bits)")
    p = add("compress", compress_cmd)
    p.add_argument("text", nargs="?", default=None)
    add("bash", bash, author=dict(default="shakespeare", choices=AUTHORS, help="which golf ball to fit"),
        any_key=dict(action="store_true", help="every key counts, not just Y and N"),
        keys=dict(default=None, help=argparse.SUPPRESS))
    add("embed", embed,
        vocab=dict(type=int, default=5000, help="most frequent words per author to embed"),
        min_freq=dict(type=int, default=100, help="uses needed in both authors to appear in the moved list"),
        min_count=dict(type=int, default=5, help="uses needed to get a vector at all"),
        window=dict(type=int, default=4, help="context words either side"),
        dims=dict(type=int, default=100, help="vector size"),
        top=dict(type=int, default=25, help="how many moved words to list and label"),
        all_dickens=dict(action="store_true", help="use every Dickens novel downloaded, untrimmed"),
        pair=dict(default="shakespeare,dickens", help="the two authors to compare, e.g. dickens,austen"),
        words=dict(default="nice,silly,fond,naughty,presently,awful,gentle,wit,honest,want,just,king,queen,love,money,heaven",
                   help="comma-separated spotlight words"))
    add("sweep", sweep, author=dict(default="shakespeare", choices=AUTHORS),
        sizes=dict(default="xxs,xs,s,m,l,xl"), iters=dict(type=int, default=5000),
        chars=dict(type=int, default=200_000))
    add("all", None, iters=dict(type=int, default=6000))

    args = ap.parse_args()
    if args.cmd == "all":
        download(args)
        train(args)
        table(argparse.Namespace(size=args.size, chars=200_000))
        swap(argparse.Namespace(size=args.size, text=None, seed=args.seed, sender="dickens", receiver="shakespeare"))
        monkey(argparse.Namespace(size=args.size, chars=400, seed=args.seed, author="shakespeare"))
        embed(ap.parse_args(["embed"]))
    else:
        args.fn(args)


if __name__ == "__main__":
    main()
