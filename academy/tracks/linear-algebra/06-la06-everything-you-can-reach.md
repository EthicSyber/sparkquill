---
title: "LA6: Everything you can reach"
group: "Unit 1: Vectors and their combinations"
summary: All mixes together are the span: a point, a line, a plane, or all of space.
---
## What you'll learn

- what the span of some vectors is
- what spans look like in the plane and in space
- when one more vector adds nothing

## All of them at once

Take two arrows, and use **all** weights that exist: positive, negative, fractions, everything. Which places do you reach? The set of all these places is called the **span**.

> **The span of some vectors is the set of all their linear combinations.**

Move the tips of the two arrows. Usually, the grid covers the whole plane. Now try to bring both arrows onto one line:

```graph
alt: Two arrows whose tips can be moved, and the grid that they make. If both arrows lie on one line, the grid shrinks to that line.
title: What do these two reach?
size: equal
x: -6..6
y: -4..4
xstep: 1
ystep: 1
drag U = (2, 1) step 1
drag V = (-1, 1) step 1
lattice U V
vector (0, 0) U "u"
vector (0, 0) V "v"
```

The grid shows only the whole weights, but all the places in between are reached, too. As soon as the arrows are parallel, the grid collapses into a single line.

## One arrow, two arrows

- One arrow that isn't $`\vec{0}`$ spans a **line** through the origin: all of its multiples.
- Two arrows that aren't parallel span a **plane** through the origin.
- Two parallel arrows span only a line. The second one adds nothing.
- $`\vec{0}`$ alone spans only the origin.

The origin is always in the span: use 0 as the weight for all of them. That's why a span never is a line that passes by the origin.

## In space

In $`\mathbb{R}^3`$, two arrows can't reach everything. Take $`\vec{u} = (1, 0, 2)`$ and $`\vec{v} = (0, 1, -1)`$:

```math
a\vec{u} + b\vec{v} = (a, b, 2a - b)
```

The first two places are free, but then the third one is fixed: it's 2 times the first one less the second one. So all these points lie on the plane $`z = 2x - y`$. It goes through the origin, and everything above and below it is out of reach.

A third arrow helps only if it leaves this plane. $`(1, 1, 1)`$ satisfies the equation, because $`2 \cdot 1 - 1 = 1`$. So it lies in the plane already and brings nothing new. But $`(0, 0, 1)`$ sticks out, and with it you reach all of space.

| Vectors | Their span in space |
|---|---|
| $`\vec{0}`$ | the origin |
| one arrow | a line through the origin |
| two that aren't parallel | a plane through the origin |
| three that don't lie in one plane | everything |

## Why you want to know

With a robot arm, the vectors are the moves that its motors can make, and the span is everything the hand can get to. With paints, it's all colors that you can mix, though paint can't have negative weights. And with equations, it answers the first question of the last lesson:

> **A system has a solution exactly when its right side is in the span of its columns.**

> [!PITFALL]
> "Three vectors" doesn't mean "three dimensions". Three arrows can lie in one plane or even on one line. What counts is how many of them bring something new.

## Practice

Is the span a line or a plane? Answer with its dimension: 1 for a line, 2 for a plane, and 3 for all of space.

1. $`(1, 2)`$ and $`(2, 4)`$
2. $`(1, 2)`$ and $`(2, 1)`$
3. $`(1, 1, 0)`$ and $`(0, 1, 1)`$
4. $`(1, 0, 0)`$, $`(0, 1, 0)`$ and $`(1, 1, 0)`$
5. $`(2, 0, 0)`$, $`(0, 3, 0)`$ and $`(1, 1, 4)`$
6. $`(1, -1, 2)`$, $`(-2, 2, -4)`$ and $`(3, -3, 6)`$

Now think about the places.

7. Is $`(0, 0, 0)`$ in the span of $`(4, 1, 7)`$ and $`(2, 2, 9)`$?
8. All points of a plane have the form $`(a, b, a + 3b)`$. What's $`z`$ for the point with $`x = 2`$ and $`y = 5`$?
9. The span of $`(1, 0, 4)`$ and $`(0, 1, -2)`$ has the equation $`z = 4x + ky`$. What's $`k`$?

:::solution Answers
1. $`1`$. The second one is twice the first one.
2. $`2`$. That's the whole plane, $`\mathbb{R}^2`$.
3. $`2`$
4. $`2`$. The third one is the sum of the other two.
5. $`3`$
6. $`1`$. All three are multiples of the first one.
7. Yes. The origin is in every span.
8. $`17`$
9. $`-2`$
:::

## Self-check

> [!CHECK]
> - What is the span of some vectors?
> - Why does every span contain the origin?
> - When does one more vector make the span larger?

## Checkpoint

In the plane, you can see at a glance if a place can be reached. With more numbers, you need a test: [LA7](/tracks/linear-algebra/la07-in-or-out).
