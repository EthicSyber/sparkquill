---
title: "ST18: Every possible result"
group: "Unit 2: Chance"
summary: List them all, and most questions about chance become questions about counting.
---
## What you'll learn

- how to list all results of an experiment
- why there are 36 results with two dice
- how to use tables, lists and trees

## Two coins

You toss two coins. How likely is one head and one tail? There seem to be three results: two heads, two tails, one of each. So $`\frac{1}{3}`$?

Write down what each coin does:

> HH, HT, TH, TT

There are **four** results, and they are equally likely. Two of them have one head and one tail. So the chance is $`\frac{2}{4} = \frac{1}{2}`$.

HT and TH look the same if you only count heads. But they're two ways to get there. Imagine that one coin is gold and the other one silver, and it's clear.

> **The sample space is the list of all possible results.** Choose it so that all of them are equally likely, and then count.

## Two dice

With two dice, a table helps. The rows are for the first die, the columns are for the second, and each field shows the sum:

| | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| **1** | 2 | 3 | 4 | 5 | 6 | 7 |
| **2** | 3 | 4 | 5 | 6 | 7 | 8 |
| **3** | 4 | 5 | 6 | 7 | 8 | 9 |
| **4** | 5 | 6 | 7 | 8 | 9 | 10 |
| **5** | 6 | 7 | 8 | 9 | 10 | 11 |
| **6** | 7 | 8 | 9 | 10 | 11 | 12 |

There are $`6 \cdot 6 = 36`$ results. A sum of 7 is there 6 times, so

```math
P(7) = \frac{6}{36} = \frac{1}{6}
```

A sum of 12 is there only once, so its chance is $`\frac{1}{36}`$. The sums from 2 to 12 are **not** equally likely.

```graph
alt: A bar chart of how many of the 36 results give each sum of two dice, from 1 way for 2, up to 6 ways for 7, and down to 1 way for 12.
title: In how many ways you get each sum
x: 0.3..11.7
y: -0.9..7
ystep: 1
bars 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1 "2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12"
```

The same table answers other questions. *How likely is the same number on both dice?* That's the diagonal, 6 fields, so $`\frac{6}{36} = \frac{1}{6}`$. *How likely is a sum of 10 or more?* Count 3 + 2 + 1 fields: $`\frac{6}{36} = \frac{1}{6}`$ again.

> [!PITFALL]
> 4 and 3 is one result, and 3 and 4 is another one. But 3 and 3 is only one. That's why a sum of 6 has 5 ways and not 6: 1 + 5, 2 + 4, 3 + 3, 4 + 2, 5 + 1.

## Three steps or more

A table has only two directions. For three coins, go through the first one, then the second, then the third. Change the last one fastest, and you won't forget any:

> HHH, HHT, HTH, HTT, THH, THT, TTH, TTT

That's $`2 \cdot 2 \cdot 2 = 8`$ results. Exactly two heads: HHT, HTH and THH, so $`\frac{3}{8}`$.

> **If one step has $`a`$ results and the next one always has $`b`$, there are $`a \cdot b`$ results together.**

You can draw it as a **tree**. Each branch is one result of a step, and each way from the left to the right is one result of the whole experiment.

```graph
alt: A tree for two coins. The first toss branches into heads and tails, and each of these branches into heads and tails again. There are four ways from left to right.
title: Two coins as a tree
grid: none
x: -0.4..7.6
y: -1.97..1.97
segment (0, 0) (2.2, 0.95)
segment (3.3, 0.95) (5.5, 1.425)
segment (3.3, 0.95) (5.5, 0.475)
segment (0, 0) (2.2, -0.95)
segment (3.3, -0.95) (5.5, -0.475)
segment (3.3, -0.95) (5.5, -1.425)
text (1.1, 0.715) "1/2"
text (2.75, 0.95) "heads"
text (4.4, 1.407) "1/2"
text (6.3, 1.425) "heads"
text (4.4, 0.492) "1/2"
text (6.3, 0.475) "tails"
text (1.1, -0.715) "1/2"
text (2.75, -0.95) "tails"
text (4.4, -0.492) "1/2"
text (6.3, -0.475) "heads"
text (4.4, -1.407) "1/2"
text (6.3, -1.425) "tails"
```

> [!TIP]
> [`dice(2)`](/math#dice%282%29) makes the table of sums, and [`dice(3)`](/math#dice%283%29) does it for three dice. "Draw the graph" shows the bars.

## Practice

You roll two dice.

1. How likely is a sum of 8?
2. How likely is a sum of 3?
3. How likely are two even numbers?
4. How likely are two numbers above 3?

You toss three coins.

5. How likely are three heads?
6. How likely is exactly one head?
7. How likely are more heads than tails?

You toss a coin and roll a die.

8. How many results are there?
9. How likely are heads and a six?

:::solution Answers
1. $`\frac{5}{36}`$
2. $`\frac{1}{18}`$
3. $`\frac{1}{4}`$
4. $`\frac{1}{4}`$
5. $`\frac{1}{8}`$
6. $`\frac{3}{8}`$
7. $`\frac{1}{2}`$
8. 12
9. $`\frac{1}{12}`$
:::

## Self-check

> [!CHECK]
> - What is a sample space?
> - Why does a sum of 7 come more often than a sum of 3?
> - Why are HT and TH two results?

## Checkpoint

You can count one event now. What about this **or** that, and what about **not**? [ST19](/tracks/statistics/st19-or-and-not).
