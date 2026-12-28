---
title: "ST63: Reading a poll"
group: "Unit 4: Samples and estimates"
summary: Six questions for every number in the news.
---
## What you'll learn

- which questions to ask about a poll
- why a lead has twice the margin
- how to read a change, a small group, and many polls together

## The headline

*"Ember party ahead! 48% to 45%, says a new poll of 1000 people."* Is it ahead?

The rule of thumb says that each share has a margin of about 3 points. So the net for the first party goes from 45 to 51, and for the second one from 42 to 48. But you want the **lead**: 3 points. If one party gets a vote too many by luck, the other one often loses it. So the lead jumps twice as far.

> **The margin of a lead is about twice the margin of a single share.**

3 points of lead, plus or minus 6. So anything from 3 points behind to 9 points ahead fits. An honest headline would say: "It's close."

If two shares come from the same people, you can also find the exact standard error of the lead. Add the shares, and take away the square of their difference:

```math
\sqrt{\frac{0.48 + 0.45 - (0.48 - 0.45)^2}{1000}} \approx 0.0305
```

The margin is 1.96 of these, so 6.0 points.

```graph
alt: A bell curve for the lead in percentage points, with the middle at 3 and the standard error 3.05. The area below 0, where the other party is ahead, is filled.
title: Where the true lead may be
x: -8..14
y: -0.012..0.15
slider d = 3 (0..12 step 0.5)
bell d, 3.05 from -60 to 0 "Share of the bell below 0"
```

## Up two points

*"Up from 41% to 43% since last month!"* Two polls, two samples. The standard errors add like in [ST59](/tracks/statistics/st59-is-there-a-difference), so the margin of the change is $`\sqrt{2} \approx 1.41`$ times as large: about 4.4 points for 1000 people. A change of 2 points is nothing yet.

## Among the young

*"60% of the young want it."* If 80 of the 1000 people were young, the rule of thumb gives a margin of $`\frac{1}{\sqrt{80}} \approx 0.11`$. So between 49% and 71%. The margin in the small print is for the whole sample, and not for a small group.

## Many polls together

Four polls with 1000 people each are like one with 4000, and the margin is $`\frac{1}{\sqrt{4000}} \approx 0.016`$. So look at the average of many polls, and not at the loudest one. But if all of them make the same mistake, the average makes it, too.

When researchers compared thousands of polls with the elections that followed, the real errors were about twice as large as the printed margins. The rest is bias: who answers, who tells the truth, and who goes to vote in the end.

## Six questions

1. **Who was asked?** By lot, or did they choose themselves? ([ST49](/tracks/statistics/st49-who-did-you-ask), [ST50](/tracks/statistics/st50-drawing-lots))
2. **How many answered**, and how many didn't?
3. **What exactly was the question?**
4. **Who paid for it?** And would they have printed another result?
5. **How large is the margin**, for just this number, this group, this change? ([ST56](/tracks/statistics/st56-shares-with-a-margin))
6. **What do the others say?**

If a report doesn't answer the first three, you don't need to read on.

> [!PITFALL]
> 20,000 listeners call a radio show, and 80% are against the new law. A margin of 0.7 points? No margin at all. The formula is for a random sample. These people chose themselves.

> [!TIP]
> [`propinterval(480, 1000)`](/math#propinterval%28480%2C%201000%29) for a share, [`propdiff(430, 1000, 410, 1000)`](/math#propdiff%28430%2C%201000%2C%20410%2C%201000%29) for a change between two polls.

## Practice

A poll asks 1600 people. The blue party gets 40%, and the green one 36%. Use the rule of thumb, and give the margins in percentage points.

1. What's the margin of one share?
2. What's the margin of the lead?
3. Is it sure that the blue party is ahead?
4. 100 of the people are under 25. What's the margin for this group?
5. Four such polls are put together. What's the margin of a share now?
6. What's the margin of a change between two such polls? Round to one decimal.
7. The next poll says 42% for the blue party. Is that surely a real change?

Two more.

8. A website lets its visitors vote, and 50,000 do. Does the rule of thumb tell you how exact that is for the whole country?
9. 20,000 people were called for the poll, and 1600 answered. How many percent is that?

:::solution Answers
1. 2.5
2. 5
3. No
4. 10
5. 1.25
6. 3.5
7. No
8. No
9. 8
:::

## Self-check

> [!CHECK]
> - How large is the margin of a lead?
> - Why is a small group in a poll less exact?
> - Which six questions do you ask?

## Checkpoint

That's the unit about samples. You can say what you know, and also how well you know it. Next, you'll put a claim on trial: could that be just luck? Until then, take the quiz and the [Samples and estimates](/decks/samples-and-estimates) deck.
