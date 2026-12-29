Does Vera only go on watch once? 
After her wealth starts going back up again shouldn't she make the same decision again?

----

She should be able to: nothing in the rule says once only. I'll check what stopped her, day by day.

She's allowed to go again, but in this world she never qualifies. The rule doesn't ask "have I got plenty?", it asks "**am I among the richest tenth?**" Her sugar recovers, but her place in the ranking doesn't quite.

| Day  | Vera's sugar | Richer than | What happens                             |
| ---- | ------------ | ----------- | ---------------------------------------- |
| 17   | 45           | 90%         | Just qualifies, and goes on watch        |
| 22   | 23           | 48%         | Out of the richer half, so she goes home |
| 63   | 102          | 80%         | Not rich enough                          |
| 99   | 168          | 86%         | Still not rich enough                    |

After day 21, the paper reported a starvation on 22 mornings, so there was plenty of reason to go. But she was never in the top tenth again: 86% was the closest she came. Day 17 was the only day she qualified in her whole life.

It varies from world to world. Over 40 worlds she went on watch once in 22 of them, twice in 15, three times in one, and never in two.

I think you've found a real oddity in the rule. On day 17 she volunteers with 45 sugar, but on day 99 she stays at home with 168, enough to last her 168 days. She only lives to 100, so she could give nearly all of it away and never miss it. What stops her is that a few others have even more, which isn't a very human reason.

A more sensible rule might use your own idea of days left: **go on watch if you have enough put by for, say, 40 days, and go home when it falls below 20.** Then Vera could go out, give, recover and go out again. It would also let more creatures volunteer, so it might help more than the current rule does, but I haven't tested that. I'd add it as a setting, compare it with the current rule over the same worlds, and leave the island pages alone until you've seen the results.

You can say "Yes, try it" or "Keep the rank".

Try letting lookouts decide by how much sugar they have, instead of their rank?

----

Yes, try it

----

I'll add it as a setting that's off by default, so everything so far still holds.

It helps. I'll write that up and see when Vera would go out in world 26.

That last list shows a snag, which changes my recommendation, so I'm correcting the question.

Yes, it works better. With lookouts deciding by days of sugar in hand, about 3 fewer creatures starve in each world, on top of what the old rule saved. These are the same 100 worlds each time:

| Goes on watch with  | Starved | Pim reaches 100 | Gifts | Times Vera goes | Vera ends with |
| ------------------- | ------- | --------------- | ----- | --------------- | -------------- |
| No lookouts         | 69.3    | 71%             | 0     | 0               | 206            |
| Richest tenth (now) | 66.8    | 70%             | 45    | 1.4             | 104            |
| 20 days in hand     | 62.9    | 65%             | 76    | 3.7             | 45             |
| 40 days             | 63.6    | 72%             | 79    | 3.0             | 49             |
| 80 days             | 63.4    | 72%             | 52    | 2.9             | 101            |

- **You were right about Vera.** She now goes out about three times in a life instead of once or twice.
- **It costs her sugar, but never her life.** She reached 100 in every one of these worlds, under every rule.
- **On starvation, 20, 40 and 80 days are too close to call.** Pim's differences could be chance too.

**The 40 days I suggested has a snag.** In world 26, Vera goes on watch on day 18, gives her sugar down to 28, and then stands there until day 55 doing nothing useful. A lookout needs 30 sugar to give, but Vera wouldn't go home until she was below 20, so she's too poor to help and too rich to leave.

**So I'd use 80 days.** She'd go home at 40, while she can still give. It saves about as many, with fewer creatures standing about: 2 on watch at a time, compared with 4.4.

The rule is in both the Python and JavaScript versions, which still match exactly, and none of the earlier results changed. It's off for now, so neither island page behaves any differently. You can say "Yes, use 80 days" or "Keep the rank".

Use the 80-day rule on your local island page?

----

Yes, use 80 days

----

Local island page: lookouts now go by 80 days of sugar in hand

Your local island now uses the 80-day rule, and Vera does what you expected of her. In world 26:

- **Days 36 to 50:** she goes on watch with 83 sugar and gives ten boxes to four different creatures.
- **Days 51 to 89:** she's back home, building her sugar up again.
- **Days 90 to 97:** she goes out a second time and gives six more boxes, all to No. 127.
- **Day 100:** she dies of old age, leaving 91 sugar.

That's 16 boxes in her life, where the old rule had her giving four. Across the island, there are 63 gifts instead of 22.

Pim still reaches 100 in this world and ends with 36 sugar. But world 26 as a whole doesn't gain from the change: 50 starve, against 48 before. The saving of about 3 per world is an average over 100 worlds, and some of them go the other way.

The page matches Python on every one of Vera's watch days and gifts. The public page still has the old rule, so Vera goes out only once there. You can say "Yes, update it" or "Not yet".

Update the public island page with the 80-day rule?

----

Yes, update it

----

Pim and Vera's island

The [public island](https://claude.ai/artifact/NhZTCLTCeb6BGquj3xXjsv) now uses the 80-day rule. Reload it, press Vera, and she'll pick up her flag on day 36 and again on day 90.

This one came from you looking at Vera's box and asking why she didn't make the same decision twice. I'd tested that rule on hundreds of worlds and hadn't noticed, because the averages looked fine. Following one creature showed what they were hiding, which is a good argument for having built the box.