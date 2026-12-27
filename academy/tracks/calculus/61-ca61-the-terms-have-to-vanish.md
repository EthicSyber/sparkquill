---
title: "CA61: The terms have to vanish"
group: "Unit 5: Series"
summary: If the terms don't go to 0, there's no sum. If they do, there still may be none.
---
## What you'll learn

- the quickest check for any series
- why it only works in one direction
- how a sum of tiny numbers grows past everything

## A check in five seconds

*Does $`\frac{1}{2} + \frac{2}{3} + \frac{3}{4} + \frac{4}{5} + \dots`$ converge?* Far out, you add nearly 1 every time. The sums never settle.

In general: each term is the step from one partial sum to the next, $`a_n = s_n - s_{n-1}`$. If the sums settle on a number, the steps must go to 0. So:

> **If the terms $`a_k`$ don't go to 0, the series diverges.**

This also throws out $`1 - 1 + 1 - 1 + \dots`$ Its sums jump between 1 and 0 forever.

## It isn't enough

Terms that go to 0 prove nothing. The most famous example is the **harmonic series**:

```math
1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4} + \frac{1}{5} + \dots
```

Its terms go to 0. But around 1350, Nicole Oresme put them in groups, each twice as long as the one before:

```math
1 + \frac{1}{2} + \left(\frac{1}{3} + \frac{1}{4}\right) + \left(\frac{1}{5} + \frac{1}{6} + \frac{1}{7} + \frac{1}{8}\right) + \dots
```

In the first group, both numbers are at least $`\frac{1}{4}`$, so together they're at least $`\frac{1}{2}`$. In the next one, four numbers are at least $`\frac{1}{8}`$, which is $`\frac{1}{2}`$ again. **Every group adds at least one half**, and there are endlessly many groups. So the sum grows past every number.

```graph
alt: The first partial sums of the harmonic series as points: 1, 1.5, 1.83 and so on. They follow the curve of the logarithm, a bit above it, and they don't stop at any height.
title: The harmonic series climbs like a logarithm
x: -1..20.8
y: -0.4..4.4
xstep: 5
ystep: 1
dashed curve (t, ln(t)) for t in 0.7..20.8
text (15.5, 2.25) "ln x"
point (1, 1.0000)
point (2, 1.5000)
point (3, 1.8333)
point (4, 2.0833)
point (5, 2.2833)
point (6, 2.4500)
point (7, 2.5929)
point (8, 2.7179)
point (9, 2.8290)
point (10, 2.9290)
point (11, 3.0199)
point (12, 3.1032)
point (13, 3.1801)
point (14, 3.2516)
point (15, 3.3182)
point (16, 3.3807)
point (17, 3.4396)
point (18, 3.4951)
point (19, 3.5477)
point (20, 3.5977)
```

It takes its time. You need 11 numbers to get past 3, 12,367 to get past 10, and more than 272 million to get past 20. A computer that only shows the first sums won't warn you.

## Bricks over the edge

Stack bricks at the edge of a table. Each one sticks out a bit further than the one below. How far can you get? With the best placement, the top brick is $`\frac{1}{2} + \frac{1}{4} + \frac{1}{6} + \frac{1}{8} + \dots`$ brick lengths past the edge. That's half of the harmonic series, so there's **no limit**. Four bricks are enough for more than one whole length:

```math
\frac{1}{2}\left(1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4}\right) = \frac{25}{24}
```

## What you may do with a series

If two series converge, you can add them term by term, and take a common factor out:

```math
\sum_{k=1}^{\infty} \left(\frac{3}{2^k} + \frac{1}{3^k}\right) = 3 \cdot 1 + \frac{1}{2} = \frac{7}{2}
```

If one converges and the other diverges, the sum of both diverges. And the **first** thousand terms never decide anything. They change the value, but not whether there is one.

> [!PITFALL]
> "The terms go to 0, so it converges" is the most common mistake with series. The check can only say **no**. It never says yes.

> [!TIP]
> [`converges(1/n)`](/math#converges%281%2Fn%29) and [`converges(n/(n+1))`](/math#converges%28n%2F%28n%2B1%29%29) tell you why these two have no sum.

## Practice

Write "diverges" if the check says so, and "can't tell" if it says nothing.

1. $`\sum_{k=1}^{\infty} \dfrac{k}{2k + 1}`$
2. $`\sum_{k=1}^{\infty} \dfrac{1}{\sqrt{k}}`$
3. $`\sum_{k=1}^{\infty} (-1)^k`$
4. $`\sum_{k=1}^{\infty} \cos\left(\dfrac{1}{k}\right)`$
5. $`\sum_{k=1}^{\infty} \dfrac{k^2}{2^k}`$
6. $`\sum_{k=1}^{\infty} \left(1 + \dfrac{1}{k}\right)^k`$
7. $`\sum_{k=1}^{\infty} \dfrac{1}{k^2}`$
8. What's $`\sum_{k=1}^{\infty} \left(\dfrac{4}{5^k} - \dfrac{1}{2^k}\right)`$?
9. How far does the top brick stick out with 6 bricks, in brick lengths?

:::solution Answers
1. It diverges, because the terms go to $`\frac{1}{2}`$.
2. Can't tell, because the terms go to 0.
3. It diverges, because the terms jump between -1 and 1.
4. It diverges, because the terms go to 1.
5. Can't tell, because the terms go to 0.
6. It diverges, because the terms go to $`e`$.
7. Can't tell, because the terms go to 0.
8. $`0`$
9. $`\dfrac{49}{40}`$
:::

## Self-check

> [!CHECK]
> - Why must the terms of a convergent series go to 0?
> - How does grouping show that the harmonic series diverges?
> - Which answer can this check never give?

## Checkpoint

The harmonic series follows the logarithm in the picture. That's no accident: [CA62](/tracks/calculus/ca62-steps-and-curves).
