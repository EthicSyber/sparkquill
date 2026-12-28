---
title: "ST27: Counting for chance"
group: "Unit 2: Chance"
summary: Ways you want over all ways, with numbers too large to list.
---
## What you'll learn

- how to find chances with combinations
- how unlikely it is to win the lottery
- how to count heads in many tosses

## Good ones and others

A box holds 10 light bulbs, and 3 of them are broken. You take 4 without looking. How likely is exactly one broken?

All ways to take 4 of 10: $`\binom{10}{4} = 210`$, and they're equally likely. For the ones you want, choose 1 of the 3 broken ones **and** 3 of the 7 good ones:

```math
\frac{\binom{3}{1} \cdot \binom{7}{3}}{\binom{10}{4}} = \frac{3 \cdot 35}{210} = \frac{1}{2}
```

> **Sort the things into two kinds. Choose from each kind, multiply, and divide by all ways.**

Look at the numbers: on top, $`3 + 7 = 10`$ and $`1 + 3 = 4`$. They always have to add up to the numbers below. That's a quick check.

You could also use a tree, as in [ST22](/tracks/statistics/st22-without-putting-back). The broken one can come first, second, third or last, so there are four ways with $`\frac{3 \cdot 7 \cdot 6 \cdot 5}{10 \cdot 9 \cdot 8 \cdot 7} = \frac{1}{8}`$ each. It's the same: $`4 \cdot \frac{1}{8} = \frac{1}{2}`$.

## The lottery

In a common lottery, 6 of 49 numbers are drawn. There are

```math
\binom{49}{6} = 13983816
```

ways, and one of them is yours. So the chance is about 1 in 14 million. If you buy two tickets every week, you can expect to win once in about 134000 years.

And three right numbers? 3 of the 6 right ones, and 3 of the 43 wrong ones:

```math
\frac{\binom{6}{3} \cdot \binom{43}{3}}{\binom{49}{6}} = \frac{246820}{13983816} \approx 0.0177
```

That's about 1 in 57.

> [!NOTE]
> 1, 2, 3, 4, 5, 6 is exactly as likely as any other ticket. It only looks special. But many people play it, so if it ever wins, they all have to share.

## Cards

*How likely is a hand of 5 cards with only hearts?* $`\binom{13}{5} = 1287`$ hands out of 2598960, so about 0.0005. For any of the four suits, it's 4 times that, about 0.002. Poker players call it a flush, and they wait for it for about 500 hands.

## Heads and tails

You toss a coin 5 times. How likely are exactly 2 heads? There are $`2^5 = 32`$ equally likely results. The ones you want have two H among five places. So choose the places for the H:

```math
\frac{\binom{5}{2}}{2^5} = \frac{10}{32} = \frac{5}{16}
```

```graph
alt: A bar chart of the number of ways to get 0 to 5 heads in five tosses: 1, 5, 10, 10, 5, 1.
title: Heads in five tosses: a row of Pascal's triangle
x: 0.3..6.7
y: -1.4..11.8
ystep: 2
bars 1, 5, 10, 10, 5, 1 "0, 1, 2, 3, 4, 5"
```

That's row 5 of Pascal's triangle. For many tosses, the bars take on a shape that you'll meet again and again in the next unit.

> [!PITFALL]
> Count top and bottom in the same way. If the order doesn't matter on top, it mustn't matter below either.

> [!TIP]
> [`draws(3, 10, 4, 1)`](/math#draws%283%2C%2010%2C%204%2C%201%29) solves the light bulbs: 3 broken ones in 10, you take 4, and 1 of them is broken.

## Practice

A box holds 10 bulbs, and 3 are broken. You take 4.

1. How likely is none broken?
2. So how likely is at least one broken?

A group has 4 women and 2 men. You choose 3 of them without looking.

3. How likely are exactly 2 women among them?

You toss a coin.

4. 4 tosses. How likely are exactly 2 heads?
5. 6 tosses. How likely are exactly 3 heads?

Cards and lotteries.

6. In a small lottery, 3 of 10 numbers are drawn. How likely are all 3 right?
7. In 2 of 8 envelopes there's money. You open 1. How likely do you find some?
8. How likely is a hand of 5 cards in which all have the same suit? It's 4 times 1287 out of 2598960. Shorten the fraction.
9. Is the ticket 7, 14, 21, 28, 35, 42 less likely to win than the ticket 5, 11, 12, 30, 41, 46?

:::solution Answers
1. $`\frac{1}{6}`$
2. $`\frac{5}{6}`$
3. $`\frac{3}{5}`$
4. $`\frac{3}{8}`$
5. $`\frac{5}{16}`$
6. $`\frac{1}{120}`$
7. $`\frac{1}{4}`$
8. $`\frac{33}{16660}`$
9. No
:::

## Self-check

> [!CHECK]
> - How do you count the ways to get a certain mix?
> - How can you check that the numbers in your formula fit?
> - Why are the numbers for heads in Pascal's triangle?

## Checkpoint

You know how likely each result is. What does it bring you in the long run? [ST28](/tracks/statistics/st28-what-to-expect).
