---
title: "NM49: The bend from three points"
group: "Unit 4: Slopes and areas from numbers"
summary: Two neighbors and the middle tell you how strongly a curve bends.
---
## What you'll learn

- how to estimate a second derivative from three values
- what the numbers 1, −2, 1 mean
- how to find a hidden mistake in a table

## Is it bending?

Three posts stand in a row, all at the same distance. Their tops are at 5, 8 and 9 meters. Are they on one line?

If they were, the middle one would be at the mean of the two others, at $`\frac{5 + 9}{2} = 7`$. But it's at 8, so it sticks out by 1. The row bends down.

That's the whole idea: **a curve bends as much as the middle is away from the mean of its neighbors.**

```graph
alt: The curve y = 3 - x^2/2 with the points at -1.4, 0 and 1.4. A slider moves the outer points. The middle of the line between them is below the curve, and a segment shows the gap.
title: The gap shows the bend
x: -2.6..2.6
y: -0.6..3.6
xstep: 1
ystep: 1
slider h = 1.4 (0.4..2 step 0.2)
y = 3 - x^2/2 for x in -2.4..2.4
dashed segment (-h, 3 - h^2/2) (h, 3 - h^2/2)
segment (0, 3) (0, 3 - h^2/2)
point (-h, 3 - h^2/2)
point (h, 3 - h^2/2)
point (0, 3)
hollow point (0, 3 - h^2/2)
show "gap" = h^2/2
show "bend" = -2*(h^2/2)/h^2
```

## The formula

The slope from the left is $`\frac{8 - 5}{1} = 3`$, and the slope to the right is $`\frac{9 - 8}{1} = 1`$. The slope has changed by $`-2`$ over one step. The second derivative is how fast the slope changes, as in [CA14](/tracks/calculus/ca14-slopes-of-slopes). So it's about $`-2`$.

In letters, the slope of the slopes is

```math
f''(x) \approx \frac{f(x + h) - 2 f(x) + f(x - h)}{h^2}
```

Check it with the posts: $`\frac{9 - 2 \cdot 8 + 5}{1} = -2`$.

The numbers **1, −2, 1** say how much each value counts. They add up to 0, because a flat line doesn't bend.

## How good is it?

Look at $`\sin x`$ at 1 again. The true second derivative is $`-\sin 1 \approx -0.841471`$.

| Step | Estimate | Error |
|---|---|---|
| $`0.1`$ | $`-0.840770`$ | $`0.0007`$ |
| $`0.01`$ | $`-0.841464`$ | $`0.000007`$ |

Ten times smaller, a hundred times better. That's the order 2 again. The error is about $`\frac{h^2}{12}`$ times the fourth derivative. So for polynomials up to $`x^3`$, the formula is exact.

## Find the typing mistake

Somebody typed in the values of a smooth curve at even steps: 1, 4, 9, 16, 52, 36, 49. Look at the bends, one after the other:

| Values | Bend |
|---|---|
| 1, 4, 9 | $`2`$ |
| 4, 9, 16 | $`2`$ |
| 9, 16, 52 | $`29`$ |
| 16, 52, 36 | $`-52`$ |
| 52, 36, 49 | $`29`$ |

The bends jump around the 52. It should be 25. The second difference makes small mistakes loud. That's helpful here, and it'll be a problem in [NM52](/tracks/numerical-methods/nm52-noise-eats-slopes).

## Where you'll meet it

Heat flows from warm to cold. A spot gets warmer if its neighbors are warmer on average. So its change is given by exactly this bend. Weather models, sound and the blur of a photo are all built on **1, −2, 1**.

> [!PITFALL]
> Divide by $`h^2`$, not by $`2h`$ and not by $`h`$. With $`h = 0.1`$, that's 0.01.

> [!TIP]
> `bendat(sin(x), 1, 0.1)` ([try it](/math#bendat%28sin%28x%29%2C%201%2C%200.1%29)) shows the three values and what they say.

## Practice

1. The values are 2, 3 and 8 with the step 1. What's the bend in the middle?
2. The values are 10, 7 and 4. What's the bend?
3. The values are 1, 1.5 and 3 with the step 0.5. What's the second derivative, about?
4. $`f(x) = x^2`$ at 7 with $`h = 2`$. What does the formula say?
5. $`f(x) = x^4`$ at 0 with $`h = 1`$. What does the formula say?
6. What's the true second derivative there?
7. A car is at 0, 10 and 24 meters after 0, 1 and 2 seconds. What's its acceleration in m/s²?
8. The two neighbors of a spot have 20 °C and 26 °C, and the spot has 25 °C. Does it get warmer or colder?
9. An estimate is off by 0.08. You make the step half as large. What's the error now, about?

:::solution Answers
1. $`4`$. $`2 - 6 + 8`$
2. $`0`$. They're on one line.
3. $`4`$. $`\frac{1 - 3 + 3}{0.25}`$
4. $`2`$. $`\frac{25 - 98 + 81}{4}`$
5. $`2`$. $`1 - 0 + 1`$
6. $`0`$. $`12 \cdot 0^2`$
7. $`4`$. $`0 - 20 + 24`$
8. Colder. The mean of the neighbors is 23 °C, and that's less than 25 °C.
9. $`0.02`$. A quarter
:::

## Self-check

> [!CHECK]
> - What does the mean of the neighbors have to do with the bend?
> - Why do the numbers 1, −2 and 1 add up to 0?
> - Why do you divide by the square of the step?

## Checkpoint

The numbers 1, −2, 1 for the bend, and −1, 0, 1 for the slope: where do such numbers come from? Can you make your own, with more neighbors? [NM50](/tracks/numerical-methods/nm50-more-neighbors).
