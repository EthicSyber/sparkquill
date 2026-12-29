---
title: "MV68: Loops with holes"
group: "Unit 5: Flux and the big theorems"
summary: If the field has a hole inside, cut it out, and walk around both edges.
---
## What you'll learn

- how Green's theorem works for a ring
- why all loops around a hole give the same
- how to count turns with an integral

## The hole that broke the theorem

You know this field from [MV58](/tracks/multivariable-calculus/mv58-the-cross-test):

```math
\vec{F} = \left( \frac{-y}{x^2 + y^2}, \frac{x}{x^2 + y^2} \right)
```

Its curl is 0 wherever it has a value. Still, the unit circle gives $`2\pi`$, and not 0. Green's theorem isn't wrong: it needs a value everywhere inside, and at the origin, there's none.

## Cut it out

So take the hole out. Draw a small circle $`c`$ around it, and look only at the ring between $`c`$ and the outer loop $`C`$.

```graph
alt: A whirl around the origin that gets weaker further out. A large bent loop and a small circle both run around the origin. Between them lies a ring without a hole of its own.
title: Two loops, one hole
x: -3.6..3.6
y: -2.6..2.6
size: equal
arrows (-y/(x^2 + y^2 + 0.05), x/(x^2 + y^2 + 0.05))
curve ((2.1 + 0.3cos(3t))*cos(t), (2.1 + 0.3cos(3t))*sin(t)) for t in 0..2pi "C"
curve (0.7cos(t), 0.7sin(t)) for t in 0..2pi "c"
hollow point (0, 0)
```

A ring has **two** edges. Walk so that the ring is always on your left: around the outside counterclockwise, and around the inside **clockwise**. Then Green's theorem works again, with the ring as $`R`$:

> **$`\oint_C - \oint_c = \iint_R (Q_x - P_y) \, dA`$, with both loops counterclockwise.**

If the curl is 0 in the ring, the right side is 0. So both loops give the same!

> **If the curl is 0, you may pull a loop into any other shape, as long as it doesn't cross a hole.**

## What that's good for

How much does the field from above give around the ellipse $`(3\cos t, 2\sin t)`$? That would be a hard integral. But you may shrink the ellipse to the unit circle. There, it's $`2\pi`$. Done.

And if a loop doesn't go around the origin at all? Then you can shrink it to a point, and it gives 0.

So this integral can only be $`0`$, $`2\pi`$, $`4\pi`$, $`-2\pi`$ and so on. Divide it by $`2\pi`$, and you know how many times the loop runs around the origin. Computer programs use this **winding number** to find out whether you clicked inside of a shape.

## Several holes

If there are two holes, draw a small circle around each of them. A large loop around both gives the **sum** of the two small ones. A loop doesn't care where it runs, only which holes are inside, and how often it goes around them.

> [!PITFALL]
> "The curl is 0, so every loop gives 0" is only true without holes. First look where the field has no value.

> [!TIP]
> `work((-y/(x^2 + y^2), x/(x^2 + y^2)), (3cos(t), 3sin(t)), (t, 0, 2pi))` ([try it](/math#work%28%28-y%2F%28x%5E2%20%2B%20y%5E2%29%2C%20x%2F%28x%5E2%20%2B%20y%5E2%29%29%2C%20%283cos%28t%29%2C%203sin%28t%29%29%2C%20%28t%2C%200%2C%202pi%29%29)) gives $`2\pi`$ for every radius.

## Practice

$`\vec{W}`$ is the field with the hole from above.

1. How much does $`\vec{W}`$ give once around the ellipse $`(3\cos t, 2\sin t)`$, counterclockwise?
2. Around a circle with the radius 1 and the middle $`(5, 0)`$?
3. Around the circle with the radius 3 and the middle $`(0, 0)`$, clockwise?
4. Twice around the origin, counterclockwise?
5. How much more does $`(-y, x)`$ give around the circle with the radius 2 than around the unit circle?
6. $`\vec{W} + (-y, x)`$ around the circle with the radius 2?
7. How much of $`(\frac{x}{x^2 + y^2}, \frac{y}{x^2 + y^2})`$ flows out of the ellipse $`(3\cos t, 2\sin t)`$?
8. $`3\vec{W}`$ around the square with the corners $`(1, 1)`$, $`(-1, 1)`$, $`(-1, -1)`$ and $`(1, -1)`$?
9. A field has two holes, and its curl is 0 everywhere else. A small loop around one hole gives 5, and one around the other hole gives $`-2`$. What does a loop around both give?

:::solution Answers
1. $`2\pi`$. Shrink it to a circle.
2. $`0`$. The origin isn't inside.
3. $`-2\pi`$
4. $`4\pi`$
5. $`6\pi`$. The curl is 2, and the ring has the area $`3\pi`$.
6. $`10\pi`$. $`2\pi + 8\pi`$
7. $`2\pi`$. The same idea works for flux: the divergence is 0 away from the origin.
8. $`6\pi`$. $`3 \cdot 2\pi`$
9. $`3`$. $`5 - 2`$
:::

## Self-check

> [!CHECK]
> - Why does a ring have two edges, and which way do they run?
> - When may you pull a loop into another shape?
> - What does a winding number count?

## Checkpoint

That's all for the plane. For the theorems in space, you first need bent surfaces, and a way to walk around on them: [MV69](/tracks/multivariable-calculus/mv69-two-letters-for-a-surface).
