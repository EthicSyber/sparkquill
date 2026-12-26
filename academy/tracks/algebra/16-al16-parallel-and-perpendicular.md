---
title: "AL16: Parallel and perpendicular"
group: "Unit 2: Lines and systems"
summary: Tell from two slopes whether lines never meet or cross at a right angle, and build a line that does one or the other.
---
## What you'll learn

- how to spot parallel lines
- why perpendicular slopes multiply to -1
- how to find a parallel or perpendicular line through a point

## Parallel lines

Two lines are **parallel** when they run side by side and never meet. They're equally steep, so they have **the same slope** and different y-intercepts:

- $`y = 2x + 3`$ and $`y = 2x - 5`$ are parallel.
- $`y = 2x + 3`$ and $`6x - 3y = -9`$ look different. But the second one, solved for $`y`$, is $`y = 2x + 3`$. It's the same line twice.

So bring both into the form $`y = mx + b`$ before you compare. Two upright lines, such as $`x = 1`$ and $`x = 4`$, are parallel too.

## Perpendicular lines

Lines are **perpendicular** when they cross at a right angle, 90°, like the edges of a sheet of paper.

Take a line with a slope of $`\frac{3}{2}`$: 2 to the right, 3 up. Now turn the page a quarter turn to the left. What went right now goes up, and what went up now goes **left**. The step has become 3 to the left, 2 up, and its slope is $`\frac{2}{-3} = -\frac{2}{3}`$.

```graph
alt: A line through the origin with the step r to the right and u up, and the line that is perpendicular to it, with the step u to the left and r up.
x: -6..6
y: -6..6
size: equal
xstep: 1
ystep: 1
slider r = 2 (1..5 step 1)
slider u = 3 (1..5 step 1)
line (0, 0) (r, u)
line (0, 0) (-u, r)
segment (0, 0) (r, 0)
segment (r, 0) (r, u)
segment (0, 0) (-u, 0)
segment (-u, 0) (-u, r)
show "First slope" = u/r
show "Second slope" = -r/u
show "Multiplied" = (u/r)*(-r/u)
```

Two things happened to the slope: it was turned upside down, and it got the opposite sign. This is the **negative reciprocal**.

| Slope | Perpendicular slope |
|---|---|
| $`\frac{3}{2}`$ | $`-\frac{2}{3}`$ |
| $`4`$ | $`-\frac{1}{4}`$ |
| $`-\frac{1}{5}`$ | $`5`$ |

You can test it by multiplying. The two slopes of perpendicular lines always multiply to -1: $`\frac{3}{2} \cdot \left(-\frac{2}{3}\right) = -1`$.

> [!PITFALL]
> Do both: turn it over **and** change the sign. $`-4`$ and $`\frac{1}{4}`$ are perpendicular slopes. $`4`$ and $`\frac{1}{4}`$ aren't, and neither are $`4`$ and $`-4`$.

> [!NOTE]
> The rule leaves out one pair. A level line and an upright line are perpendicular, but the upright one has no slope to multiply.

## Build one through a point

*Find the line through $`(6, 1)`$ that is perpendicular to $`y = 3x - 2`$.*

The given slope is 3, so the new one is $`-\frac{1}{3}`$. The rest is [AL14](/tracks/algebra/al14-find-the-line):

```math
\begin{aligned}
1 &= -\frac{1}{3} \cdot 6 + b && \text{multiply} \\
1 &= -2 + b && \text{add 2 to both sides} \\
3 &= b
\end{aligned}
```

The line is $`y = -\frac{1}{3}x + 3`$.

For the **parallel** line through the same point, keep the slope of 3: $`1 = 3 \cdot 6 + b`$ gives $`b = -17`$, so it's $`y = 3x - 17`$.

> [!TIP]
> From the given line you need only its slope. Its y-intercept has nothing to do with the new line.

## What it's good for

Slopes can prove things about shapes. Do $`(0, 0)`$, $`(4, 2)`$ and $`(3, 4)`$ make a triangle with a right angle?

- from $`(0, 0)`$ to $`(4, 2)`$: $`\frac{2}{4} = \frac{1}{2}`$
- from $`(4, 2)`$ to $`(3, 4)`$: $`\frac{4 - 2}{3 - 4} = -2`$

$`\frac{1}{2} \cdot (-2) = -1`$, so yes, the right angle is at $`(4, 2)`$. A drawing can only make you suspect it.

## Practice

Are the lines parallel, perpendicular, the same, or none of these?

1. $`y = 3x + 1`$ and $`y = 3x - 4`$
2. $`y = \frac{1}{2}x`$ and $`y = -2x + 7`$
3. $`y = 5x`$ and $`y = -5x`$
4. $`2x + 4y = 8`$ and $`y = -\frac{1}{2}x + 2`$

Find the equation of the line.

5. Through $`(2, 3)`$, parallel to $`y = -4x + 1`$
6. Through $`(4, -1)`$, perpendicular to $`y = 2x + 5`$
7. Through $`(-3, 2)`$, perpendicular to $`y = -\frac{3}{4}x`$
8. Through $`(5, 8)`$, perpendicular to $`y = 1`$

:::solution Answers
1. Parallel. The slopes are the same, the intercepts aren't.
2. Perpendicular. The slopes multiply to -1.
3. None of these. They multiply to -25.
4. The same. Solved for $`y`$, the first one is the second one.
5. $`y = -4x + 11`$
6. $`y = -\frac{1}{2}x + 1`$
7. $`y = \frac{4}{3}x + 6`$
8. $`x = 5`$. The given line is level, so the new one is upright.
:::

## Self-check

> [!CHECK]
> - How do you see that two lines are parallel?
> - What's the slope of a line perpendicular to one with slope $`-\frac{2}{5}`$?
> - Why does a quarter turn change "2 right, 3 up" into "3 left, 2 up"?

## Checkpoint

You know when two lines never meet. Next: [AL17](/tracks/algebra/al17-two-equations-at-once), where you look for the place where they do.
