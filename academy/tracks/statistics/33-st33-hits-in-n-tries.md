---
title: "ST33: Hits in n tries"
group: "Unit 3: Distributions"
summary: The same thing, tried again and again: how likely is each number of hits?
---
## What you'll learn

- how to find the chance of exactly k hits
- when you may use the binomial distribution
- what the numbers n and p do to its shape

## Five free throws

A basketball player hits a free throw with the chance 0.8. They throw five times. How likely are **exactly three** hits?

Take one way first: hit, hit, hit, miss, miss. Multiply along the branch: $`0.8^3 \cdot 0.2^2 = 0.02048`$.

But the three hits can come in other orders, too. Each of these ways has the same chance, because it has three hits and two misses. How many ways are there? Choose the three throws that go in: $`\binom{5}{3} = 10`$. So

```math
\binom{5}{3} \cdot 0.8^3 \cdot 0.2^2 = 10 \cdot 0.02048 = 0.2048
```

> **Exactly $`k`$ hits in $`n`$ tries have this chance:**

```math
P(X = k) = \binom{n}{k} \cdot p^k \cdot (1 - p)^{n - k}
```

Read it as a sentence: *the number of ways, times the chance of the hits, times the chance of the misses.*

## The whole picture

Do that for each number of hits:

| Hits | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Chance | 0.00032 | 0.0064 | 0.0512 | 0.2048 | 0.4096 | 0.32768 |

This is called the **binomial distribution**. Move the slider and watch the hill walk. With $`p = 0.5`$ it's symmetric, and near 0 or 1 it leans against the wall.

```graph
alt: Bars for the number of hits in 10 tries. A slider changes the chance of a hit from 0 to 1, and the hill of bars moves from the left to the right.
title: Hits in 10 tries
x: -0.8..10.8
y: -0.04..0.45
slider p = 0.8 (0..1 step 0.05)
binomial 10, p
```

## When does it fit?

Check four things:

- There's a fixed number of tries.
- Each try has just two results that matter: hit or miss.
- The chance is the same each time.
- The tries don't influence each other.

"Hit" only means the thing you count. It can be a broken lamp or a wrong answer.

*You draw 5 cards from a deck, and count the hearts.* That's **not** binomial. The cards aren't put back, so the chance changes. That's the case from [ST27](/tracks/statistics/st27-counting-for-chance). But if you ask 5 people out of a large city, it's so close to binomial that nobody can tell the difference.

> [!PITFALL]
> Don't forget $`\binom{n}{k}`$. $`0.8^3 \cdot 0.2^2`$ is the chance of one certain order, such as hits first and misses last. "Exactly three" leaves the order open.

> [!TIP]
> [`binompdf(5, 0.8, 3)`](/math#binompdf%285%2C%200.8%2C%203%29) works out one number of hits with every step, and [`binomial(5, 0.8)`](/math#binomial%285%2C%200.8%29) lists them all.

## Practice

You toss a fair coin.

1. 4 tosses. How likely are exactly 2 heads?
2. 5 tosses. How likely are exactly 3 heads?

A machine works with the chance 0.8 each day.

3. How likely does it work on exactly 2 of 3 days?
4. How likely does it work on all 3 days?

5. You roll a die 4 times. How likely is exactly one six?
6. 10% of the seeds in a bag don't grow. You plant 4. How likely do exactly 2 of them fail?

Is it binomial?

7. You take 6 pieces of candy from a box of 12 and eat them. You count the red ones.
8. You roll a die until you get a six, and count the rolls.

9. A test has the chance $`p`$ to fail. In two tries, exactly one failure has the chance 0.375, and $`p`$ is less than 0.5. What's $`p`$?

:::solution Answers
1. $`\frac{3}{8}`$
2. $`\frac{5}{16}`$
3. 0.384
4. 0.512
5. $`\frac{125}{324}`$
6. 0.0486
7. No
8. No
9. 0.25
:::

## Self-check

> [!CHECK]
> - What does each of the three factors in the formula stand for?
> - Which four things do you check first?
> - Why isn't drawing cards from a deck binomial?

## Checkpoint

One number of hits is one bar. Most questions want several bars at once. [ST34](/tracks/statistics/st34-at-most-at-least).
