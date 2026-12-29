# Predictions: *Growing Artificial Societies*

Written 25 December 2026, before Edward's copy arrived (due 9-14 January 2027).

These are Claude's, from memory of the book and not checked against any copy. Don't edit the
predictions once the book is here. Fill in the last two columns instead.

## How the original is set up

"Ours" means the defaults in `sugarscape.ipynb`, which are also the defaults in `world.py`. The island page has moved
further away: 50 creatures, wild sugar, circular sight, talking and lookouts. Don't compare it with the book.

| # | Feature | Prediction for the book | Ours | What the book says (page) | Right? |
|---|---|---|---|---|---|
| 1 | Grid | 50x50, edges wrap round | 40x40, hard edges | | |
| 2 | Population | 400 in the basic runs | 140 | | |
| 3 | Sugar peaks | Two, capacity up to 4 | Two, capacity up to 4 | | |
| 4 | Growback | 1 per tick as standard; an instant version comes first | 1 per tick | | |
| 5 | Vision | 1 to 6 | 1 to 6 | | |
| 6 | Metabolism | 1 to 4 | 1 to 4 | | |
| 7 | Starting sugar | Random, 5 to 25 | 15 each | | |
| 8 | Movement | Jump to the best visible square, at no extra cost | Walk one square towards it | | |
| 9 | Replacement | None at first; added later, with lifespans of 60 to 100 | Always, lifespans 60 to 100 | | |

## What happens

| # | Prediction | What the book says (page) | Right? |
|---|---|---|---|
| 10 | Wealth ends up much more unequal than it starts, though everyone follows the same rules | | |

Added 27 December 2026, still before the book arrived, and also from Claude's memory:

| # | Prediction | Ours | What the book says (page) | Right? |
|---|---|---|---|---|
| 12 | Agents see only north, south, east and west, not all round | The same by default; a circle on the island | | |
| 13 | Letting children inherit makes wealth more unequal | Yes: Gini 0.44 on the island, against 0.32 when estates are shared among the young | | |
| 14 | Agents never tell each other where sugar is. What spreads between neighbours is culture, not directions | They can, as a setting | | |
| 15 | No agent gives sugar to a stranger out of kindness. It moves by trade, loans, inheritance or force | Box of six, and lookouts who give | | |

If 14 and 15 are right, talking and giving are this project's own additions, not the book's.

## Pim in the original world

The book has no Pim, so this one is tested by setting our model to the book's rules and running
many seeds.

| # | Prediction | Result under the book's rules | Right? |
|---|---|---|---|
| 11 | Pim (vision 1, metabolism 4) lasts a median of about 8 days. With Vera's vision of 6, about 20 | | |

Not a blind guess: it's based on Downey's version in *Think Complexity* (2nd edition), where the
medians were 8 and 21 over 50 worlds. It assumes number 8 is right. If the book's creatures walk
instead, expect Vera's eyes to help much less (about 10 days in ours).

## If number 8 is right

Seeing and moving go together in the original, so our one-square walk is a deliberate departure.
Our walking results then shouldn't be compared directly with the book's. The closest setting we
have is `Config(movement="jump", jump_cost=0)`, and that still differs on numbers 1, 2, 7 and 9.

## Edward's predictions

Add any here before opening the book.

-

# Predictions: talking that goes wrong

Written 29 December 2026, before any of it was built. These are about our own next experiment, not the book. The plan is in `IDEAS.md`,
under "Where next". Don't edit them once it's running: fill in the last two columns.

"Quiet island" means the island with `wild=0`, announcing to anyone in sight, with listeners who go only if they aren't content. Perfect talking
saves 23 (±3) a world there. Use the same worlds for every row, and at least 200 of them.

Claude's:

| # | Prediction | What happened | Right? |
|---|---|---|---|
| 16 | On the island as it is, with wild sugar, losing half of all tips changes starvation by less than 3 a world, up or down | | |
| 17 | On the quiet island, losing half of all tips keeps well over half of the benefit, because tips repeat: the same sugar is called out by several creatures and on several days | | |
| 18 | A wrong tip does more harm than a lost one: turning half of them wrong saves fewer lives than losing half | | |
| 19 | Even so, wrong tips are no worse than silence, because listeners go only if what they can see won't feed them, and trust their eyes on arrival | | |
| 20 | If listeners follow every tip (`heed="always"`), 19 fails: wrong tips are then worse than silence | | |
| 21 | Vera reaches 100 in every world, however badly everyone hears | | |
| 22 | In the diaries, creatures given a wrong tip almost never doubt it. They write about it as confidently as a right one | | |

Least sure of 17 and 19. The last round of guesses about talking was wrong about as often as it was right.

Edward's:

-
