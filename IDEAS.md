# Ideas

Things to try, not decisions. The order of work is in `CLAUDE.md`.

## From playing Thronglets (26 December 2026)

Edward had just started the Netflix game. Borrow how it works, not its art: our creatures and
pictures should be our own.

### How it looks and tells you things

- **Picture speech bubbles.** *(The island has these now, with an arrow and cubes. The lossy half is still to do.)* Theirs show a ball when a creature wants to play. Ours could show a
  flower and an arrow for "sugar, that way". For lossy talking (stage 2), show what was *said* over
  one creature and what was *heard* over the other: a smudged arrow, a different picture, or an
  empty bubble. "Not let in", "not kept" and "can't be sent" should each look different, and
  different from nobody having spoken.
- **Start close, then open out.** Theirs begins zoomed in on a few creatures in a small clearing.
  Move some stones and the world gets bigger, and only then can you pan and zoom. Ours could begin close on Pim, before showing the hill.
- **Texture and scenery.** Speckled grass, trees, rocks. Height and flowers already mean something
  on our island, so scenery mustn't be mistaken for either. The empty beach is a good place to start.
- **CRT effect**, as a switch.

### How it works

- **They copy themselves.** Ours are replaced at random when one dies. Try letting well-fed creatures make copies that keep their vision and metabolism.
  *Guess, untested:* small appetites spread, and Pims disappear within a few generations though
  nobody chose it. This changes the rules, so it needs its own setting, off by default.
- **Caring by hand, then building something that cares.** You wash them yourself until you get a
  bathtub, and then they wash themselves. Box of Six is like the first (one creature notices another)
  and the tax rule is like the second. Which makes people fonder of the place?
- **"They will begin to learn from one another."** Their words, and our stage 2.
- **No goal.** Theirs says "Grow Thronglet numbers". Ours shouldn't tell you what to want, so whether you try to save Pim is up to you.

### To notice while playing on

- What makes you fond of them: looks, sounds, movement, or being needed?
- How do they show what they want without words?
- When does it make you feel guilty, and what did it do to cause that?

## Other ideas from the same evening

- **Voices from numbers.** Chirps made in the browser, with no sound files. A big appetite gives a low voice and hunger makes it quieter, so you'd hear Pim fading before you noticed the sugar count.
- **A proper arrival for newcomers.** At the moment they just grow out of the grass. Thronglets has an egg on its title screen; ours needs its own version.
- **A content warning for the title screen:** "Contains mild peril, moderate hunger and infrequent
  taxation."

## Talking: the design for stage 2 (27 December 2026)

Worked out by Edward and Claude together. Three separate choices, so three separate settings:

