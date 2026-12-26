---
title: "AL65: Draw a parabola from its equation"
group: "Unit 7: Quadratic equations"
summary: The vertex lies halfway between the zeros. That gives you its place without completing the square.
---
## What you'll learn

- how to find the vertex of $`ax^2 + bx + c`$
- why there's a short formula for it
- how to sketch the curve with five points

## In the middle

The curve is its own mirror image. So the vertex must lie exactly halfway between two points at the same height, for example between the zeros.

Now look at the quadratic formula, split in two parts:

```math
x = -\frac{b}{2a} \pm \frac{\sqrt{b^2 - 4ac}}{2a}
```

From the middle, you go the same distance to both sides. So the middle is the first part, and that's the axis of symmetry:

```math
x = -\frac{b}{2a}
```

It works even when there are no zeros. Completing the square gives $`x + \frac{b}{2a}`$ inside the square every time, and that's 0 at this place.

## Find the vertex

Take $`y = 2x^2 - 12x + 10`$. Here $`a = 2`$ and $`b = -12`$.

1. The place: $`-\frac{-12}{2 \cdot 2} = 3`$
2. The height: put 3 in. $`2 \cdot 3^2 - 12 \cdot 3 + 10 = -8`$

The vertex is $`(3, -8)`$. So the vertex form is $`2(x - 3)^2 - 8`$, with the same number in front.

> [!PITFALL]
> $`-\dfrac{b}{2a}`$ is only the **place**. For the height, you have to put it into the equation.

## Five points are enough

1. **The vertex:** (3, -8).
2. **The height at 0:** the plain number, so (0, 10).
3. **Its mirror image:** 0 is 3 to the left of the axis, so there's a twin 3 to the right, at (6, 10).
4. **The zeros,** if there are any: $`2x^2 - 12x + 10 = 0`$ gives 1 and 5.

Join them with a smooth curve. At the vertex it's round, never pointed.

```graph
alt: The parabola y = 2x^2 - 12x + 10 with five points on it: (0, 10), the zeros at 1 and 5, the vertex (3, -8), and (6, 10).
title: y = 2x^2 - 12x + 10
x: -1..7
y: -10..14
xstep: 1
ystep: 2
y = 2x^2 - 12x + 10
point (3, -8) "vertex"
point (1, 0) "1"
point (5, 0) "5"
point (0, 10) "10"
point (6, 10)
```

> [!TIP]
> If there are no zeros, put in one more number near the vertex, and use its mirror image.

## Which form shows what?

| Form | Example | Shows |
|---|---|---|
| standard form | $`2x^2 - 12x + 10`$ | the height at 0 |
| factored form | $`2(x - 1)(x - 5)`$ | the zeros |
| vertex form | $`2(x - 3)^2 - 8`$ | the vertex |

All three are the same curve. Factoring, multiplying out and completing the square take you from one to another.

## Practice

1. What is the vertex of $`y = x^2 - 4x + 1`$?
2. What is the vertex of $`y = x^2 + 6x + 5`$?
3. What is the vertex of $`y = -x^2 + 2x + 3`$?
4. What is the vertex of $`y = 2x^2 + 8x + 3`$?
5. What is the vertex of $`y = x^2 - 5x + 4`$?
6. What is the vertex of $`y = \frac{1}{2} x^2 - 3x`$?
7. What is the vertex form of $`-3x^2 + 6x + 1`$?
8. A parabola has the zeros -2 and 8. Where is its axis of symmetry?
9. What are the zeros of $`x^2 - 2x - 3`$?

:::solution Answers
1. $`(2, -3)`$
2. $`(-3, -4)`$
3. $`(1, 4)`$
4. $`(-2, -5)`$
5. $`(\frac{5}{2}, -\frac{9}{4})`$
6. $`(3, -\frac{9}{2})`$
7. $`-3(x - 1)^2 + 4`$
8. $`x = 3`$, halfway between them.
9. $`x = 3 \text{ or } x = -1`$. The vertex lies between them, at $`x = 1`$.
:::

## Self-check

> [!CHECK]
> - Where's the axis of symmetry of $`y = x^2 + 10x`$?
> - Which form shows you the zeros?
> - Why does a point at 0 give you a second one for free?

## Checkpoint

The vertex is the highest or the lowest point. That answers a kind of question you couldn't answer before: [AL66](/tracks/algebra/al66-largest-and-smallest).
