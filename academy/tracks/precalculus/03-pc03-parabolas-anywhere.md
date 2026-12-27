---
title: "PC3: Parabolas anywhere"
group: "Unit 1: Conic sections"
summary: Slide a parabola, and its focus and directrix come along.
---
## What you'll learn

- how to write a parabola with any vertex
- how to find the vertex, the focus and the directrix from any equation
- how to find a parabola from a few facts

## Slide it

To slide a curve by $`h`$ to the right and $`k`$ up, replace $`x`$ by $`x - h`$ and $`y`$ by $`y - k`$ ([AT5](/tracks/algebra-2/at05-slide-a-graph)). For a parabola:

```math
(x - h)^2 = 4p(y - k)
```

> **The vertex is** $`(h, k)`$. **From there, it's** $`p`$ **to the focus and** $`p`$ **to the directrix, in opposite directions.**

*What does $`(x - 2)^2 = 8(y + 1)`$ look like?* The vertex is $`(2, -1)`$, and $`4p = 8`$ gives $`p = 2`$. So the focus is $`(2, 1)`$, two above the vertex, and the directrix is $`y = -3`$, two below.

```graph
alt: A parabola with its vertex at (h, k), its focus F and its dashed directrix. Three sliders move the vertex and change p, the distance from the vertex to the focus.
title: (x − h)² = 4p(y − k)
size: equal
x: -7..9
y: -6..7
xstep: 1
ystep: 1
slider h = 2 (-4..5 step 1)
slider k = -1 (-3..3 step 1)
slider p = 2 (0.5..3 step 0.5)
y = (x - h)^2/(4p) + k
point V = (h, k)
point F = (h, k + p)
dashed segment (-7, k - p) (9, k - p)
show "4p" = 4p
```

## From the general form

Only one letter is squared, so there's only one square to complete. *What's the focus of $`x^2 - 6x - 4y + 1 = 0`$?*

```math
\begin{aligned}
x^2 - 6x &= 4y - 1 \\
x^2 - 6x + 9 &= 4y - 1 + 9 \\
(x - 3)^2 &= 4y + 8 \\
(x - 3)^2 &= 4(y + 2)
\end{aligned}
```

The vertex is $`(3, -2)`$, and $`p = 1`$. The focus is $`(3, -1)`$.

> [!PITFALL]
> Don't forget the last step. You can only read off $`4p`$ and $`k`$ when the number in front of $`y`$ stands **outside** the bracket.

## On its side

If $`y`$ is squared, the parabola opens to the right or to the left:

```math
(y - k)^2 = 4p(x - h)
```

*$`y^2 + 2y + 12x + 25 = 0`$:* completing the square gives $`(y + 1)^2 = -12(x + 2)`$. The vertex is $`(-2, -1)`$, and $`p = -3`$, so it opens to the left. Now the focus is 3 to the left of the vertex: $`(-5, -1)`$. The directrix is the upright line $`x = 1`$.

## From facts to an equation

*A parabola has the vertex $`(1, 2)`$, opens upward and goes through $`(5, 4)`$.* Put the point into $`(x - 1)^2 = 4p(y - 2)`$:

```math
\begin{aligned}
(5 - 1)^2 &= 4p \cdot (4 - 2) \\
16 &= 8p \\
p &= 2
\end{aligned}
```

So it's $`(x - 1)^2 = 8(y - 2)`$.

*A parabola has the focus $`(3, 5)`$ and the directrix $`y = 1`$.* The vertex is halfway, at $`(3, 3)`$, and $`p = 2`$. So it's $`(x - 3)^2 = 8(y - 3)`$.

## Practice

1. What's the vertex of $`(x + 4)^2 = 12(y - 1)`$?
2. What's the focus of $`(x + 4)^2 = 12(y - 1)`$?
3. What's the vertex of $`x^2 + 10x - 2y + 21 = 0`$?
4. What's the focus of $`y^2 - 4y - 8x + 20 = 0`$?
5. What's the directrix of $`(y - 3)^2 = -16(x - 1)`$?
6. What's the focus of $`y = x^2 - 4x + 7`$?
7. A parabola has the focus $`(0, 2)`$ and the directrix $`y = 6`$. What's its equation?
8. A parabola has the vertex $`(-2, 0)`$, opens upward and goes through $`(4, 3)`$. What's its equation?
9. A parabola has the vertex $`(2, 3)`$ and the focus $`(5, 3)`$. What's its equation?

:::solution Answers
1. $`(-4, 1)`$
2. $`(-4, 4)`$, because $`p = 3`$.
3. $`(-5, -2)`$, from $`(x + 5)^2 = 2(y + 2)`$.
4. $`(4, 2)`$, from $`(y - 2)^2 = 8(x - 2)`$ with $`p = 2`$.
5. $`x = 5`$. It opens to the left, so the directrix is 4 to the right of the vertex.
6. $`(2, \frac{13}{4})`$, from $`(x - 2)^2 = y - 3`$ with $`p = \frac{1}{4}`$.
7. $`x^2 = -8(y - 4)`$. The focus is below the directrix, so it opens downward.
8. $`(x + 2)^2 = 12y`$, because $`36 = 4p \cdot 3`$.
9. $`(y - 3)^2 = 12(x - 2)`$
:::

## Self-check

> [!CHECK]
> - How do you see from an equation in which direction a parabola opens?
> - Where do you find $`p`$, and what does its sign say?
> - How do you get the vertex from the focus and the directrix?

## Checkpoint

Why does this one point deserve a name? Because light finds it: [PC4](/tracks/precalculus/pc04-dishes-and-headlights).
