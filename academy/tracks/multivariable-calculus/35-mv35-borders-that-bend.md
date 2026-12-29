---
title: "MV35: Borders that bend"
group: "Unit 3: Double and triple integrals"
summary: The inner limits can be formulas. Then the region can have any shape.
---
## What you'll learn

- how to describe a region with two inequalities
- how to integrate over a triangle, and between two curves
- which limits have to be numbers

## In and out

Take the region between $`y = x^2`$ and $`y = x`$. Hold $`x`$ still, and draw a stroke straight up:

```graph
alt: The region between the parabola y = x² and the line y = x, from x = 0 to x = 1. An upright stroke inside it goes from the parabola up to the line, and a slider moves it.
x: -0.2..1.2
y: -0.2..1.2
slider k = 0.5 (0..1 step 0.05)
y = x^2 for 0..1
y = x for 0..1
segment (k, k^2) (k, k)
point (k, k^2) "in"
point (k, k) "out"
```

The stroke goes into the region at $`y = x^2`$, and out of it at $`y = x`$. Where that is depends on $`x`$. So these are the inner limits:

```math
\int_0^1 \int_{x^2}^{x} f(x, y) \, dy \, dx
```

And $`x`$ itself goes from the first stroke, at 0, to the last one, at 1.

> **The inner limits say where the stroke goes in and out, and they can use the outer letter. The outer limits are numbers.**

## An example

For $`f = xy`$ over this region:

```math
\int_{x^2}^{x} xy \, dy = \left[ \frac{xy^2}{2} \right]_{y=x^2}^{y=x} = \frac{x^3}{2} - \frac{x^5}{2}
```

```math
\int_0^1 \left( \frac{x^3}{2} - \frac{x^5}{2} \right) dx = \frac{1}{8} - \frac{1}{12} = \frac{1}{24}
```

You put in formulas instead of numbers. Everything else stays the same.

## A triangle

The triangle has the corners $`(0, 0)`$, $`(2, 0)`$ and $`(2, 2)`$. Its slanted side is the line $`y = x`$. A stroke at $`x`$ goes from $`y = 0`$ to $`y = x`$, and $`x`$ from 0 to 2:

```math
\int_0^2 \int_0^x xy \, dy \, dx = \int_0^2 \frac{x^3}{2} \, dx = 2
```

## Strokes to the side

Some regions are easier with strokes from left to right. Between $`x = y^2`$ and $`x = y + 2`$, a stroke at a fixed height $`y`$ goes in at $`y^2`$ and out at $`y + 2`$. The curves meet where $`y^2 = y + 2`$, at $`-1`$ and $`2`$:

```math
\int_{-1}^{2} \int_{y^2}^{y+2} dx \, dy = \int_{-1}^{2} (y + 2 - y^2) \, dy = \frac{9}{2}
```

With strokes upward, you'd need two integrals here, because the lower border changes on the way.

> [!PITFALL]
> In $`\int_0^x \int_0^2 f \, dx \, dy`$, a letter is left outside, and the result isn't a number. **Letters are only allowed inside.** Draw the region first. A sketch prevents most mistakes here.

> [!TIP]
> `double(x*y, (y, x^2, x), (x, 0, 1))` ([try it](/math#double%28x%2Ay%2C%20%28y%2C%20x%5E2%2C%20x%29%2C%20%28x%2C%200%2C%201%29%29)) takes formulas as limits.

## Practice

1. $`\int_0^1 \int_0^x 6y \, dy \, dx`$
2. $`\int_0^2 \int_0^{x^2} x \, dy \, dx`$
3. $`\int_0^1 \int_y^1 2x \, dx \, dy`$
4. The region between $`y = 0`$ and $`y = 4 - x^2`$. From where to where does $`x`$ go?
5. How large is its area, as a double integral of 1?
6. The triangle with the corners $`(0, 0)`$, $`(1, 0)`$ and $`(0, 1)`$. What's the upper limit for $`y`$, at a fixed $`x`$?
7. Integrate $`f = x`$ over this triangle.
8. $`\int_0^{\pi} \int_0^{\sin x} 2y \, dy \, dx`$
9. The roof is $`z = 2 - x - y`$, and the floor is the triangle where $`x \ge 0`$, $`y \ge 0`$ and $`x + y \le 2`$. How much space is under it?

:::solution Answers
1. $`1`$. Inside $`3x^2`$
2. $`4`$. Inside $`x^3`$
3. $`\frac{2}{3}`$. Inside $`1 - y^2`$
4. $`-2`$ to $`2`$. That's where the parabola meets the x-axis.
5. $`\frac{32}{3}`$. $`\int_{-2}^{2} (4 - x^2) \, dx = 16 - \frac{16}{3}`$
6. $`1 - x`$. The slanted side is the line $`x + y = 1`$.
7. $`\frac{1}{6}`$. $`\int_0^1 x(1 - x) \, dx = \frac{1}{2} - \frac{1}{3}`$
8. $`\frac{\pi}{2}`$. Inside $`\sin^2 x`$
9. $`\frac{4}{3}`$. Inside $`\frac{(2-x)^2}{2}`$. It's a pyramid: $`\frac{1}{3} \cdot 2 \cdot 2`$
:::

## Self-check

> [!CHECK]
> - How do you find the inner limits with a stroke?
> - Which limits may contain a letter, and which letter?
> - When are strokes to the side better?

## Checkpoint

A region can be described with upright strokes or with level ones. Going from one to the other is a small art, and sometimes it's the only way to an answer: [MV36](/tracks/multivariable-calculus/mv36-turn-it-around).
