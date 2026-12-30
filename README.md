# Sugarscape: The Committee for Fairness

A small artificial society with a real economy underneath and a voice on top. Creatures walk a sugar-covered island, eat,
burn what they eat, and starve if they run out. Nobody cheats, and it still comes out unfair. Five of them keep diaries,
written by a small language model running on a laptop.

It sits part way between Epstein and Axtell's *Sugarscape* (1996) and the Thronglets from Black Mirror's *Plaything*.

**[Visit the island](https://claude.ai/artifact/NhZTCLTCeb6BGquj3xXjsv)**, or open `island_look_test.html` in a browser. Click a creature to
meet it, and use Settings to change the rules.

> "We all get the same, so we're all a bit the same." (Vera, on the wealth tax)

## How it works

- **The rules decide everything.** `world.py` is plain Python and checks itself every simulated day, including that no sugar comes from nowhere.
  `world.js` is the same rules for the browser, and `test_match.py` checks that both give exactly the same worlds.
- **The model only comments.** The simulation runs first. Each creature is then told, as plain facts, what it saw and felt that day, and
  [Qwen3-1.7B-Base](https://huggingface.co/Qwen/Qwen3-1.7B-Base) writes the diary. Nothing it writes changes the world, and it's often wrong. We like it that way.
- **Many worlds, never one.** Results come from running the same worlds under different rules.

## Some things we found

- Pim's problem is appetite, not eyesight. Seeing further hardly helps somebody who burns everything he can find.
- A wealth tax does more than any other rule tested. On the island it cuts starvation by more than half.
- Good advice can be bad for you: told about a better square, Pim leaves ground that was feeding him.
- Told where their sugar went, taxed creatures grumble less.

These are facts about these rules and numbers, not about real societies. The full results, including what didn't work, are in
[CLAUDE.md](CLAUDE.md) and [IDEAS.md](IDEAS.md). [PREDICTIONS.md](PREDICTIONS.md) has guesses written down before checking them.

## Running it

The simulation needs only Python 3.11 or later:

```
python -c "from world import Config, World; w = World(Config(), 26); [w.step() for _ in range(100)]; print(w.day)"
```

| To do this | Run | Needs |
|---|---|---|
| Check Python and JavaScript agree | `python test_match.py` (about four minutes) | Node.js, or Windows with Edge |
| Explore in a notebook | `sugarscape_lab.ipynb` | pandas, numpy, matplotlib |
| Write a world's diaries | `python voices.py --all --world 30` | torch and transformers, and a graphics card with 6 GB |
| Write headlines | `python headlines.py` | the same |
| Write letters to the newspaper | `python letters.py` | the same |
| Put them in the page | `python update_diaries.py` | nothing more |

The diaries were written with Python 3.11, torch 2.15 and transformers 5.26. `Golfball+LoRA_Experiments/` holds earlier scripts, which need text
and trained models that aren't in this repository.

## Who made it

[eddwo](https://github.com/eddwo), with Claude writing most of the code. Gemini made the first interactive page, and Copilot the poster and the settings mockup.
One notebook contains code by Allen Downey: see [THIRD_PARTY.md](THIRD_PARTY.md).

## What you may do with it

- **The code** is under the [MIT License](LICENSE): use it as you like, and keep the copyright notice. That means the Python and JavaScript
  files, the code in the notebooks and the code in the web pages.
- **The words and pictures are not.** The sketches, the creatures' voices, diaries and headlines (including the copies inside the island page and
  the database), the notes and the images are all rights reserved. Please ask first.
