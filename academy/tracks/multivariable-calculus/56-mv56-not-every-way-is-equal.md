---
title: "MV56: Not every way is equal"
group: "Unit 4: Curves and vector fields"
summary: Three ways from here to there, three different results. Usually.
---
## What you'll learn

- how to integrate along a way with corners
- how to read $`P \, dx + Q \, dy`$
- why the way matters in some fields, and not in others

## One piece at a time

Most ways in a city have corners. Then do one straight piece after the other, and add. On pieces along the axes, it's especially easy, because only one letter moves.

There's a short way to write it. With $`\vec{F} = (P, Q)`$ and $`d\vec{r} = (dx, dy)`$, the dot product is

> **$`\int_C \vec{F} \cdot d\vec{r} = \int_C P \, dx + Q \, dy`$**

- On a **level** piece, $`y`$ stands still, so $`dy = 0`$. Only $`P \, dx`$ is left.
- On an **upright** piece, $`dx = 0`$. Only $`Q \, dy`$ is left.

## Three ways through a whirl

Go from $`(0, 0)`$ to $`(2, 2)`$ in the field $`(-y, x)`$. The integral is $`\int -y \, dx + x \, dy`$.

```graph
alt: The whirl (-y, x) with three ways from (0, 0) to (2, 2): below around the corner, straight, and above around the corner.
title: Three ways through a whirl
x: -0.6..2.9
y: -0.5..2.6
size: equal
arrows (-y, x)
segment (0, 0) (2, 0)
segment (2, 0) (2, 2) "below"
segment (0, 0) (0, 2)
segment (0, 2) (2, 2) "above"
segment (0, 0) (2, 2)
point (0, 0)
point (2, 2)
```

**Below.** First to $`(2, 0)`$: there, $`y = 0`$, so $`-y \, dx`$ gives 0. Then up to $`(2, 2)`$: there, $`x = 2`$, so $`\int_0^2 2 \, dy = 4`$. Together 4.

**Above.** First up to $`(0, 2)`$: $`x = 0`$ gives 0. Then to the right: $`y = 2`$, so $`\int_0^2 -2 \, dx = -4`$. Together $`-4`$.

**Straight.** $`y = x`$ and $`dy = dx`$, so $`-x \, dx + x \, dx = 0`$.

Three ways, three results. In the whirl, you ride with the wind below and against it above.

## A loop

Go there below and back above. Backward changes the sign, so that's $`4 + 4 = 8`$. You're back where you started, and the wind has done some work. You could do that again and again.

## And now another field

Take $`(y, x)`$, and the same ways. Below: $`0 + \int_0^2 2 \, dy = 4`$. Above: $`0 + \int_0^2 2 \, dx = 4`$. Straight: $`\int_0^2 2x \, dx = 4`$. Always 4!

One plus sign more, and the way doesn't matter. This is no accident, and in the next lesson you'll see the reason.

> **If all ways between two points give the same, every loop gives 0. And if every loop gives 0, all ways give the same.**

> [!PITFALL]
> On an upright piece, $`x`$ isn't 0, it's **constant**. Only $`dx`$ is 0. Put in the right number for $`x`$.

> [!TIP]
> `work((-y, x), (0, 0), (2, 0), (2, 2))` ([try it](/math#work%28%28-y%2C%20x%29%2C%20%280%2C%200%29%2C%20%282%2C%200%29%2C%20%282%2C%202%29%29)) goes from point to point on straight pieces. End with the first point, and it's a loop.

## Practice

1. $`\vec{F} = (-y, x)`$ from $`(0, 0)`$ over $`(3, 0)`$ to $`(3, 1)`$?
2. The same field from $`(0, 0)`$ over $`(0, 1)`$ to $`(3, 1)`$?
3. There on the first way and back on the second one?
4. $`\int x \, dy`$ from $`(0, 0)`$ over $`(3, 0)`$ to $`(3, 2)`$?
5. $`\int y \, dx`$ on the same way?
6. $`\int 2x \, dx + 2y \, dy`$ from $`(0, 0)`$ over $`(1, 0)`$ to $`(1, 2)`$?
7. The same integral along the parabola $`(t, 2t^2)`$ from 0 to 1?
8. $`\oint -y \, dx + x \, dy`$ around the square with the corners $`(0, 0)`$, $`(1, 0)`$, $`(1, 1)`$ and $`(0, 1)`$, counterclockwise?
9. $`\vec{F} = (z, 0, y)`$ from $`(0, 0, 0)`$ over $`(2, 0, 0)`$ and $`(2, 3, 0)`$ to $`(2, 3, 4)`$?

:::solution Answers
1. $`3`$. 0 on the level piece, then $`\int_0^1 3 \, dy`$
2. $`-3`$. 0 on the upright piece, then $`\int_0^3 -1 \, dx`$
3. $`6`$. $`3 - (-3)`$
4. $`6`$. Only the upright piece counts, with $`x = 3`$.
5. $`0`$. On the level piece, $`y = 0`$.
6. $`5`$. $`1 + 4`$
7. $`5`$. $`\int_0^1 (2t + 4t^2 \cdot 4t) \, dt = 1 + 4`$. The same as before.
8. $`2`$. The two sides at the origin give 0, the other ones 1 each.
9. $`12`$. Only the last piece counts: $`y = 3`$, and $`z`$ goes up by 4.
:::

## Self-check

> [!CHECK]
> - What's left of $`P \, dx + Q \, dy`$ on a level piece?
> - How do you get a loop out of two ways?
> - What does it mean if a loop gives something else than 0?

## Checkpoint

What's so special about $`(y, x)`$? It's a gradient in disguise: [MV57](/tracks/multivariable-calculus/mv57-only-the-ends-count).
