---
title: "CA20: The whole picture"
group: "Unit 2: What derivatives are good for"
summary: From a formula to a careful drawing, step by step.
---
## What you'll learn

- a checklist for drawing any function
- how two signs give you the shape of each piece
- how to check what a screen shows you

## Why draw by hand?

A computer draws faster. But it only shows a window, and it doesn't know what matters. With the checklist you know that nothing important is missing.

## Four shapes

Two signs together tell you what a piece of the curve looks like:

| | $`f''(x) > 0`$ | $`f''(x) < 0`$ |
|---|---|---|
| $`f'(x) > 0`$ | climbs, steeper and steeper | climbs, but flattens out |
| $`f'(x) < 0`$ | falls, but flattens out | falls, steeper and steeper |

Every curve is put together from these four pieces.

## The checklist

1. **Where does it live?** Which $`x`$ may go in?
2. **Axes.** Where does it cross them?
3. **Mirror.** Is it even or odd ([AT7](/tracks/algebra-2/at07-even-and-odd))? Then half the work is enough.
4. **Far out and near breaks.** Asymptotes ([PC46](/tracks/precalculus/pc46-up-and-away), [PC47](/tracks/precalculus/pc47-far-far-out)).
5. **First derivative.** Climbing, falling, hills and valleys.
6. **Second derivative.** Bends and inflection points.
7. **Draw** the special points first, then connect them.

## First example

Take $`f(x) = \frac{x}{x^2 + 1}`$. Every $`x`$ may go in. The only zero is 0. The function is odd, and far out it goes to 0.

```math
f'(x) = \frac{1 - x^2}{(x^2 + 1)^2} \qquad f''(x) = \frac{2x(x^2 - 3)}{(x^2 + 1)^3}
```

There's a valley at $`(-1, -\frac{1}{2})`$ and a hill at $`(1, \frac{1}{2})`$. The bend changes at $`-\sqrt{3}`$, $`0`$ and $`\sqrt{3}`$.

```graph
alt: The curve y = x over (x squared plus 1). It comes from 0 on the left, falls to a valley at (-1, -0.5), climbs through the origin to a hill at (1, 0.5) and goes back toward 0. Five points are marked: the valley, the hill and three inflection points.
title: One valley, one hill, three inflection points
x: -6..6
y: -1..1
xstep: 1
ystep: 0.5
y = x/(x^2 + 1)
point (-1, -0.5)
point (1, 0.5)
point (0, 0)
point (-sqrt(3), -sqrt(3)/4)
point (sqrt(3), sqrt(3)/4)
```

## An example with a wall

$`f(x) = \frac{x^2}{x - 1}`$ has a wall at $`x = 1`$. Divide, and you get $`x + 1 + \frac{1}{x - 1}`$. So far out, the curve follows the line $`y = x + 1`$.

```math
f'(x) = \frac{x(x - 2)}{(x - 1)^2} \qquad f''(x) = \frac{2}{(x - 1)^3}
```

There's a hill at $`(0, 0)`$ and a valley at $`(2, 4)`$. The hill is lower than the valley! That's possible because the wall is in between. Left of the wall everything bends downward, and right of it upward. There's still no inflection point, because there's no curve at 1.

```graph
alt: The curve y = x squared over (x minus 1) in two parts. Left of the dashed wall at x = 1 it has a hill at (0, 0). Right of it, it has a valley at (2, 4). Far out both parts follow the dashed line y = x + 1.
title: A wall, a hill and a valley
x: -5..7
y: -6..10
xstep: 1
ystep: 2
y = x^2/(x - 1)
dashed segment (1, -6) (1, 10)
dashed line (0, 1) (1, 2)
point (0, 0)
point (2, 4)
```

> [!PITFALL]
> Don't make tables across a wall. If there's a break at 1, the axis is cut there, even if no derivative is 0.

> [!TIP]
> [`sketch(x^2/(x - 1))`](/math#sketch%28x%5E2%2F%28x%20-%201%29%29) goes through the checklist and puts it all into one table.

## Practice

1. Where does $`f(x) = x^3 - 3x^2`$ meet the x-axis? Answer with all places.
2. Where is the inflection point of $`f(x) = x^3 - 3x^2`$?
3. What's the largest value of $`f(x) = \dfrac{1}{x^2 + 1}`$?
4. Which line does $`f(x) = \dfrac{2x + 1}{x - 3}`$ follow far out? Answer with an equation.
5. $`f'(x) > 0`$ and $`f''(x) < 0`$. What does this piece look like?
6. Where is the inflection point of $`f(x) = x e^{-x}`$?
7. How many hills and valleys does $`f(x) = x^4 - 2x^2`$ have, all together?
8. How high is the hill of $`f(x) = x + \dfrac{1}{x}`$?

:::solution Answers
1. $`0`$ or $`3`$
2. $`1`$
3. $`1`$
4. $`y = 2`$
5. It climbs, but flattens out.
6. $`2`$
7. $`3`$: two valleys and a hill between them.
8. $`-2`$, at $`x = -1`$.
:::

## Self-check

> [!CHECK]
> - What are the four shapes a piece can have?
> - What does the checklist start with?
> - How can a hill be lower than a valley?

## Checkpoint

So far you trusted that "slope above 0" means "climbs". Here's the reason: [CA21](/tracks/calculus/ca21-somewhere-in-between).
