---
title: "NM37: More points, more trouble"
group: "Unit 3: Curves through points"
summary: A polynomial through many even points can swing wildly at the edges.
---
## What you'll learn

- what goes wrong with many points at even distances
- why it goes wrong at the edges
- what you can do instead

## A harmless curve

In 1901, Carl Runge looked at a friendly little hill:

```math
f(x) = \frac{1}{1 + 25x^2}
```

He took points on it at even distances from $`-1`$ to 1 and drew the polynomial through them. This is what you get with 11 points:

```graph
alt: The bell-shaped curve y = 1/(1 + 25 x squared) from -1 to 1, dashed, and the polynomial of degree 10 through 11 even points on it. In the middle, the two are close. Near both edges, the polynomial swings up to almost 2, where the curve is close to 0.
title: Eleven points, and wild edges
x: -1.1..1.1
y: -0.5..2.2
xstep: 0.5
ystep: 0.5
y = 1 - 3725/221*x^2 + 54525/442*x^4 - 51875/136*x^6 + 109375/221*x^8 - 390625/1768*x^10 for x in -1..1
dashed curve (t, 1/(1 + 25t^2)) for t in -1..1
point (-1, 0.0385)
point (-0.8, 0.0588)
point (-0.6, 0.1)
point (-0.4, 0.2)
point (-0.2, 0.5)
point (0, 1)
point (0.2, 0.5)
point (0.4, 0.2)
point (0.6, 0.1)
point (0.8, 0.0588)
point (1, 0.0385)
```

The polynomial goes through every single point, just as it should. In the middle, it's fine. But near the edges, it swings up to almost 2, where the true curve is close to 0.

So take more points! Here's the largest error:

| Points | Largest error |
|---|---|
| 5 | $`0.44`$ |
| 7 | $`0.62`$ |
| 11 | $`1.92`$ |
| 15 | $`7.19`$ |
| 19 | $`29.1`$ |

It gets worse and worse. This is called **Runge's phenomenon**.

## Two reasons that meet

Look at the error formula from [NM36](/tracks/numerical-methods/nm36-how-far-off-in-between) again. It has two parts:

- **The product of the distances.** With even places, it's small in the middle and large near the edges.
- **The derivatives.** For this hill, they grow so fast that $`n!`$ can't keep up.

For the sine, the second part is harmless, because its derivatives stay between $`-1`$ and 1. There, more points do help. But you often don't know the derivatives, and then a high degree is a bet.

## Small mistakes grow, too

There's more. Suppose that one of 11 measurements is wrong by 0.01. Then the curve moves by 0.01 times one of Lagrange's building blocks. Near the edges, the block of the middle point gets as large as 6. So a tiny mistake in the middle is six times as large at the edge, and with 21 points, the blocks are far worse. That's a touchy question, as in [NM11](/tracks/numerical-methods/nm11-touchy-questions).

## What helps

There are three ways out, and you'll learn all of them:

1. Put the points closer together at the edges. That's [NM38](/tracks/numerical-methods/nm38-crowd-the-edges).
2. Use many short, simple pieces instead of one long curve. That starts with [NM40](/tracks/numerical-methods/nm40-dot-to-dot).
3. Don't go through every point. That's [NM46](/tracks/numerical-methods/nm46-too-clever-for-the-data).

> [!PITFALL]
> "The curve goes through all my points" doesn't mean "the curve is right". Always look at a drawing between the points.

> [!TIP]
> `howclose(1/(1 + 25x^2), -1, 1, 11)` ([try it](/math#howclose%281%2F%281%20%2B%2025x%5E2%29%2C%20-1%2C%201%2C%2011%29)) compares the ways out. Try it with 15 points, and with $`\cos x`$ instead of the hill.

## Practice

Take $`f(x) = \frac{1}{1 + 25x^2}`$.

1. What's $`f(0)`$?
2. What's $`f(1)`$? Write a fraction.
3. What's $`f(0.2)`$?
4. Which degree does the polynomial through 11 points have at most?
5. You go from 11 even points to 19. Does the largest error get smaller?
6. Where are the swings: in the middle or near the edges?
7. For the places 0, 1, 2, 3 and 4, how large is the product of the distances at 0.5? Leave the sign out.
8. And at 1.5?
9. One value is wrong by 0.01. At some place, its building block is worth 6. By how much is the curve wrong there?

:::solution Answers
1. $`1`$.
2. $`\frac{1}{26}`$.
3. $`0.5`$. $`25 \cdot 0.04 = 1`$
4. $`10`$. One less than the number of points
5. No. It grows from 1.92 to 29.1.
6. Near the edges.
7. $`3.28125`$. $`0.5 \cdot 0.5 \cdot 1.5 \cdot 2.5 \cdot 3.5`$
8. $`1.40625`$. $`1.5 \cdot 0.5 \cdot 0.5 \cdot 1.5 \cdot 2.5`$. That's less than half as much.
9. $`0.06`$. $`0.01 \cdot 6`$
:::

## Self-check

> [!CHECK]
> - What happens near the edges if you take more and more even points?
> - Which two parts of the error formula are to blame?
> - Why is it harmless for the sine?

## Checkpoint

The trouble is at the edges. So what if you send more of your points there? It sounds like a small change. But it turns the worst method of this lesson into one of the best there is. [NM38](/tracks/numerical-methods/nm38-crowd-the-edges).
