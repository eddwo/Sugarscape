# Sugarscape: The Committee for Fairness

Guidance for any Claude working in this folder. Read it before changing anything.

## What this is

A small artificial society whose residents have a real economy underneath and a voice on top.
It should land **part way between the original Sugarscape (Epstein & Axtell, 1996) and the
Thronglets from Black Mirror's *Plaything***: honest rules like the first, creatures you get
fond of like the second.

The distinctive idea is that Vera, Pim and a few others say what they think of their situation,
in their own words, using a **tiny local language model with a LoRA adapter per character**.

It's Edward's personal project, not coursework, so there is no limit on how much AI help is
used. It's for fun and curiosity. Explain what's interesting; don't lecture.

Sources it grew from:
- "Claude Calling Orson: The Committee for Fairness" (`Sugarscape Committee.pdf`): Vera, Pim,
  the Committee and its four proposals.
- "Wizard Schools", chapter 3, "The Dreaming Engine": agents whose messages get lost in
  translation. The parts needed here are summarised under "The lossy engine" below.
- *Think Complexity* (Allen Downey, O'Reilly 2012), whose chapter 11 is a Python Sugarscape with
  taxation, inheritance and the Gini coefficient. Edward has had it since 2012. The free second
  edition has its own implementation in chapter 9: <https://allendowney.github.io/ThinkComplexity2>
- Venkatesh Rao's "The Gervais Principle" (Ribbonfarm): the four talk modes.
- Jeff Hawkins's idea of the brain as a prediction machine. Ian/Star Ford's *A Field Guide to
  Earthlings*: Edward described the simulator as a live version of it that you can walk around in.

## What's here

| Path | What it is |
|---|---|
| `world.py` | **The rules, and the version that counts.** Plain Python, no graphics, checks itself every day. |
| `world.js` | The same rules for the browser, line for line. |
| `test_match.py` | Checks that the two give exactly the same worlds (runs the JavaScript in Node.js if it's installed, else in hidden Edge). |
| `update_island.py` | Copies `world.js` into the island page. |
| `island_look_test.html` | The island (WebGL), one self-contained file. Also a public artifact: ask Edward before updating it. |
| `IDEAS.md` | Designs, predictions and full results for stage 2: talking, sight, lookouts, wild sugar, the settings compared. |
| `PREDICTIONS.md` | Guesses about the original book, to check when it arrives, and about talking that goes wrong (stage 2, not started). Don't edit them afterwards. |
| `experiments.py`, `sugarscape_lab.ipynb` | Compare rules over many worlds in parallel, follow one creature, open an island world by number, read diaries from the database into pandas (`read_diaries`). |
| `voices.py`, `voices/`, `diaries/` | Stage 3: five creatures' diaries by the bare model. `voices/<name>.md` is each one's opening and examples (edited by Edward: don't overwrite); results go in `diaries/`. |
| `headlines.py`, `voices/paper.md` | Headlines for the island's newspaper: the numbers pick the newsworthy mornings, the model finds the words. Kept in a second table, `headlines`, in `diaries.db`. |
| `letters.py`, `voices/letters.md` | Letters to the newspaper from the five diarists: the numbers pick who writes, when and what about, the model finds the words. Third table, `letters`. |
| `update_diaries.py` | Copies the chosen diaries, headlines and letters from `diaries/diaries.db` into the island page. |
| `cast_sketch.py`, `casting/` | Records a sketch with an ElevenLabs voice for each speaker, through Text to Dialogue (Studio's own API is only for approved accounts). `speak` uses credits: ask first. Quotes go to whichever creature wrote them, looked up in `diaries.db`. `casting/` holds the line-by-line scripts and the cast list (`voices.json`), which Edward edits. Used for the fifth and sixth sketches (1 January 2027). A diary quote of under five words stays with Claude, so check those by hand. Sound effects (2 January 2027): a line like `# (Sound, 2 seconds, 40%: one drip of water)` in the script, 40 credits a second; changing the loudness is free. Turn stage directions into these by hand: other notes are skipped without a pause. The finished MP3s in `casting/audio/` are in git; the WAVs and pieces are not. |
| `perfect_game.py`, `island_strategy.py`, `w26_*.json` | By another Claude, 30 December 2026: a search for the best day-by-day rules for world 26, some simpler plans for any world, and the games found. |
| `sugarscape.ipynb` | The first simulation (by Sonnet 5.6). Kept as it was; `world.py` reproduces its results. |
| `the_committee_for_fairness_a_sugarscape_simulation.html` | Interactive page (by Gemini). Good look and controls; sight halos, rule switches, click to inspect. |
| `think_complexity_sugarscape.ipynb` | Allen Downey's Sugarscape (MIT License), runnable on its own, with Vera and Pim added. An independent check on ours. |
| `Sugarscape Committee.pdf`, `TheSugarscapeCommittee.pdf/.png` | The original sketch and its illustrations. |
| `Infographic2.png/.pdf`, `UI Design Ideas.png` | Copilot's poster of the project and its mockup of the settings window. The poster says creatures already speak in their own words; they don't yet. |
| `Claude Calling Orson - No Sugar From Nowhere.md` | The second sketch, set in world 26. Its facts were checked against the simulation and hold, so if a rule changes, it describes the island as it was on 27 December 2026. |
| `Claude Calling Orson - Nothing Happened in 60 Days.md` | The third sketch: world 26 twice, with and without a 5% tax, told from the diary database. Checked on 29 December 2026: its database quotes and its numbers hold, except that Vera and No. 7 were 10 steps apart on the first morning (it says never closer than 12). |
| `Claude Calling Orson - Please Print in Small Letters.md` | The fourth sketch: the receipt, the tax jackpot and the letters (worlds 26, 27 and 28). Checked on 30 December 2026: its quotes from the database and its numbers hold. |
| `Claude Calling Orson - Nobody Seems to Be Doing Anything About It.md` | The fifth sketch: world 26's perfect game. Checked on 1 January 2027: its quotes from the database and its numbers hold, except that Pim's letter on day 59 isn't the last (days 72 and 89 have one each). Its count of 14,580 tomorrows came out as 14,575 when run again, and that run's best game wasn't the saved one. |
| `Claude Calling Orson - Half a Sugar.md` | The sixth sketch: world 26's perfect game again, with diaries from before and after creatures were told only the difference. Checked on 1 January 2027: its quotes (from both sets) and its numbers hold. |
| `Claude Calling Orson - Already Asked.md`, `Claude Calling Orson - Already, Already Asked.md` | The seventh and eighth sketches: Edward's chats with Meta's AI about the sketches, and what its summaries left out. Nothing in them was checked: they're about conversations, not the island. |
| `Does Vera only go on watch once.md` | Edward's copy of the conversation that led to `lookout_days`. |
| `Golfball+LoRA_Experiments/` | Edward's earlier mini-LLM scripts. Working code to reuse, see below. |

**To change a rule:** change `world.py`, make the same change in `world.js` with random choices in the same
order, run `update_island.py`, then `test_match.py`.

**The island uses its own settings**, listed as `ISLAND` in both the page and `experiments.py`. Keep the two the same.
- 50 creatures. Pim sees 2 and burns 3. No births on gravestones.
- Wild sugar: small spots on the bare land, so nowhere is more than 2 steps from some.
- Sight is a circle.
- Talking: each creature tells whoever in sight looks to have the fewest days left. The listener goes only if what
  it can see won't cover what it burns.
- Lookouts: after a starvation, those who see 4 or more and have 80 days of sugar in hand go on watch, and give a
  box of six a day. They go home below 40 days, or after five days with nobody starving.

**Memory and thanks** (Edward's idea, 30 December 2026), both off by default, on the island too:
- `memory`: each creature keeps its own last 20 moves (`path`, as steps, never a position) and a page on everyone it has come across (`notes`): days in sight, days it looked
  short of sugar, how far it must be able to see (`sees` to `most`), and how old the note-keeper was when it last came across it. Changes nothing by itself.
- `thanks`: a listener who can already see the sugar says "I can see it, thank you", and the teller goes by that next time. Keeps the same notes.
  Without it, a teller assumes everyone sees one square. Nobody is ever told another's eyesight: they work it out from tips, and in 200 worlds no page was wrong.
- 200 island worlds: tips about sugar already in sight fall from 80% to 30%, but 1.8 more starve (±1.1), reason not known. So it's about manners, not survival.
- On the page: "Saying thanks" in Settings, a reply bubble, and a "Knows" line. The diaries don't fit a world with it on, and the diary facts don't use the memory yet.

A visitor can change most of these in the page's Settings window. That affects only their own screen, and every change
starts the same world again from day 1. The page opens on world 26.

Gemini's page and the notebook **differ on movement**. In the page, creatures jump to any square they
can see for free. In the notebook the default is `walk`: see far, move one square a day. Use
`walk`. Results from the two are not interchangeable.

The basic rule, with every setting at its default: look (N/S/E/W only), move towards the richest visible square,
eat what's there, burn your metabolism, die at zero. 40x40 grid, 140 creatures, every death
replaced. Vera: vision 6, metabolism 1. Pim: vision 1, metabolism 4.

## What we've already found

100 random worlds per rule, 100 days each, notebook rules with `walk`:

| Rule | Starved | Gini | Pim lives (mean days) |
|---|---|---|---|
| No rules | 385 | 0.41 | 8 |
| Tax | 140 | 0.10 | 9 |
| Share squares | 419 | 0.46 | 7 |
| Inheritance shared | 212 | 0.32 | 8 |
| Ban long sight | 643 | 0.54 | 9 |
| Box of six | 316 | 0.47 | 19 |
| Tax + share + inheritance | 161 | 0.23 | 8 |

- **Pim's problem is appetite, not eyesight.** The best square holds 4 and he burns 4, so he can
  never save. Given vision 6 he still dies around day 10. Cut his metabolism to 2 and he reaches
  day 100 in 68% of worlds; at 3, 1%.
- **So information alone cannot save Pim at metabolism 4**, even if every word gets through. Don't
  design a talking experiment that assumes it can.
- "Box of six" (a well-off neighbour notices someone running low and quietly gives) is the only
  rule tested that helps him as he is: he reaches day 100 in 8% of worlds, in 46% if he also has
  vision 6, and in 29% if his metabolism is 3. Seeing and being helped work together.
- The sketch says every proposal "helped a bit". In the table, sharing squares makes starvation slightly
  worse, but most of that is how the rule was written, not the idea: see "The sharing rule" below.

**Birthplace matters more than inheritance** (27 December 2026; Edward spotted the stranded creatures).
- Newcomers appear within three squares of whoever died, except under "inheritance shared", where they
  can appear anywhere. So that rule changes two things at once, and the table gives it too much credit.
  Same worlds, 100 seeds: no rules 384 starved; no rules but born anywhere 249; inheritance shared 212.
  About three-quarters of its benefit is where people are born, not the shared sugar.
- A creature with no sugar-bearing ground in sight never moves: all squares tie, and the nearest is its own.
  On the full-size island (40x40, 50 creatures, 100 worlds) these are 68% of all who starve. They last about
  six days, and 89% of their replacements are born just as stranded. Born anywhere instead, starvation
  there halves, from 113 to 56 per world.
- `world.py` has them as separate settings. Same 100 seeds, 379 starved as usual: born anywhere 129 fewer (±7),
  estates to the young 87 fewer (±4), both 168 fewer (±8). So sharing estates does help by itself; the two overlap.

**Long sight and the tax work well together** (27 December 2026; Edward's idea). Notebook, 140 creatures,
100 worlds each. The tax takes 10% a day of anything above 25 sugar and shares it among those below 15.

| | No rules | Tax | Tax + ban long sight |
|---|---|---|---|
| Sugar shared out per world | 0 | 7,814 | 5,441 |
| Starved per 1,000 days, sees 1-3 | 31 | 12 | 18 |
| Starved per 1,000 days, sees 4-6 | 25 | 9 | 18 |
| Vera's median sugar at day 100 (she always gets there) | 171 | 40 | 40 |

- The payers gain too: those who see 4-6 and burn 1-2 starve at 10 per 1,000 days untaxed, 3 taxed.
- Appetite is the bigger advantage: burning 1 is 37% of creature-days and 60% of the tax paid; seeing 4-6
  is 53% and 56%.
- Banning long sight hurts even those who see 1, whom it doesn't touch (33 to 47 per 1,000 days; with tax,
  13 to 18). That comes through birthplace: with newcomers born anywhere it disappears (23 and 21; with
  tax, 10 and 10). Likely reason, not tested directly: fewer creatures die, and so are replaced, on good land.
- What this can't show: nobody here creates sugar, or works more or less because of tax. To ask about
  "wealth creators", add something like planting (spend sugar to enrich a square), off by default.

**The sharing rule does more than it says** (27 December 2026; Copilot spotted it reading the notebook).
`rich_streak` counts days in a row on *any* 3- or 4-sugar square, not on one square. After `max_stay` days
the creature may not stay or head for any rich square, so it is marched off the whole hill. The Gemini page
has the same rule. 100 worlds each, starvation compared with no rules on the same seeds:

| | Starved | Difference | Gini | Told to leave |
|---|---|---|---|---|
| No rules | 385 | | 0.41 | |
| Share squares, as written | 419 | +35 (±7) | 0.46 | 32% of turns |
| Counted per square, must leave rich ground | 394 | +9 (±8) | 0.41 | 0.7% |
| Counted per square, just step off it | 394 | +10 (±8) | 0.41 | 0.8% |

- As probably intended, the rule does almost nothing: an eaten square looks poor next day, so creatures
  already move on by themselves. The small rise left over is barely beyond chance.
- The notebook is unchanged, so old results still hold. "Tax + share + inheritance" uses the rule as written.
- `world.py` counts per square (`share_by="hill"` gives the first version) and has separate random streams for setup,
  movement and births, as Copilot suggested. There the rule makes no difference at all: +0.7 starved (±2.2).
- The general lesson: check the intended rule, the mechanism and the outcome separately. Inheritance and
  sharing both turned out to do something other than their names say.

**What each setting does on the island** (27 December 2026). Island settings as above, one change at a time, same 60
worlds, 100 days. Usual rules: 62 starve, and Pim reaches 100 in 68%. Fuller table in `IDEAS.md`.
- **The wealth tax still does most:** 39 fewer starve (±3), and the Gini falls from 0.44 to 0.05.
- Estates to the young: 10 fewer (±1). Box of six for everyone: 4 fewer (±2). Share squares: nothing.
- Banning long sight: 43 more (±4). Jumping at 1 sugar a square: 22 more (±3).
- **The richest creature on day 100 got rich by inheriting.** In 98% of worlds, more than half of what it holds was left to it.
- **The tax ends Vera's lookout duty** (29 December 2026; found by the third sketch). Going on watch takes 80 days of sugar in hand, and in world 26 with a 5% tax the most
  she ever wakes up with is 63. Over 200 worlds (0-199), 100 days, she gives somebody a box in 194 without the tax and in none with it.
  - **So under the tax, lookouts now set out with 40 days and go home below 20** (Edward's idea, 29 December 2026). Same 200 worlds: 31.69 starve instead of 32.05 (-0.36, ±0.31),
    23 boxes a world instead of none, and Vera gives one in 191. It brings back the stories more than it saves lives. The figures below are for the 80-day rule.
  - Starvation still halves, from 63.7 to 32.1 a world, and fell in every one of the 200. Pim lives longer in 35 and less long in 9.
  - In world 26 her tax reaches 73 creatures, about 23 boxes' worth in all. Without it she gives 16 boxes to five creatures. Under the tax nobody can see who helped whom.

**Two habits worth keeping.** One world misleads: in world 26 jumping and straight-line sight both look like improvements, and over 60
worlds neither is. But averages mislead too: Edward found the fault in the lookout rule by asking why Vera went on watch only
once, after hundreds of averaged worlds had looked fine. So measure over many worlds, then follow one creature.

**Independent check.** Downey's version differs (50x50, edges wrap round, metabolism any value from
1 to 4, creatures jump to any visible square and never choose to stay put) but tells the same story
over 50 worlds: Vera always reaches 100. Pim lasts a median of 8 days; with Vera's eyes, 21; burning
3, 16; burning 2, 100 (78% of worlds). Eyes help more there because sight and speed are the same thing.

These are facts about *these* rules and numbers, not about real societies.

## Where it's going

Work in order. Each stage should run and be fun on its own.

### 1. A shared simulation core (done, 27 December 2026)
Built as `world.py` and `world.js`. What was asked for:

Move the model out of the notebook into a plain module (say `world.py`) that the notebook, the
experiments and the page can all use. No graphics and no language model in it. Keep it seeded and
repeatable. Check it reproduces the table above before adding anything. Give each creature a daily
event record: position, sugar, eaten, burned, seen, met, helped, heard.

Check these every day, from the start:
- no two creatures on one square
- no square holding more than its cap
- nobody alive at zero sugar or below
- **no sugar from nowhere**: yesterday's total, plus growback and what newcomers bring, minus what
  was burned and what left with the dead, equals today's total

**Say so when a check passes, and say what was checked**: "Days 1-100: 140 creatures, no shared
squares, no sugar from nowhere", not silence and not just "OK". Silence can't be told apart from a
check that never ran. If one fails, stop and give the seed, the day and the creature.

### 2. Talking, with losses
**So far (27 December 2026):** silent and perfect hearing are done, with four ways of choosing whom to tell, listeners who judge
whether a tip is worth it, circular sight, a daily paper and lookouts. Results are in `IDEAS.md`. **Not started: anything lossy** (planned in three steps under "Where next" in `IDEAS.md`, 29 December 2026).
That means the engine, the Explainer, the mix of As and Bs, and recording why a message failed. `heard` already keeps "nobody
spoke" (`[]`) apart from "talking is off" (`None`), and `kept` marks a tip that was heard but not remembered.

The original plan:

Creatures near each other pass on where sugar is. Run the same seeds as:
1. **silent** (today's model)
2. **perfect hearing**
3. **lossy** (the engine below)
4. **lossy plus one Explainer**, a patient creature who teaches

Then vary the mix: one A-type among many Bs, half and half, one B among As. If A does badly only
when outnumbered, the disadvantage belongs to the room, not to A.

Compare starvation, Gini and lifespans by metabolism, not only Pim's fate. Perfect hearing could
make things worse if everyone rushes to one square.

Ways to answer "where's the sugar?", as traits creatures can lean towards:
- **Give** some of yours
- **Refer** to someone else, who may be far away
- **Teach** how to find it (it lasts, if it gets through)
- **Show** by going together (costly for you, loses least)
- **Notice** and help before being asked (what "box of six" does)
- **Leave a map**: mark where sugar was, for whoever comes by later (you needn't be there)
- **Sit down together**: two creatures on neighbouring squares (N/S/E/W) both stay put for the day and
  pool the sugar from both squares, with nothing asked or explained. Try two ways of splitting it:
  *evenly*, or *by need* (each covers what they burn, then halve what's left). Check this against the
  "share squares" rule so the two aren't confused
- **Share a house** (Edward's version of the above): sitting side by side also makes both burn a
  little less, like splitting the heating. Without that saving, pooling only moves sugar from one to
  the other: at 4 each, Vera alone keeps 3 but keeps 1.5 split by need. With it, there's a third way
  to split: each keeps what they'd have had alone, then halve the extra, so *both* gain. Make the
  saving a setting, and compare "kind" (by need) with "fair" (halve the extra)

Also wanted: remembering advice that's useless today and using it later; learning by watching
which way others walk; and paying to lower your own metabolism, or someone else's.

**Record why a message failed, not only that it did.** Three different things can go wrong:
- *not let in*: the listener has no entry for it, or doesn't count the speaker
- *not kept*: it was understood, then forgotten
- *can't be sent*: the speaker has no signal for it at all

"Heard nothing", "nobody spoke" and "somebody spoke and it was lost" must be three separate entries
in the log. A plain empty list hides the most interesting result in the whole project.

Also worth trying: a small daily chance of bumping into a stranger, so tips can travel between
groups that would otherwise never meet.

### 3. Voices
About five speakers; everyone else is silent but lives by the same rules. After each simulated day
each speaker writes one or two sentences. Suggested cast, all from Edward's stories:
- **Vera**: sees six squares, mildly guilty about it
- **Pim**: always one square short
- **The oldest creature**: "I keep looking for who did this"
- **The tired one**: proposed banning long sight, got three votes
- **The loner**: stands at the edge of the square and has stopped trying

Bare Qwen is the control voice.

**First look (29 December 2026):** bare Qwen, two example diaries, ten prompts from six real creature-days in world 26, two tries each. Fits easily: ten
diaries at once took about 4 seconds and 3.9 GB. It has a voice already but doesn't keep to the facts: it borrows words from
the examples and makes up people, trees and waves.

**`voices.py` (29 December 2026; written by Claude at Edward's request).** The world runs first, then the model comments. Each day becomes plain
facts in the first person; the model writes eight versions; checks throw some out; it keeps the most natural of those clearly about today.
- The numbers choose the cast: *oldest* lived longest, *tired* was always nearest to running out, *loner* had the fewest neighbours.
  In world 26 the loner is No. 28: 87 days on one square, nobody ever beside it.
- **Three example diaries pull too hard.** At first 142 of 180 rejected versions were copies of them, because the facts look alike. Any four
  words in a row from an example are now blocked while it writes. More, and more varied, examples would help further.
- "4 starved" next to "No. 4" made the model say No. 4 had died, so the paper's count is now in words.
- Choosing the version most "about today" gave strings of numbers. The most natural among the better half reads best.
- The checks cover numbers, names and a few claims (`CLAIMS`). Reading world 26, about a third of the character diaries still say something
  untrue or muddled. The plain control is duller and mostly true.
- **Partial awareness** (the normal way since 29 December 2026; `--numbers` gives the first version; Edward's idea, from "The Ground Has Kinds", another Claude's page about a Langton's ant
  that keeps a record without knowing its own rule). The creature isn't told its eyesight, appetite or days left, or how the ground works.
  It gets its body ("just the same as this morning") and its own past ("it has been the same every day of my life", "nobody ever has been").
  Checked true against `world.py` for 10,000 creature-days. Examples are in `voices/`, and the first version's in `voices/numbers/`. Those in `voices/` have been edited by Edward (29 December 2026): don't overwrite them.
- World 26, same days and seed: 19% of versions thrown out instead of 50%, and all 78 diaries written instead of 68. By Claude's
  reading about a quarter of character lines are muddled, against a third. Not a clean test: it also has four examples each instead of three, and
  different ones. It invents less, but sometimes just repeats the facts. A rule against that (half its three-word runs in the facts) was
  tried on the saved versions and left out: it threw away good lines as well as dull ones.
- No. 28, alone for 70 days, reading that one creature starved: "One starved. We were not alone." One of the example diaries is close to it
  ("I had not known there were others"), so it isn't all the model's own.
- **Choices they didn't make** (Edward's idea, 29 December 2026). The creature is told what it saw and which way it went: "The best place I could see
  was just to the west" or "Several places looked just as good. I went north." It isn't told that chance settled the second kind, so any reason it
  gives is its own invention. The model still decides nothing. `Watched` in `voices.py` notes the choices without changing the world (checked in 60 worlds).
- How moves are settled, 60 island worlds, 100 days: chance between equals 31% (**Pim 63%**, Vera 18%), one place best 52%, staying put 13%, lookout 4%, tip 1%.
- World 26: of 12 diaries kept from days when chance decided, only 2 mention the choice, though 8 of the others had an unused version that did.
  Best kept: "I went to the one I liked best." Best unused: "It looked the same and I went south. I cannot remember why I did it."
- So on days when chance decided, versions that talk about choosing are now preferred (`pick`). That steers the subject, not what's said about it.
  Same world and seed: 10 of 12 now do (by reading), and no other character diary changed. Some are still muddled or untrue.
- **An opening for each creature** (Edward's idea, 29 December 2026): where it is (green squares, stepped hills, white cubes, sand and sea, as the page draws
  them) and its attitude, in its own voice, at the top of `voices/<name>.md`. Keep how a day went out of it: that must come from the facts.
  - Put first, before the example diaries, it hardly counted. Put last, next to today, it counts a little more, so that's the order used. World 26,
    17 character diaries, same luck: 5 were word for word as with no opening when it came first, 3 when it came last.
  - With the opening and no example diaries at all, the scene came through strongly but they made things up ("I want to go home. The island has grown larger.").
  - The examples still shape the voice most. "West has a friendly sound" is my "North has a friendly sort of sound", reworded.
- **What it can see each morning** (Edward's idea, 29 December 2026): `scene` in `voices.py`, for example "This morning I was on the side of a hill, with white
  cubes all around me. I could see the sea. Nobody else was in sight." It's worked out as the creature looks round, before it moves, and never changes the
  world. Checked by replaying 30,000 creature-days in 6 worlds. One example per character was rewritten to use it.
  - World 26, 17 character diaries, same luck: 8 now mention the scene, 0 before. Gains a sense of place; some lines only repeat the scene.
  - It showed that No. 28 isn't stranded on bare ground. It sits on a hillside covered in sugar, eats 1, burns 1, and nowhere in sight looks better.
- **Written in advance, played by the page** (Edward's idea). `voices.py --all --world 26` writes every day of the cast's lives into
  `diaries/diaries.db` (SQLite: every version, and why it was thrown out). It saves as it goes and carries on if stopped; a change to a voice
  or setting starts a new set. `update_diaries.py` then copies the chosen ones into the island page.
  - **Over three times as fast since** (29 December 2026): 2.05 seconds a diary (24 diaries) instead of about 7, so about 15 minutes a world. The prompt is read
    once and shared between the versions, each stops after its last allowed sentence, and two creatures are written side by side.
    Writing 16 versions takes the same time per word as 8, because the card is mostly waiting for Python. The same seed gives different words from before.
  - **Two at a time only works with memory of a fixed size** (`StaticCache`). Left to grow, it reached 6.8 GB on a 6 GB card and each word took 281 ms instead of 50.
    Claude first blamed the pairing and dropped it; Gemini's advice, passed on by Edward, prompted a second look. Three at a time don't fit.
    Asking Windows not to hold the program back made no difference. Not tried: 4-bit weights, llama.cpp.
  - World 26, 29 December 2026, with Edward's own edits to `voices/`: 425 diaries, about 7 seconds each (50 minutes), 49 KB in the page. 20% of versions thrown out.
  - World 27, 29 December 2026: 327 diaries, 27% of versions thrown out, in the local and public pages (84 KB for both worlds). Pim is born on bare ground and starves on day 7,
    so has six entries. The loner is No. 38, 76 days on one square. The tired one, No. 106, starves on day 92.
  - The page shows them only for a world that has them, under the usual rules. After 8x, Speed has a "Reading pace" of about 10 seconds a day.
  - Edward's examples are longer (up to 3 or 4 sentences), so each voice may now write as many as its longest example. Longer diaries invent more:
    Vera, day 78, meets No. 110 "carrying a bucket of sugar". Gravestones come up very often once they're in sight.
  - Two faults in the checks, found through his examples: "east" matched inside "least", and "the ground gave me" counted as a gift from someone.
- **Edward likes the diaries odd** (his decision, 29 December 2026). Don't tighten the checks to stop them inventing things, unless he asks. The facts they're
  given must still be true, and the page's own numbers show where a creature has got it wrong. The diaries and headlines of worlds 1 and 26 to 29 are on the public page, 26 to 29 also with a 5% tax (the second set: receipt, lookouts at 40).
- **Headlines** (Edward's idea, 29 December 2026): about a dozen a world, 24 versions of each. First or worst starvation, a record run without one, the end of a good run,
  every 25th loss, the richest reaching another 50 sugar, five holding half of it all, Vera or Pim dying. Shown only on its own day, and also when the paper is folded (Edward's choice).
  - The paper's numbers are printed underneath, so its checks are stricter than the diaries': "50 Days of Starving" (it was 50 creatures) and "A Century of Starving" (25) got through at first.
    Oddness is still welcome. Some still aren't strictly true ("The Counting Was Wrong").
  - **Only one program at a time on the graphics card.** Headlines started while a world was being written overfilled it, and both crawled.
- **Letters to the newspaper** (Gemini's idea, passed on by Edward, 30 December 2026): `letters.py`, shown at the bottom of the Island News until the next one. Two or three sentences.
  - Something must have happened to that creature: a neighbour starved, nearly empty for the first time, first taxed, first given or giving sugar, 25, 50 or 75 days with nobody beside it, and so on (`moments`).
    At least five days apart. Each further letter by the same creature, or on the same subject, counts for less, so nobody takes over the page. That makes 6 to 11 a world.
  - The signature ("No. 28, the hillside") comes from the program. Every letter's facts were checked against the daily records in 28 runs, with and without the tax: none wrong.
  - Everybody reads all the examples in `voices/letters.md`, their own last, then the opening of their own diary file. The examples were drafted by Claude for Edward to edit.
  - Sixteen versions at once overfilled the card, so it writes eight, twice.
  - Pim's "I am writing this quickly... waving" example was copied into about ten of 68 letters. Reworded, with two more hungry examples: none.
  - **Letters answer letters** (Edward chose this, 30 December 2026): after its own news, each writer is shown the letter printed before its own, unless it wrote that one itself. It isn't told to answer.
    `--apart` gives the first way. 19 of 52 name the creature whose letter they read, and many more pick up a phrase. Five examples in `voices/letters.md` show how an answer looks.
  - The cost: they talk less about their own news, and mistakes get passed along. In World 27 each writer adds a little to the last until No. 106 signs off "I am Vera. I am sure of that now." In World 28 with tax
    a rumour grows that something was done to No. 36. Nobody was told to mishear: it's the first message loss on the island, and it comes from the model, not from the rules planned for stage 2.
  - **Nobody is told their own name** (guessed by the Claude in the fourth sketch, and right): the prompt says only "I", and the signature is added afterwards. So a writer answering a letter about Vera can take itself for Vera.
    One line at the top would probably stop it, not tried.
  - The whole set takes about seven minutes with the card awake. The paper the creatures read (`world.paper`) is numbers only: the diaries don't mention letters.
- **Keep the laptop's screen on while the model writes.** When it goes dark, even with the lid open, the laptop goes into Modern Standby: programs carry on, but the graphics card was held at 210 MHz of 3,105 and writing took about ten times as long
  (30 December 2026; Edward worked out why). It isn't heat: the chip read 44 degrees. To check: `nvidia-smi --query-gpu=clocks.sm,temperature.gpu --format=csv`, and Kernel-Power events 506 (entered) and 507 (left) in the System log.
- **Diaries under a wealth tax** (Edward's idea, 29 December 2026): `--tax 5` on `voices.py --all` and `headlines.py`. Only the tax can change so far. They're kept beside the usual
  ones (`rules` column), and the page shows them only at that rate. `rules_with` in `experiments.py` names the rules; `read_diaries(26, tax=5)` reads them.
  - **Two sets of rules:** `rules_with(5)` is lookouts at 40 days ("tax 0.05 watch 40"); `rules_with(5, watch=80)` is the first version ("tax 0.05"), which the third sketch is based on, so keep those
    diaries. The page uses the first set for a world until the second is complete. Ticking the tax in Settings moves lookouts to 40/20. Early diaries from before the two worlds part were carried over, except where the receipt changed what the creature is told.
  - **The receipt** (29 December 2026; Orson's joke in the third sketch, wording by Edward): "The Committee took about two of my sugar and shared it with twelve others, who had less than 48 put by."
    The last number is worked out each night: 15 while anybody is that poor, but after that the tax goes to the poorest quarter. Every one checked true, 13,146 creature-days in worlds 26-29.
    Only payers get it; receivers are still told just "gave me some sugar". The first taxed set (`watch=80`) was written without it.
  - Same 20 creature-days with and without it, worlds 26 and 28, 8 versions each: of the versions that mention the Committee, 8 of 89 sound bothered with it and 18 of 100 without (a rough count, by a list
    of words). Best with it: "It makes me feel slightly better." Some just repeat the line.
  - **The full sets agree** (29 December 2026, all four worlds, same word list): of the kept diaries that mention the Committee on a day it took sugar, 78 of 707 sound bothered (11%) with the
    receipt and 138 of 775 (18%) without. Sounding pleased went from 12% to 22%. The oldest hardly changed (14%, was 15%): mostly it is still asking why. Not a clean test: lookouts also went from 80 days to 40.
  - The creature is told only that "the Committee took some of my sugar" or "gave me some sugar", and for how many days running. Checked true on 24,637 creature-days in 5 worlds.
  - World 26 with 5%: 12 starve in 100 days instead of 50, and the Gini ends at 0.04 instead of 0.40. The oldest, tired one and loner become Nos. 17, 34 and 7.
- **The tax window** (Edward's idea, 30 December 2026): on the island page, only in a world with the tax. The last eight days: total, how many paid, how many were given a share, and the threshold. Folded, it shows the latest day on one line.
  The Tax button shows or hides it. `Audited` in the page notes the figures without changing the world, as `Watched` does for the receipt, and the threshold means the same as there. Same figures as Python in 12 worlds, 1,160 taxed days.
  - What it showed: when just one creature has less than 15, it gets everything that was taken. 60 worlds at 5%: 213 of 5,789 taxed days, about 21 sugar each time. That lifts it from poorest past about 33 of the other 49 (25 worlds, 75 times; never fewer than 22).
- **The perfect game** (Edward's idea, 1 January 2027): `w26_best_game.json`, 36 rule changes in 100 days, found by trying out tomorrow before choosing today. In world 26 nobody starves, 50 die of old age, and 4,114 sugar
  is held on day 100. It's the best found, not proof of the best possible. Made for world 26: in 29 other worlds (0-29) it loses 0 to 22.
  - "26, perfect game" in Settings plays it, with a panel for the day's rules. `--perfect` on `voices.py --all`, `headlines.py` and `letters.py` writes for it, and `read_diaries(26, tax="perfect")` reads it.
    `before_dawn` in `experiments.py` puts each day's rules in place. The page gets the rules from `update_diaries.py`. Page and Python agree on all 100 days.
  - How it works: the tax takes 50% of anything above 15 at first, and everything above 8 from day 18. From day 7 nearly everyone sees one square. Around day 60, as the first creatures reach old age, only one creature at a time
    is under the limit, so it gets everything: No. 56 is born to about 1,400 sugar on day 61, and No. 27 is given 1,126 the next evening.
  - The creatures are told two new things, both checked: "I could not see as far as I could yesterday" (or further), and "The Committee said I had been on my square long enough", only when that is what moved it.
    What they see now allows for a ban on long sight; before, it didn't. Facts for the 12 older sets checked are unchanged.
  - The other plans, worlds 200-349: "equal shares" in `island_strategy.py` loses 2.2 a world (nobody at all in 117 of 150) against 64.9 with no tax and 32.9 at 5%, but ends with half the sugar: 1,638 against 3,064.
  - **Told only the difference** (Edward's idea, 1 January 2027, after the fifth sketch): a creature taxed and given a share on the same night used to hear how much went and that it got "some", so nobody could tell how they were doing.
    Now it hears only what was left over: "The Committee gave me about half a sugar", or "took about two of my sugar and shared it with 23 others, who had less than me" (only those who came out ahead are counted). Anyone just given sugar is told about how much.
    Checked true on 20,000 creature-days. In `voices.py` the two figures are `took` and `given`. It applies to any taxed world written from now on, but so far only the perfect game has been. Its first set, which the sketch quotes, is still in the database.
  - **`thanks` makes no difference to it** (1 January 2027): every creature is on the same square with the same sugar on all 100 days. 150 of 739 tips are thanked, all on days 1-3, when everybody announces the best they can see whoever is listening.
    After that they can all see only one square whenever anyone is talking, so there's nothing to learn about each other's eyes. Nor does it change starvation or sugar measurably under the other plans (60 worlds).
  - **Why seeing less leaves more sugar** (Edward's explanation, tested 1 January 2027, and right; the Claude who made the plans had said the same on 30 December 2026): with long sight they step past sugar they could eat today, towards a bigger pile further off, and mostly never eat that pile.
    Walking burns nothing extra here: the cost is the missed meal. World 26's game with eyes open: they gave something up 829 times, and in about one in seven ate the square they were heading for. 953 sugar passed over, against 141.
    Test: let them see far, but from day 6 take any sugar within a step first. Equal shares, worlds 200-259: 1,013 held with eyes open, 1,594 with the ban, 1,586 with this. World 26's game: 2,400, 4,114 and 3,650, so about a quarter of the gain there is something else.
    Without a tax the ban still costs lives (90 starve from day 6, 65 with eyes open), because long sight is how they get off bare ground. Taking the nearest sugar first: 68.
- Worlds 1, 28 and 29 were written by Edward on 29 December 2026. Settings has a box for a world's number, with a button for each world that has diaries.
- **Whose gravestone?** (Edward's idea, 30 December 2026): pointing at a small gravestone on the page, or tapping it, shows whose it is, the day, the cause and the age. The creatures aren't told: their facts still say only "a gravestone".
- **Read aloud** (Edward's idea, 30 December 2026, a trial): a button in the diary box reads the entry on show in one of Claude's four voices (`VOICES` in the page). It appears only where the page declares `tts`, which
  so far is just a private copy, <https://claude.ai/artifact/NRstkMZUnAo2KyjhC7TQoZ>. The public page doesn't declare it, so the button stays hidden there. It uses the listener's own allowance, and people outside
  Edward's account are never offered it. Edward tried it the same day and it worked. "Rounded" made Pim sound foreign, so Pim has "glassy", a little faster than No. 28.
- Vera and Pim die of old age on day 100, so diaries beyond that would need new speakers.

Start with the base model and a good opening prompt per character. Only then train adapters.

**Idea to try, off by default: talking costs sugar.** A creature running low writes a shorter diary,
so Pim's entries shrink as his sugar does. The numbers set the length; nobody tells the model to
sound weak.

**Training text:** log lives from the simulation, turn them into diaries, and train on those. If a
large model writes the diaries, the characters may all end up sounding like *it*, so vary the
sources and check.

**The key test:** give Vera's adapter Pim's empty stomach, and the reverse. If the complaint
follows the *situation*, the opinion comes from the creature's life. If it follows the *adapter*,
it's a costume. Report whichever turns out to be true.

### 4. A world to watch
**Much of this exists already**, as the island page: tap a creature or a wealth bar for its details, speech and thought bubbles, the
squares it can see, a daily paper, folding panels and a settings window. Five creatures' diaries show in each of worlds 1 and 26 to 29. Still to do: what was said against what
was heard (needs stage 2's losses), and typing to them.

The original plan:

A browser page served from the laptop, so it also works on an iPad over home wifi. Small, blocky,
slightly too bright. Tap a creature to see its numbers, what it heard against what was said, and
its diary. Give creatures distinct silhouettes; colour could show metabolism.

To compare two rules, show one merged world or chart where possible, not two to look back and forth
between. Give each colour one meaning, and don't use a meaningful colour as decoration.

The visitor is an agent too: at first you understand only part of what they say, and comprehension
grows with time spent. When you type to them, they mishear you through their own map.

### 5. Extras, later
- Spoken lines through the ElevenLabs API: only when tapped, and save every clip so it's never
  paid for twice.
- Findings may feed chapter 4 of Wizard Schools.

## The lossy engine

From Wizard Schools chapter 3. Each agent has:
- `imprint`: gain on each signal feature
- `abstraction`: feature -> private concept (`assertiveness` is "threat" to A, "competence" to B)
- `understands`: comprehension 0-1 for each talk mode (power, posture, game, baby)

Send: concept -> feature, styled by mode, times the sender's imprint. Receive: times comprehension,
then translated through the receiver's map. **A feature missing from that map is silently dropped.**

The idea it was built to show: people don't only differ in how loudly they speak, but in what the
same signal *means* to them, and in settings they never chose. The loss is in the **pairing**, not
in either agent. Nobody in it is faulty.

There were two earlier versions of this code. The first had features the story's version lost;
bring them back:
- **Imprint worked both ways**, on speaking and on hearing.
- **Priors did something.** `self_conf` against `other_conf` set how much credit a speaker got
  (0.7 or 1.3). In the later code the numbers are still there but nothing reads them.
- **Maps were meant to learn**: B might find that A's `hedging` means "nuance", not "uncertainty".
- A helper was proposed to pick the talk mode the listener understands best.

Checked by running it:
- A's complaint about unfairness never reaches B in *any* mode, because B has no entry for
  `fairness`. The story says a faint version arrives.
- In Powertalk, **B hears exactly the same thing whether A complains or has nothing to say**
  (competence 0.375, uncertainty 0.026). The style arrives; the content doesn't.
- The same complaint from A to another A arrives in full. So being heard depends on who's around.

Two things worth being able to see, from the same early notes:
- A thought bubble is itself lossy: the part that can be shown, not the whole state.
- Whether a belief changed because someone was **convinced** or because they were **worn down**.
  Log which one it was (one clear message against many weak repeats).

A sugar tip needs *content* (which way, how much) as well as *tone*. A sensible first version: low
comprehension loses or blurs the content; tone decides whether the listener trusts it.

Imprints are unchosen and early, and that matters to the idea, so keep them fixed for life while maps
can learn. Draw them at random and don't label them by sex: the story links them to sex-hormone
development, but the model doesn't need a cause to show the effect, and it can't test that one.

## Reusing the LoRA experiments

Scripts in `Golfball+LoRA_Experiments/`, all sharing `lora_author.py`:

| Script | Reuse for |
|---|---|
| `lora_author.py` | `load`, `config`, training loop. Defaults: `Qwen/Qwen3-1.7B-Base`, rank 8, ~3.2M weights per adapter |
| `roundtable.py` | Closest to stage 3: one base model kept on the GPU, `set_adapter` per speaker, fresh/past/shared hearing, `.jsonl` log |
| `talk.py` | Scenes between characters; `bad_turn` guards against repeats and junk; `--nudge` stage directions |
| `chat.py` | Talking to one character; `<name>_prompt.md` openings |
| `ask.py` | Fixed question files, good for comparing adapters |
| `golfball.py` | Character-level models. Only needed because `lora_author.py` uses its text loading and split |

They look for `runs/` and `data/` in the current directory. Both are in the project folder since 29 December 2026 (adapters
for Austen, Dickens, Hiawatha and Shakespeare), so run the scripts from there, not from inside `Golfball+LoRA_Experiments/`.

Lessons already paid for:
- **Adapters give voice, not knowledge.** Dickens sounded more like Dickens and knew less about
  him. So the simulation supplies every fact in the prompt and the adapter only supplies manner.
- **Opening examples matter as much as the adapter.** Dry specimen answers flattened Austen's voice.
- **If everyone hears everyone, they copy the first speaker** (about 95% of the time in `shared`
  mode). Pass each creature only what its own comprehension lets through.
- Always run the bare base model as a control.
- Reset the seed before every answer so speakers are comparable, as `roundtable.py` does.
- Keep `USE_HUB_KERNELS = "NO"`; without it training crashed on Windows.

Speed: the time goes on generating, not on swapping adapters. PEFT can run a batch with a different
adapter per row (`adapter_names` in `generate`). Try it for the five speakers, and check it gives
sensible output against one-at-a-time before relying on it.

## Machine

Windows 11, Python installed natively (not WSL), 32 GB RAM, RTX 4050 laptop GPU with **6 GB VRAM**.
PyTorch with CUDA works, from the environment in this folder: `shakespeare-env\Scripts\python.exe script.py`. It was moved from
E:, so `activate` still points at the old place; call its `python.exe` directly instead. The simulation needs no GPU; keep it runnable without torch installed.

## House rules

- **Rules first.** The simulation never depends on the graphics or the language model.
- **No scripted feelings.** If someone looks lonely or hungry, the numbers must say so.
- **The model comments; it doesn't decide.** Generated text must not change the world unless we
  deliberately add that, as a switch that is off by default.
- **Many seeds, never one.** Same seeds across setups. Report failures and surprises plainly,
  including when a favourite idea doesn't work.
- Everything adjustable goes in `Config`. New rules default to off, so old results still hold.
- Simple, readable Python. Few dependencies. No framework until it's clearly needed.
- Don't overwrite the notebook, the page or the old scripts. Copy, then change the copy.
- **Never train on, or store, other people's private messages** (such as group
  chats), even anonymised. Edward's own writing is fine. Invented neighbour *types* are fine.
- **It's a git repository since 29 December 2026** (branch `main`). Commit and push only when Edward asks. Commits are made as `eddwo` with
  GitHub's private address, set for this folder only: never put Edward's surname or email in a file or a commit. `.gitignore` leaves out the Python environment,
  `data/`, `runs/`, recordings and personal notes: check it before adding anything that may be private, because the repository may be made public.
- API keys stay in a local `.env`, never in the page, the notebook or git.

## Undecided: ask Edward

- **Who writes each stage?** For stage 1 he said "just talk me through what you are doing": write it, and explain as
  you go. Stage 2 has gone the same way. Ask again for stage 3.
- **Pim's metabolism: 4 or 3?** At 4 he lives about a week whatever anyone does. At 3 he typically
  gets a fortnight and neighbours matter much more. Settled for the island: he sees 2 and burns 3. The defaults in `Config`
  stay at 1 and 4, so old results hold.
- Whether the visitor can give sugar, or only talk.
- What we do when Pim asks for more.
- Pronouns: Vera is "she". Edward has called Pim both "he" and "they". The page avoids the question.

## Checking against the book

Edward has a second-hand copy of *Growing Artificial Societies* due between 9 and 14 January
2027. *Think Complexity* can be checked sooner. Before then, make predictions and write them down.
When it arrives, compare grid size, population, growback, vision and metabolism ranges, and how replacement works. Until then, don't
describe this model as an exact copy of the original.
