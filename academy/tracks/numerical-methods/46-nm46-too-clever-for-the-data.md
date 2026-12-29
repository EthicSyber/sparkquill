---
title: "NM46: Too clever for the data"
group: "Unit 3: Curves through points"
summary: A curve that goes through every noisy point has learned the noise.
---
## What you'll learn

- why a perfect fit can be a bad sign
- how to test a curve on points that it hasn't seen
- how to choose the degree

## Five points with noise

A plant grows. You measure once a week, with a ruler and a shaky hand:

| Week | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Height in cm | 1 | 2.8 | 5.1 | 7.2 | 8.9 |

There's a polynomial of degree 4 through all five points. And there's the best line from [LA55](/tracks/linear-algebra/la55-the-best-line), $`y = 0.96 + 2.02x`$, which misses each of them by a few millimeters. Which one do you believe?

```graph
alt: Five measured points that rise almost evenly from (0, 1) to (4, 8.9), and a sixth one at (5, 11.2) that isn't used. The line through the cloud passes close to it. The polynomial of degree 4 through all five points, dashed, turns away after the last one and misses it by more.
title: Which one finds the next week?
x: -0.6..5.8
y: -1..13
xstep: 1
ystep: 2
y = 0.96 + 2.02x for x in -0.3..5.5
dashed curve (t, 1 + 143/120*t + 199/240*t^2 - 29/120*t^3 + 1/48*t^4) for t in -0.3..5.4
point (0, 1)
point (1, 2.8)
point (2, 5.1)
point (3, 7.2)
point (4, 8.9)
hollow point (5, 11.2)
```

A week later, the plant is 11.2 cm high. The line says 11.06. The "perfect" curve says 10.5, and it's five times as far off. It did exactly what you asked for. It went through every point, and so it learned your shaky hand by heart. This is called **overfitting**.

## The hidden point

How can you notice it before the next week? Play hide and seek with your own data:

1. Hide one point.
2. Fit the curve to all the others.
3. Look how far it is from the hidden point, and square that.
4. Do this for every point, and add up the squares.

This is called **leave-one-out**. For the plant, it looks like this:

| Degree | Squares, all points known | Squares, point hidden |
|---|---|---|
| 0 | $`40.9`$ | $`63.9`$ |
| 1 | $`0.096`$ | $`0.28`$ |
| 2 | $`0.085`$ | $`1.42`$ |
| 3 | $`0.0036`$ | $`0.54`$ |

The middle column gets smaller and smaller. It always does, because a higher degree can do everything that a lower one can. So it can't tell you when to stop. The last column can: it's smallest for degree 1. **Take the line.**

> **A curve isn't good if it knows its points. It's good if it can guess the ones that it doesn't know.**

## Too simple is wrong, too

Degree 0 is a flat line at the mean. It's calm, and it misses everything. So there are two mistakes, and the best curve is between them:

- **Too simple:** it doesn't see what's there.
- **Too clever:** it sees things that aren't there.

People who teach computers to recognize pictures or to predict the weather fight with this every day. Their models have millions of numbers instead of five. That's why they always keep some data hidden, and only use it for the final test.

## Through the points or not?

- Your values are **exact**, such as values of a function? Then go through them.
- Your values are **measured**? Then pass close by, with fewer numbers than points. In [LA56](/tracks/linear-algebra/la56-any-curve-you-like), you've learned how to find the best curve of each kind.

> [!PITFALL]
> If you look at the hidden data and then change your curve, it isn't hidden anymore. You need new data for an honest test.

> [!TIP]
> `leaveout([0, 1], [1, 2.8], [2, 5.1], [3, 7.2], [4, 8.9])` ([try it](/math#leaveout%28%5B0%2C%201%5D%2C%20%5B1%2C%202.8%5D%2C%20%5B2%2C%205.1%5D%2C%20%5B3%2C%207.2%5D%2C%20%5B4%2C%208.9%5D%29)) plays hide and seek for each degree.

## Practice

Play it by hand with $`(0, 0)`$, $`(1, 3)`$ and $`(2, 4)`$. First with lines:

1. Hide the middle point. What does the line through the others say at 1?
2. What's the square of the gap?
3. Hide the last point. What does the line through the first two say at 2?
4. Hide the first point. What does the line through the last two say at 0?
5. Add up all three squares.
6. Now with degree 0, the mean of the other two. Hide $`(0, 0)`$. What's the square of the gap?
7. The three squares for degree 0 are your last answer, 1 and 6.25. What do they add up to?
8. Which degree wins?
9. You have 8 points. Which degree goes through all of them, no matter how noisy they are?

:::solution Answers
1. $`2`$. Halfway between 0 and 4
2. $`1`$. $`(3 - 2)^2`$
3. $`6`$. And the square of the gap is $`(4 - 6)^2 = 4`$.
4. $`2`$. And the square of the gap is $`(0 - 2)^2 = 4`$.
5. $`9`$. $`1 + 4 + 4`$
6. $`12.25`$. The mean of 3 and 4 is 3.5.
7. $`19.5`$.
8. $`1`$. 9 is less than 19.5.
9. $`7`$. One less than the number of points
:::

## Self-check

> [!CHECK]
> - Why does the fit to the known points always get better with a higher degree?
> - What does leave-one-out measure?
> - When should a curve go through every point, and when not?

## Checkpoint

You know many curves now: polynomials, broken lines, splines, Bézier curves and best fits. It's time to put them in order, so that you pick the right one when it counts. [NM47](/tracks/numerical-methods/nm47-which-curve).
