---
title: "ST68: Two ways to be wrong"
group: "Unit 5: Tests"
summary: The alarm without a fire, and the fire without an alarm.
---
## What you'll learn

- what type 1 and type 2 errors are
- why you can't make both small for free
- how many "discoveries" are wrong

## The smoke alarm

A smoke alarm can be wrong in two ways. It rings, but you've only burned the toast. Or it's silent, and the kitchen is on fire.

A test has the same two problems:

| | Nothing is going on | Something is going on |
|---|---|---|
| **The test says "significant"** | false alarm (type 1 error) | right |
| **The test says "not significant"** | right | miss (type 2 error) |

> **A type 1 error is a false alarm. A type 2 error is a miss.**

The chance of a false alarm, if nothing is going on, is the line you've drawn: $`\alpha`$. If you test at 5%, luck alone sets off the alarm in 5% of the cases. You've chosen that yourself.

The chance of a miss, if something is going on, is called $`\beta`$. You can't choose it directly. It depends on how large the effect is, and on how much data you have.

## You can't have both

Take the coin from the last lesson: 20 tosses, and you call it loaded at 5 heads or fewer, or 15 heads or more.

- If it's **fair**, you get a false alarm with the chance 0.041.
- If it's **loaded**, and shows heads 70% of the time, you get 15 or more with the chance 0.416. So you miss it with the chance 0.584.

You'd overlook this badly loaded coin more often than not! So move the line: call it loaded from 14 heads on, or at 6 or fewer. Now you miss it with the chance 0.392 only. But the chance of a false alarm goes up to 0.115.

```graph
alt: Two rows of bars for 20 tosses, one for a fair coin and one for a coin that shows heads 70 percent of the time. A slider moves the line. The filled part of the fair coin is the chance of a false alarm, the filled part of the loaded coin is the chance of a miss.
title: Move the line
x: -1..21
y: -0.02..0.23
slider k = 15 (11..20)
binomial 20, 0.5 from k to 20 "False alarm (above the line)"
binomial 20, 0.7 from 0 to k - 1 "Miss"
```

A stricter line means fewer false alarms and more misses. There's only one way to get fewer of both: **more data**.

Which mistake is worse? That depends. In court, a false alarm sends an innocent person to prison, so the line is very strict. In a first check for a dangerous disease, a miss may cost a life, and a false alarm only a second test. There, you take a softer line.

## How many discoveries are wrong?

Here's a surprise. Researchers test 1000 ideas. 100 of them are good, the other 900 aren't. They find a good one with the chance 80%, and test at 5%.

- Of the 100 good ideas, they find $`100 \cdot 0.8 = 80`$.
- Of the 900 bad ones, $`900 \cdot 0.05 = 45`$ set off a false alarm.

So they announce 125 discoveries, and 45 of them are wrong:

```math
\frac{45}{125} = 0.36
```

36%, and not 5%! The 5% are a share of the **bad ideas**. They aren't a share of the **discoveries**. It's the trap from [ST24](/tracks/statistics/st24-turn-it-around) again. The rarer good ideas are, the more false discoveries there will be. That's why one single study with $`p = 0.04`$ is a hint, and not the end of the story.

> [!PITFALL]
> "We tested at 5%, so 95% of our results are right." No. You can only say: **if nothing is going on**, 95% of the tests stay silent.

> [!TIP]
> To remember the order: the boy who cried wolf. First he raised a false alarm (type 1). Then there was a wolf, and nobody came (type 2).

## Practice

Type 1 or type 2?

1. A spam filter puts an email from your grandmother into the spam.
2. A spam filter lets an advertisement through.
3. A test says "not significant", but the medicine does help.

Work it out.

4. A lab tests 200 things in which nothing is going on, at 5%. How many false alarms do you expect?
5. You test at 5%, and nothing is going on. How likely is a type 1 error?

1000 new ideas, 10% of them are good. A lab finds a good one with the chance 50%, and tests at 10%.

6. How many good ones does it find?
7. How many false alarms are there?
8. What share of its discoveries is wrong? Write a fraction.
9. The lab makes the line stricter, and changes nothing else. Will it find more of the good ideas?

:::solution Answers
1. Type 1
2. Type 2
3. Type 2
4. 10
5. 0.05
6. 50
7. 90
8. $`\dfrac{9}{14}`$
9. No
:::

## Self-check

> [!CHECK]
> - What's the difference between a type 1 and a type 2 error?
> - What happens to the misses if you make the line stricter?
> - Why can more than 5% of all discoveries be wrong?

## Checkpoint

A test that misses the loaded coin six times out of ten isn't worth much. How do you find that out before you start? [ST69](/tracks/statistics/st69-how-good-is-your-test).
