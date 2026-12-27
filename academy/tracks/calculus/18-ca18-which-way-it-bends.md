---
title: "CA18: Which way it bends"
group: "Unit 2: What derivatives are good for"
summary: The second derivative tells a smile from a frown, and a valley from a hill.
---
## What you'll learn

- what the second derivative says about the shape
- how to find inflection points
- the second derivative test

## Smile and frown

The second derivative is the slope of the slope ([CA14](/tracks/calculus/ca14-slopes-of-slopes)).

- $`f''(x) > 0`$: the slope grows. The curve bends **upward**, like a smile. It's called *concave up*.
- $`f''(x) < 0`$: the slope shrinks. The curve bends **downward**, like a frown. It's called *concave down*.

Bending upward isn't the same as climbing. The left half of a smile falls!

Move the tangent along the curve. Where the curve bends downward, the tangent lies above it. Where it bends upward, the tangent lies below:

```graph
alt: The curve y = x cubed over 4 minus x with a tangent that a slider moves from -3 to 3. Left of 0 the curve bends downward and the tangent lies above it. Right of 0 it bends upward and the tangent lies below it. The second derivative is shown.
title: A tangent on each side of the curve
x: -4..4
y: -4..4
xstep: 1
ystep: 1
slider a = -1.5 (-3..3 step 0.1)
y = x^3/4 - x
dashed segment (a - 1.2, a^3/4 - a - 1.2*(3a^2/4 - 1)) (a + 1.2, a^3/4 - a + 1.2*(3a^2/4 - 1))
point (a, a^3/4 - a)
show "second derivative at a" = 3a/2
```

## Inflection points

A place where the bend changes is an **inflection point**. Take the curve from the last lesson:

```math
\begin{aligned}
\begin{aligned}
f(x) &= x^3 - 6x^2 + 9x + 1 \\
f'(x) &= 3x^2 - 12x + 9 \\
f''(x) &= 6x - 12
\end{aligned}
\end{aligned}
```

The second derivative is 0 at 2, below 0 before, and above 0 after. So the curve changes from a frown to a smile at $`(2, 3)`$, exactly halfway between the hill and the valley.

You hear about inflection points in the news. *"The number of cases still rises, but more slowly every day."* The number climbs, and its slope shrinks. So the inflection point is behind us, and the top is ahead.

## The second derivative test

At a level place, the bend tells you what's there:

| $`f'(c)`$ | $`f''(c)`$ | What's at $`c`$ |
|---|---|---|
| $`0`$ | above 0 | a smile, so a valley |
| $`0`$ | below 0 | a frown, so a hill |
| $`0`$ | $`0`$ | the test says nothing |

For the curve above, $`f''(1) = -6`$ means a hill, and $`f''(3) = 6`$ means a valley. No table of signs needed.

If both are 0, everything is possible. At 0, $`x^4`$ has a valley, $`-x^4`$ has a hill, and $`x^3`$ has a terrace. Then go back to the first derivative and look at the signs.

> [!PITFALL]
> $`f''(c) = 0`$ alone doesn't make an inflection point. For $`x^4`$, the second derivative $`12x^2`$ is 0 at 0, but it's above 0 on both sides. The bend has to **change**.

> [!TIP]
> [`bends(x^3 - 6x^2 + 9x + 1)`](/math#bends%28x%5E3%20-%206x%5E2%20%2B%209x%20%2B%201%29) shows how a curve bends in each piece.

## Practice

1. Does $`f(x) = 5 - x^2`$ bend upward or downward?
2. Where is the inflection point of $`f(x) = x^3 - 9x^2`$?
3. Where does $`f(x) = x^4 - 6x^2`$ bend downward?
4. $`f(x) = x^3 - 12x`$. What's $`f''(2)`$?
5. What does $`f(x) = x^3 - 12x`$ have at 2?
6. $`f'(7) = 0`$ and $`f''(7) = -3`$. What's at 7?
7. Where are the inflection points of $`f(x) = x^4 - 24x^2`$?
8. $`f(x) = x^6`$. Is there an inflection point at 0?

:::solution Answers
1. Downward, because $`f''(x) = -2`$.
2. $`3`$
3. $`-1 < x < 1`$, because $`f''(x) = 12x^2 - 12`$.
4. $`12`$
5. A valley. It's level there and bends upward.
6. A hill.
7. $`-2`$ or $`2`$
8. No. $`f''(x) = 30x^4`$ is above 0 on both sides.
:::

## Self-check

> [!CHECK]
> - Can a curve fall and bend upward at the same time?
> - What has to happen at an inflection point?
> - When does the second derivative test say nothing?

## Checkpoint

A hill is higher than its neighbors. But is it the highest place of all? [CA19](/tracks/calculus/ca19-the-highest-of-all).
