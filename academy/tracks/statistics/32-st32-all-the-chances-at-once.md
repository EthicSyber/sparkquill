---
title: "ST32: All the chances at once"
group: "Unit 3: Distributions"
summary: A distribution lists everything that can happen, and how likely each of it is.
---
## What you'll learn

- what a distribution is
- how to read "at most" and "at least" from a table
- what it means that a distribution is uniform

## One list for everything

In the last unit, you asked for one chance at a time. Now put all of them side by side. A small bakery counts how many wedding cakes it sells in a week, and after some years it knows the chances:

| Cakes | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Chance | 0.1 | 0.2 | 0.35 | 0.25 | 0.1 |

> **A distribution says how the whole chance, which is 1, is spread over all possible values.**

Two things are true for every distribution: no chance is negative, and all of them add up to 1.

```graph
alt: Bars for the chance to sell 0, 1, 2, 3 and 4 cakes: 0.1, 0.2, 0.35, 0.25 and 0.1. The bar for 2 is the highest.
title: Cakes in a week
x: 0.3..5.7
y: -0.05..0.42
bars 0.1, 0.2, 0.35, 0.25, 0.1 "0, 1, 2, 3, 4"
```

You know this picture from data, where the bars counted what had happened. Here they say what you should expect. If you collect data for a very long time, one turns into the other.

## At most, at least

*How likely does the bakery sell at most 1 cake?* That's 0 or 1, so $`0.1 + 0.2 = 0.3`$.

*At least 2?* You could add three chances. Or you take the rest: $`1 - 0.3 = 0.7`$.

It's handy to keep a running total. It's called the **cumulative** distribution, and it always answers "at most":

| At most | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Chance | 0.1 | 0.3 | 0.65 | 0.9 | 1 |

*From 1 to 3 cakes?* Take "at most 3", and remove "at most 0": $`0.9 - 0.1 = 0.8`$.

> [!PITFALL]
> With whole numbers, a small word matters. "More than 2" is 3 or 4. "At least 2" is 2, 3 or 4. If you aren't sure, write down the values that count.

## The middle and the spread

Everything from the last unit still works. The expected value is $`0 \cdot 0.1 + 1 \cdot 0.2 + 2 \cdot 0.35 + 3 \cdot 0.25 + 4 \cdot 0.1 = 2.05`$ cakes. It's the point where the picture would balance.

## All alike

A fair die has the simplest distribution of all: six bars of the same height, $`\frac{1}{6}`$ each. It's called **uniform**. If there are $`n`$ values and all are alike, each one has the chance $`\frac{1}{n}`$.

Few things in life are uniform. But a small number of shapes comes up again and again, in very different places. If you know these shapes, you don't have to work out each chance from the start. That's what this unit is about.

> [!TIP]
> `expected([0, 1, 2, 3, 4], [0.1, 0.2, 0.35, 0.25, 0.1])` ([try it](/math#expected%28%5B0%2C%201%2C%202%2C%203%2C%204%5D%2C%20%5B0.1%2C%200.2%2C%200.35%2C%200.25%2C%200.1%5D%29)) finds the expected number of cakes, and "Draw the graph" shows the bars.

## Practice

A help desk gets 0, 1, 2, 3 or 4 calls in an hour. The chances for 0 to 3 calls are 0.25, 0.35, 0.15 and 0.1.

1. What's the chance of 4 calls?
2. How likely is at most 1 call?
3. How likely are at least 2 calls?
4. How likely is at least 1 call?
5. How many calls do you expect in an hour?

A spinner has 20 equal fields with the numbers 1 to 20.

6. How likely is a 13?
7. How likely is a number above 15?

Think it through.

8. Somebody gives you the chances 0.5, 0.4 and 0.2 for all three results. Can that be?
9. "At most 5" has the chance 0.8, and "at most 3" has the chance 0.45. How likely is 4 or 5?

:::solution Answers
1. 0.15
2. 0.6
3. 0.4
4. 0.75
5. 1.55
6. $`\frac{1}{20}`$
7. $`\frac{1}{4}`$
8. No
9. 0.35
:::

## Self-check

> [!CHECK]
> - What do all the bars of a distribution add up to?
> - Which question does the cumulative distribution answer?
> - How do you get "from 3 to 5" out of two running totals?

## Checkpoint

The first of the famous shapes comes from the simplest experiment there is: hit or miss, again and again. [ST33](/tracks/statistics/st33-hits-in-n-tries).