1. **How many hear it?** Announce to everyone within earshot, or tell one creature.
2. **Who gets picked?** Anyone nearby, or only someone substantially poorer (Edward's idea): with less than half of what the teller has.
3. **Is it made for the listener?** (Also Edward's.) A far-sighted teller has to allow for a near-sighted
   listener. A *fitted* tip is about a square this listener can't see for themselves and can reach before
   starving. An *unfitted* one assumes the listener has the teller's own eyes and appetite. That isn't
   unkind: it doesn't occur to Vera that Pim can't see it.

**What a tip is.** Creatures have no map and don't know where they are. So a tip is relative: "three east,
two north, 4 sugar". The listener counts it down while walking.

**What a listener does.** Remembers one tip. Follows it while it promises more than anything in sight. Forgets it once the square comes into view, and trusts their eyes from then on. A newer tip replaces the old one unless it promises less. There's no expiry date, so advice can go stale, or be useful later.

**First version: perfect hearing.** Nothing is lost, and the listener allows correctly for where the
teller is standing. A tip goes out after the teller has moved and eaten, once a day.

**Later, for the lossy version:** the distance blurs; the direction is lost; "whose east?" (the teller means
east of me, the listener hears east of you). And a teller who *learns* what each listener can use: the
Explainer. If a fitted tip from a short-sighted teller saves more than an unfitted one from Vera, then
understanding your listener matters more than seeing far.

### Predictions, written before building it

Claude:
- Announcing helps less than you'd hope, because only one creature can use a square.
- Telling someone poorer saves the most lives per tip.
- Talking misses many of those who need it most, because they're out of earshot in the corners. How far a voice carries may matter more than who gets picked.
- The original Pim (burns 4) still can't be saved. The island's Pim (burns 3) could gain.
- Fitted or unfitted: don't know.

Edward:
-

### What happened: perfect hearing (27 December 2026)

Built as `talk`, `earshot`, `poorer_than` and `fitted` in `Config`, off by default. Change in starvation
against the same seeds with nobody talking, 100 days. Voices carry 3 squares unless it says otherwise.
Island: 50 creatures, 111 starve in silence, 200 worlds. Original: 140 creatures, 377 starve, 60 worlds.

| | Island | Island Pim reaches 100 | Original |
|---|---|---|---|
| Silent | | 46% | |
| Announce | +9 (±3) | 2% | -7 (±8) |
| Tell one, anyone | -5 (±3) | 51% | -23 (±9) |
| Tell one, unfitted | -1 (±3) | 46% | -16 (±8) |
| Tell one much poorer | +2 (±2) | 46% | +5 (±8) |
| Tell one much poorer, unfitted | +1 (±2) | 40% | +8 (±8) |

Voices carrying across the whole island (60 worlds, silent 108, Pim 57%): announce -30 (±6), Pim 12%; tell one much poorer -47 (±5), Pim 18%.

- **Good advice can be bad for you.** Pim burns 3 and does fine on ground that holds 3. Told about a 4, he leaves, and eats 2 a day on the way there instead of 3. Tested by letting creatures ignore tips while what they can see already covers what they burn (150 worlds): announcing goes from +9 (±3) to -8 (±4), and Pim from 2% to 73%. 
- Now a setting; see the next section.
- **Crowding isn't the main harm.** When a listener to an announcement came within sight of the square, the promised sugar was still there 71% of the time.
- **How far a voice carries matters most.** At 3 squares, 67% to 81% of those who starve on the island never heard a tip.
- Against Claude's predictions: right about announcing (but for the wrong reason), about earshot, and about the original Pim (0% whatever anyone says). Wrong about telling the poorer: at 3 squares it helps nobody measurably. It only wins when voices carry across the island.
- Fitted tips look a little better than unfitted when telling anyone, but this isn't enough to be sure.

### Is this tip worth it? (27 December 2026)

Edward's point: the listener has to judge for itself, by setting its sugar and appetite against the distance.
Built as `heed` in `Config`; the default, "always", is the behaviour above. A tip that isn't taken is still
remembered, so it can be used later.

- `"afford"` (Edward's): go only if its sugar would last the walk, finding nothing to eat on the way.
- `"content"` (Claude's): go only if what it can see won't cover what it burns.
- `"both"`: go only if it passes both.

Island, 200 worlds, voices carry 3 squares. Silent: 111 starve, Pim reaches 100 in 46%.

| Announce, and listeners go... | Starved | Pim reaches 100 | Days spent following tips, per world | Gini |
|---|---|---|---|---|
| always | +9 (±3) | 2% | 1,772 | 0.38 |
| if they can afford it | -2 (±3) | 57% | 1,321 | 0.44 |
| if discontent | -8 (±3) | 73% | 106 | 0.41 |
| if both | -6 (±3) | 54% | 51 | 0.40 |

- Either check removes the harm. Claude expected "afford" to do little, and was wrong.
- "Content" does best with about a seventeenth of the walking that "always" causes. Most good comes from few tips.
- Both together is no better than "content" alone. Possible reason, untested: someone stuck where they'll starve should set off even if they can't be sure of arriving.
- When telling one creature, the choice matters less: -5 to -7 starved whichever is used.
- Original 140-creature world (40 worlds, silent 369): announce goes from -3 (±9) to -11 (±8) with "afford" and -28 (±10) with "content". The original Pim still never reaches 100.

### Fair-sightedness: what can you tell about someone else? (27 December 2026)

Edward's idea: seeing ahead is a gift you can use for yourself or for someone else. And nobody should see into another's bank balance or metabolism. All that shows is **days left** (sugar divided by what they burn), and only below ten; otherwise they look fine.

Built as `talk="struggling"`, with `fine_from=10`: tell whoever nearby looks to have the fewest days left. That one number is also exactly what the teller needs to choose a square they can reach. Eyesight stays hidden, so the teller assumes only that everyone sees one square. Old age isn't included in the number, or everyone would rush to tell the dying about sugar they don't need.

Island, 300 worlds, voices carry 3 squares, listeners go only if discontent (`heed="content"`). Silent: 113 starve.

| Tell one... | What the teller knows | Starved | Tips per world | Saved per 1,000 tips |
|---|---|---|---|---|
| anyone near | everything | -6 (±2) | 3,862 | 1.5 |
| someone much poorer | everything | -1 (±2) | 2,089 | 0.4 |
| the most struggling, no "fine" | days left | -7 (±2) | 3,856 | 1.8 |
| the most struggling, "fine" from 10 | days left, below 10 | -5 (±2) | 2,398 | 2.2 |
| the most struggling, "fine" from 5 | days left, below 5 | -3 (±2) | 1,465 | 1.8 |

- **One visible number does as well as knowing everything**, as far as this can tell, and with fewer tips.
- **Days left looks a better guide than sugar.** "Much poorer" still does almost nothing.
- **But choosing the neediest is no better than choosing anyone.** Claude expected this to be where fair-sightedness
  showed, and it wasn't. The original 140-creature world (40 worlds) agrees: -13 (±9) against -20 (±9).
- Likely reason: about 80% of those who starve on the island never hear a tip whoever is chosen. Nobody is near enough.
- Not included: "days left" doesn't show whether someone is coping. Pim can live for months with nine days in hand.

### Seeing in a circle, and telling anyone you can see (27 December 2026)

Edward's two points: if Vera can see six squares then she can see Pim six squares away, and sight should be a circle, not a cross. Built as `view="circle"` and `notice="sight"`; the defaults are still "cross" and "earshot".

In a circle, seeing 1 still means 4 squares, 2 means 12 instead of 8, and 6 means 112 instead of 24.

Island, 200 worlds, listeners go only if discontent. Change in starvation against silence with the same eyesight.

| | Cross, within 3 steps | Cross, anyone in sight | Circle, within 3 steps | Circle, anyone in sight |
|---|---|---|---|---|
| Tell the most struggling | -5 | -6 | -7 | -10 |
| Tell one, anyone | -7 | -7 | -7 | -15 |
| Announce | -8 | -10 | -9 | **-23** |

All ±3. Silent: 111 starve with the cross, 115 with the circle.

- **Better eyes alone help nobody.** In silence the circle is slightly worse on the island (+4 ±3) and no different in the
  original world (+4 ±9). Those who see 4-6 do worse than before (18.7 to 20.9 starved per 1,000 days). Likely
  reason, not tested: the same lure as with tips, a better square further off.
- **The circle pays when it's used for other people.** Telling anyone in sight then beats telling those within 3 steps,
  whoever is told. With the cross it made little difference on the island.
- **Sharing sight closes the gap between long and short sight.** Starved per 1,000 days, circle: in silence, 25.5 for those
  who see 1-3 and 20.9 for 4-6. With announcing to anyone in sight: 18.4 and 18.3. Both gain.
- Announcing, the worst way to talk when listeners followed every tip, is the best now they judge for themselves.
- Original 140-creature world (30 worlds): announce to anyone in sight, circle, -90 (±13) of 374.
- 67% of those who starve on the island still never hear a tip, down from about 80%. That leaves room for the lookout.

**Next: the lookout.** A creature with plenty of sugar walks down to the 1-sugar ground, where someone who burns 1 can stay for nothing, and keeps watch over the empty land. Edward's idea. Built; see the next section.

### The newspaper and the lookout (27 December 2026)

Edward's question: what would make someone like Vera decide to do it? His answer: something like a newspaper with yesterday's figures, and enough memory to stick to a purpose from one day to the next.

- **The paper** (`world.paper`): how many starved yesterday, days since anyone did, and the spread of wealth, from which each creature can work out its own place. It's printed in every world, but only changes anything if a rule reads it.
- **Volunteering** (`lookouts=True`): someone starved yesterday, it's in the richest tenth, and it sees at least 4.
- **The purpose** (`watch`): a direction, remembered. It walks that way until the land ahead is bare and stands there. At the sea it picks another way. It goes home after five days with nobody starving, or if it's no longer in the richer half.

Circle, anyone in sight, listeners go only if discontent. Change in starvation against the same worlds without lookouts:

| | Island (200 worlds) | Original (30 worlds) |
|---|---|---|
| Silent | -3 (±3) | -2 (±10) |
| Tell the most struggling | -5 (±3) | -5 (±9) |
| Announce | -2 (±2) | -12 (±11) |
| Announce, richest quarter volunteers | -4 (±3) | |

- **The lookouts behave, and it costs them little.** About 4 on duty a day on the island, none ever starved. Vera is on watch for
  about half her life and ends with 116 sugar instead of 191.
- **But they save almost nobody by looking out.** Lookouts who say nothing do about as well. Deaths on bare land don't change (58 to
  59 a world when announcing), nor does the share who never hear a tip (67%).
- **What help there is probably comes from leaving.** The gain goes to those who burn 3 and 4, who live on the hill, where the rich
  have made room. Claude predicted it would go to small appetites on the bare land, and was wrong.
- **Why: it's too late for a tip.** Of those who die on bare land, 85% were born too far away to reach *any* sugar before starving,
  however good the directions (100 worlds). Only 3% were both within six squares of the edge and able to reach land that would feed them.
- So out there the shortage is of sugar, not information. Next idea: a lookout who *carries* sugar and gives it.

### Wild sugar, and lookouts who give (27 December 2026)

Both Edward's ideas. The box of six was already in the original page, so lookouts reuse it.

- **`lookout_gives`**: each day on watch, hand six sugar to whoever it can see with the fewest days left (below ten). As before, the giver needs 30 and always keeps 20.
- **`wild`**: scatter spots of 1 or 2 sugar over the bare land so that no square is more than this many steps from some.
  At 1, everyone can see sugar, whatever their eyesight. Spots differ from world to world; the hills don't change.

Starved per world, island, 120 worlds. All but the first row use the circle, announcing to anyone in sight, and listeners who go only if discontent. The last row is the box of six for everyone, not only lookouts.

| | No wild sugar | Within 3 steps (33 spots) | Within 2 (60) | Within 1 (163) |
|---|---|---|---|---|
| Today's rules, silent | 111 | 72 | 67 | 68 |
| Announce | 90 | 69 | 69 | 71 |
| + lookouts | 89 | 66 | 68 | 71 |
| + lookouts who give | 85 | 65 | 66 | 70 |
| Announce + everyone gives | 75 | **56** | 57 | 60 |

- **A little wild sugar does a lot.** 33 spots, about 2% more sugar than the hills hold, cut starvation by 39 (±4). Planting five times as many adds almost nothing.
- **It suits small appetites.** With sugar within 1 step nobody who burns 1 ever starves. A square grows back only 1 a day, so everyone else still has to move on.
- **It makes the place more unequal while saving lives.** Gini rises from 0.40 to 0.45-0.49, and about 14 of the 50 live out on the bare land instead of 5: alive, and poor.
- **With wild sugar, talking no longer cuts starvation overall** (67 silent, 69 announcing, within 2 steps). It still helps Pim: 55% reach 100 in silence, 78% with announcing.
- **Giving lookouts help a little:** -4 (±3) without wild sugar, about -1 to -2 with it. They manage about 50 boxes a world.
- **But the boxes don't save the stranded.** Deaths on bare land don't change. They go to those who burn 4 (95 to 70 starved per 1,000 days), who are always the closest to running out.
- **Everyone giving beats a few volunteers:** -16 (±3), with nearly three times the boxes.
- Original 140-creature world (24 worlds): wild sugar within 1 step -140 (±14) of 375; everyone giving -98 (±12) of 287.
- Claude predicted wild sugar would do far more than the boxes. Right for lookouts' boxes.

**On the island from 27 December 2026:** `wild=2`. Island results above, unless a row says otherwise, were measured without it;
use `Config(**{**ISLAND, "wild": 0})` to get those worlds back.

### On the island page (27 December 2026)
First step: the island was set to `view="circle"`, `talk="struggling"`, `notice="sight"`, `heed="content"` with wild sugar. 300 worlds, 100 days:

| | Pim reaches 100 | Starved |
|---|---|---|
| Circle sight, silent | 54% | 74.0 |
| Circle sight, tell whoever looks most struggling | 63% | 71.3 |

In world 26, 2,435 of 2,645 tips (92%) were about sugar the listener could already see: the speaker knows only the days left, so it assumes eyes of one square. Only 12 creature-days were spent following a tip. One world, so a count to look into, not a result.

Lookouts added to the island page (`lookouts`, `lookout_gives`). Same 100 worlds, with talking as above:

| | Starved | Difference | Pim reaches 100 |
|---|---|---|---|
| No lookouts | 69.3 | | 71% |
| Lookouts who only tell | 69.4 | 0.0 (±1.7) | 63% |
| Lookouts who also give | 66.8 | -2.6 (±1.7) | 70% |

About 45 gifts a world, by about 3 lookouts at a time. So a small help. In world 26 Vera is on watch on days 17-21 and gives 4 boxes.
(100 worlds is too few to say much about Pim: the same no-lookouts setup gave 63% over 300.)

**When should a lookout go?** (Edward: why does Vera only go once?) By rank she needed to be in the richest tenth, so in world 26 she stayed at home on day 99 with 168 sugar. `lookout_days` replaces rank with days of sugar in hand; it goes home below half that.
Off by default. Island rules, same 100 worlds:

| Goes on watch with | Starved | Against rank | Pim reaches 100 | On watch at once | Gifts | Times Vera goes | Vera ends with |
|---|---|---|---|---|---|---|---|
| no lookouts | 69.3 | +2.6 (±1.7) | 71% | 0 | 0 | 0 | 206 |
| richest tenth | 66.8 | | 70% | 2.7 | 45 | 1.4 | 104 |
| 20 days in hand | 62.9 | -3.9 (±1.7) | 65% | 6.8 | 76 | 3.7 | 45 |
| 40 days | 63.6 | -3.1 (±1.6) | 72% | 4.4 | 79 | 3.0 | 49 |
| 80 days | 63.4 | -3.3 (±1.5) | 72% | 2.0 | 52 | 2.9 | 101 |

The three thresholds can't be told apart on starvation. Vera reached 100 in every world under every rule.

**The island uses 80.** At 40, Vera got stuck in world 26: down to 28 sugar by day 29, she stood on watch until day 55, too poor to
give (that takes 30) and too rich to go home (below 20). At 80 she goes home while she can still give. `lookout_home` now sets
the going-home level separately; 0 means half of `lookout_days`.

### Every setting compared (27 December 2026)

Island settings, one change at a time, same 60 worlds, 100 days. "Calm" is the longest run of days without a starvation, in the
median world.

| | Starved | Difference | Pim reaches 100 | Gini at day 100 | Calm |
|---|---|---|---|---|---|
| Usual rules | 62.4 | | 68% | 0.44 | 19 |
| Wealth tax | 23.7 | -38.7 (±3.2) | 77% | 0.05 | 75 |
| Regrowth of 3 a day | 34.1 | -28.2 (±3.3) | 37% | 0.41 | 43 |
| Estates to the young | 52.4 | -10.0 (±1.4) | 68% | 0.32 | 33 |
| Box of six for everyone | 58.2 | -4.2 (±1.8) | 70% | 0.46 | 14 |
| Share squares | 62.2 | -0.1 (±0.3) | 68% | 0.44 | 19 |
| Straight-line sight | 62.1 | -0.3 (±2.6) | 63% | 0.42 | 12 |
| Jump, 1 sugar a square | 84.8 | +22.4 (±3.4) | 50% | 0.49 | 10 |
| Ban long sight | 105.1 | +42.8 (±3.8) | 43% | 0.50 | 6 |

With 60 worlds, Pim's figures are good to about ±12 points, so only the big gaps mean much.

- **More food is worse for Pim.** With sugar growing back three times as fast, far fewer starve but Pim's chances fall by almost
  half. Claude guessed crowding, and was wrong; the explanation came from the sketch "No Sugar From Nowhere". When sugar grows back
  slowly, the square just eaten is poor in the morning, so Pim moves on and may find better ground. When it all comes back overnight,
  a 2 is a 2 again, everything in sight is a 2, and he stays: eating 2, burning 3, with 15 sugar to live on.
  Checked over 100 worlds: Pim starves in 28 with slow regrowth and 62 with fast. Of those 62, 41 spent their last ten days standing
  still and eating 2 a day; of the 28, none did. With only 10 creatures on the island it's 31 and 67, so it isn't the crowd.
- **The richest are mostly heirs.** On day 100, in 98% of worlds, more than half of what the richest creature holds was left to it.
  In world 26 on day 88 it's No. 113: eight days old, 207 sugar, 192 of it inherited. With estates shared among the young, 0%.
- World 26 alone would have said that jumping (46 starved against 50) and straight-line sight (40) both help.

**How high does the tax need to be?** (28 December 2026) Same island, 60 worlds and 100 days. The tax is on sugar held above 25, each day.

| Rate a day | Starved | Pim reaches 100 | Gini | Paid per creature per day |
|---|---|---|---|---|
| none | 62.4 | 68% | 0.44 | 0 |
| 1% | 43.6 | 66% | 0.34 | 0.20 |
| 2% | 38.6 | 66% | 0.21 | 0.34 |
| 5% | 30.6 | 71% | 0.06 | 0.63 |
| 10% (the setting) | 23.7 | 76% | 0.05 | 0.88 |
| 25% | 18.6 | 83% | 0.06 | 1.38 |
| 50% | 16.9 | 83% | 0.10 | 2.12 |

The first 1% does nearly half the work of 10%. Nobody here works less because of tax, so the model can't show a cost to high rates.
The rate is in the island page's Settings window, under Wealth tax.

**One box at a time** (from the same sketch; world 26 only, all rerun and confirmed). No. 127 sees 1 and burns 4, like the original Pim.
Vera gives it a box a day on days 90-95, and it dies of old age at 74. Without any tips it still reaches 74. Without Vera's six boxes
it starves at 7. But three of the five creatures she fed in her life lived exactly as long without her boxes.

### Next things to try

- **Better aim.** Most tips are about sugar the listener can already see. Could a teller learn how far someone sees by watching which way they walk? That would be a first Explainer.
- **Rules together.** Everything above changes one thing. Does the tax still help as much with estates shared too?
- **Richer hilltops.** Edward had thought squares went up to 6. Pim's trouble is appetite *compared with what the land gives*: at 6 even the original Pim could save 2 a day. The height of the hills isn't a setting yet.
- **Do lookouts earn the calm?** In world 26 they all go home on day 76, the calm lasts until day 89, and nine set out at once on day 90.
- **Slower evenings.** At normal speed a speech bubble lasts about a second. Ask Edward if that's long enough.

## Where next: talking that goes wrong (planned 29 December 2026, not started)

The creatures already tell each other where sugar is, but every tip arrives perfectly. Three steps, each worth watching
by itself. Everything is a new setting, off by default, so the diaries and results we have still hold.

### Step 1. Tips go wrong, with no language model

Only numbers, so it can run over hundreds of worlds. Vera calls "three east, two north". What Pim gets is one of these:

| What happens | What Pim ends up with | In the record |
|---|---|---|
| Nobody spoke | nothing | nobody spoke |
| Can't be sent | nothing | Vera had something to say and no way to say it |
| Not let in | nothing | she spoke, and he has no entry for it, or doesn't count her |
| Not kept | nothing, by tomorrow | he understood and forgot |
| Blurred | "north, somewhere" | what was said and what was heard, side by side |
| **Taken for something else** | "three west", and he's sure of it | the same |

- The last one comes from Edward's brownouts: in SimCity, "Brownouts build another power plant" sounded like news about some
  people called the brownouts. It arrived whole, was remembered for years, and meant something else. Unlike the others, nobody can
  notice it, because from the inside it feels just like understanding. "Whose east?" is the simplest version to build.
- Start with one plain setting for how much goes wrong. Bring in the engine from *Wizard Schools* (imprints, maps, As and Bs,
  the Explainer) only once that works.
- **Measure it where talking matters.** With wild sugar, talking no longer cuts starvation, and in world 26 92% of tips were about
  sugar the listener could already see. Losing those can't cost much. So test on the island with `wild=0` and announcing to anyone in
  sight, where perfect talking saves 23 a world, and then see what's left of it on the island as it is.
- **Compare losing a tip with getting it wrong.** Same worlds: silent, perfect, some tips lost, and the same number turned into wrong ones.
- On the page: what was said over one creature, what was heard over the other.

### Step 2. Both sides in the diaries

Vera's facts say "I told Pim there was sugar to the north." Pim's say "Vera called out something about the south." Each writes about the day
as they understood it, and neither is told that they disagree. The page could show the two diaries for the same evening next to each other.

- Each creature gets only what it said or what it heard, never both.
- "Nobody spoke to me", "somebody called out and I couldn't make it out" and a wrong tip must be three different facts.
- It needs diaries written afresh, so choose the settings first and write each world once.

### Step 3. A conversation

Two creatures side by side, one line each. The simulation decides what was meant and what got through; the model only finds the words.

- **The model's words must not carry the meaning.** Otherwise something has to read Vera's sentence and work out what Pim should do, and
  the rules would depend on the model. Kept this way round, the sentences can be as odd as they like.
- Pass each creature only what its own hearing lets through, or they all copy the first speaker (learned from `roundtable.py`).
- Begin with a few saved days, not whole worlds.

### Smaller things, any time

- Tell those who receive sugar where it came from, as the payers are now told where theirs went. Does it change how they feel about the Committee?
- The oldest is still asking why the Committee does it. What would count as an answer?
- An adapter for each creature, and the key test: give Vera's adapter Pim's empty stomach.

Predictions for steps 1 and 2 are in `PREDICTIONS.md`.

- **Let them look things up** (Edward's idea, 30 December 2026): each creature could ask the program questions about the world, by tool calls. A small start: once a day, one creature picks from a short menu of questions
  it could answer by looking or asking. Many turns of thinking would need far more graphics card than this one.
- **The tax jackpot** (Edward and Gemini, 30 December 2026, from the tax window). When only one creature has less than 15, it gets everything taken that day. World 26 at 5%: No. 53 got 23.8 on day 35 and No. 3 got 25.3 on day 37;
  both paid tax the next day. Two other ways of paying out, tried on worlds 0-199, 100 days, same luck, not built in:
  - *Top everyone up to 15, then share the rest among the poorest quarter:* the jackpot goes, but nothing else changes (31.70 starve instead of 31.69).
  - *Fill from the bottom* (raise the poorest until they level with the next, and so on): 21.25 starve instead of 31.69 (-10.45, ±0.56), and Pim reaches 100 in 81% of worlds instead of 68%. But the Gini on day 100 is higher,
    0.18 instead of 0.09. Likely reason, not tested: it keeps alive creatures on poor ground, who stay poor, where before they starved and were replaced.
- **Tax and inheritance over 2,000 days** (Edward's comparison in the notebook, 30 December 2026; taken further here). Basic rules, 140 creatures, 5% tax. "No rules" already has children inheriting (`estate="child"` is the default),
  so his "no inheritance" row changed two things at once. All six combinations, same 24 worlds, starved per world (95% range about ±35 to ±45):

  | Estates | No tax | 5% tax |
  |---|---|---|
  | Lost | 3,392 | 1,293 |
  | To the child | 1,178 | 596 |
  | Shared among the young | 637 | 260 |

  - The tax still at least halves starvation whoever inherits, but over 2,000 days inheritance matters as much or more. Over the first 100 days the tax matters more.
  - Sharing estates among the young, with no tax, does about as well as the tax with children inheriting (637 and 596).

- **What the creatures' memory could be used for** (30 December 2026; `memory` and `thanks` are built, the rest isn't):
  - noticing they are going in circles: the last 20 moves add up to nearly nothing (Edward)
  - telling the diaries "I have seen No. 39 on five days, and it was short of sugar every time" (Edward: not yet)
  - learning whose "east" is whose, once tips can go wrong
