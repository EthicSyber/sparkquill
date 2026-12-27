---
title: "CA77: A field full of slopes"
group: "Unit 6: Differential equations"
summary: Draw the slope at every point, and you can see the solutions without solving anything.
---
## What you'll learn

- how to draw a slope field, and how to read one
- how to find the places with the same slope
- what a slope field tells you about the far future

## A stroke at every point

Look at $`y' = x - y`$. No formula for $`y`$ in sight. But at every point, you know the slope the solution has there. At $`(3, 1)`$ it's $`3 - 1 = 2`$. At $`(1, 3)`$ it's $`1 - 3 = -2`$.

Draw a short stroke with that slope at many points, and you get the **slope field**. A solution is a curve that follows the strokes everywhere, like a leaf in a stream.

```graph
alt: The slope field of y' = x - y, with a movable point. The curve through it follows the strokes. Wherever you start, the curve bends toward the line y = x - 1 and then runs along it.
title: Drag the leaf into the stream
x: -4..4
y: -4..4
xstep: 1
ystep: 1
drag A = (-2, 1)
slopes x - y
follow x - y from A
dashed curve (t, t - 1) for t in -4..4
show "slope at the point" = A_x - A_y
```

You can see something in the picture that no single number tells you: all solutions end up near the dashed line $`y = x - 1`$.

And that line is a solution itself. Its slope is 1, and $`x - y = x - (x - 1) = 1`$. It fits.

## Where is the slope the same?

You don't have to draw stroke after stroke. Ask where the slope has a certain value.

*Where are the strokes of $`y' = x - y`$ flat?* Where $`x - y = 0`$, so along the line $`y = x`$. Every solution has its turning point there. *Where is the slope 2?* Where $`y = x - 2`$. Each of these lines carries parallel strokes.

## Two special kinds

- If only $`x`$ stands on the right, as in $`y' = 2x`$, the strokes above each other are parallel. The solutions are one curve, moved up and down. That's the $`+\,C`$.
- If only $`y`$ stands on the right, as in $`y' = y - 2`$, the strokes next to each other are parallel. The solutions are one curve, moved sideways. It doesn't matter when you start.

## Two solutions never cross

If two solutions met at a point, they'd have the same slope there, and the same start. But through one point, there's only one way to go on. That's true whenever the right side is smooth.

> [!PITFALL]
> A slope field isn't a graph of $`y'`$. The height of a point is $`y`$, and the slope is the tilt of the stroke.

> [!TIP]
> Type [`y' = x - y, y(0) = 1`](/math#y%27%20%3D%20x%20-%20y%2C%20y%280%29%20%3D%201) and press "Draw the graph" to see the field and the solution. In your own decks, two lines are enough: `slopes x - y` and `follow x - y from (0, 1)`.

## Practice

What's the slope of the solution at this point?

1. $`y' = x - y`$ at $`(5, 2)`$
2. $`y' = x y`$ at $`(2, -3)`$
3. $`y' = x^2 + y^2`$ at $`(1, 2)`$

Now the whole field.

4. Where are the strokes of $`y' = x + y`$ flat?
5. Where do the strokes of $`y' = x + y`$ have the slope 1?
6. Which straight line solves $`y' = x + y`$?
7. At which heights are the strokes of $`y' = y^2 - 4`$ flat?
8. Which strokes of $`y' = \cos y`$ are parallel, the ones above each other or the ones next to each other?

:::solution Answers
1. 3
2. $`-6`$
3. 5
4. On the line $`y = -x`$.
5. On the line $`y = 1 - x`$.
6. $`y = -x - 1`$. Its slope is $`-1`$, and $`x + y`$ is $`-1`$ along it.
7. At $`y = 2`$ and $`y = -2`$.
8. The ones next to each other, because there's no $`x`$ on the right side.
:::

## Self-check

> [!CHECK]
> - What does one stroke in a slope field say?
> - How do you find all the flat strokes at once?
> - Why can't two solutions cross?

## Checkpoint

A leaf drifts along without knowing any formula. A computer does the same, step by step: [CA78](/tracks/calculus/ca78-step-by-step).
