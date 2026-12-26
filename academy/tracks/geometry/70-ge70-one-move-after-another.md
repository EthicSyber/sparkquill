---
title: "GE70: One move after another"
group: "Unit 8: Coordinates and moving shapes"
summary: Two mirrors make a turn or a slide. So everything is made of mirrors.
---
## What you'll learn

- why the order of moves can matter
- what two reflections do together
- what "congruent" really means

## The order matters

Turn $`(3, 0)`$ by 90° counterclockwise around the origin, and then move it 2 to the right: first $`(0, 3)`$, then $`(2, 3)`$.

Now the other way around: move it first, to $`(5, 0)`$, and then turn it. It ends at $`(0, 5)`$.

> **With moves of different kinds, the order usually makes a difference.** Put your socks on first, then your shoes.

## Two parallel mirrors

Reflect over the line $`x = 1`$, then over the line $`x = 4`$. *Where does a point end up?* Move the slider:

```graph
alt: Two upright dashed mirrors at x = 1 and x = 4. A point P that a slider moves, its image after the first mirror, and its image after both. The last one is always 6 to the right of P.
size: equal
x: -3..9
y: -1..5
xstep: 1
ystep: 1
slider p = -1 (-2..2 step 0.5)
dashed line (1, 0) (1, 1)
dashed line (4, 0) (4, 1)
point (p, 1) "P"
point (2 - p, 2) "P'"
point (6 + p, 3) "P''"
segment (p, 1) (2 - p, 1)
segment (2 - p, 2) (6 + p, 2)
segment (2 - p, 1) (2 - p, 2)
segment (6 + p, 2) (6 + p, 3)
show "P" = p
show "After both" = 6 + p
```

(The heights are different only so that the points don't lie on top of each other.)

The first mirror takes $`x`$ to $`2 - x`$, and the second one takes that to $`8 - (2 - x) = x + 6`$. So every point moves 6 to the right, wherever it started. The mirrors are 3 apart.

> **Two reflections over parallel mirrors make a translation by twice their distance.**

## Two mirrors that cross

Reflect $`(x, y)`$ over the x-axis: $`(x, -y)`$. Then over the y-axis: $`(-x, -y)`$. That's a turn by 180°. The mirrors cross at 90°, and the turn is twice that.

> **Two reflections over mirrors that cross make a rotation around the crossing, by twice the angle between them.**

A kaleidoscope works like that: two mirrors at 60° turn each image by 120°.

> [!TIP]
> Each reflection swaps left and right hands. Two swap them twice, so nothing is swapped. That's why two reflections can only be a slide or a turn.

## What congruent means

In [GE11](/tracks/geometry/ge11-congruent-triangles), two triangles were congruent when they fit on each other. Now you can say it exactly:

> **Two shapes are congruent when a sequence of slides, turns and reflections takes one to the other.**

These moves are the only ones that keep all distances. And because slides and turns are made of two mirrors, mirrors alone would do. Three of them are always enough: the first one brings $`A`$ to its place, the second one brings $`B`$ there, and if the third corner is on the wrong side, the third one flips it over.

> [!PITFALL]
> Two congruent shapes don't always fit by sliding and turning. Your left shoe is congruent to the right one, but you need a mirror to get from one to the other.

There's one move left that you leave behind on every beach: slide and mirror at the same time. Your footprints go left, right, left, right. It's called a **glide reflection**.

## Practice

1. The point $`(2, 3)`$ is reflected over the x-axis, and then reflected over the y-axis. Where does it land?
2. The point $`(4, 1)`$ is moved 2 to the right and 0 up, and then turned by 90° counterclockwise around the origin. Where does it land?
3. The point $`(4, 1)`$ is turned by 90° counterclockwise around the origin, and then moved 2 to the right and 0 up. Where does it land?
4. Two parallel mirrors are 4 apart. How far does a point move when it's reflected over both?
5. Two mirrors cross at an angle of 35°. By how many degrees do both together turn a shape?
6. A shape is turned by 50° and then by 70° around the same center. Which single turn does the same?
7. The point $`(1, 5)`$ is reflected over the line $`y = x`$, and then reflected over the x-axis. Where does it land?
8. A shape is reflected five times. Is a left hand still a left hand?
9. Two triangles are congruent, but one goes around the other way. Which move do you need at least once?

:::solution Answers
1. $`(-2, -3)`$. Together it's a turn by 180°.
2. $`(-1, 6)`$. It goes over $`(6, 1)`$.
3. $`(1, 4)`$. It goes over $`(-1, 4)`$. The order matters.
4. 8, because it's twice the distance: $`2 \cdot 4 = 8`$.
5. 70°, because it's twice the angle: $`2 \cdot 35 = 70`$.
6. 120°, because $`50 + 70 = 120`$.
7. $`(5, -1)`$. It goes over $`(5, 1)`$, and together it's a turn by 90° clockwise.
8. No. Each reflection swaps it, and five is an odd number.
9. A reflection.
:::

## Self-check

> [!CHECK]
> - When do two reflections make a slide, and when a turn?
> - What does congruent mean, in terms of moves?
> - Why are three mirrors always enough?

## Checkpoint

All these moves keep the size. One more doesn't, and it gives you similar shapes: [GE71](/tracks/geometry/ge71-scaling).
