---
title: "CA34: The long S"
group: "Unit 3: Integrals"
summary: The sign for a sum of infinitely many thin pieces.
---
## What you'll learn

- what $`\int_a^b f(x)\,dx`$ means
- why areas below the axis count as negative
- how to find integrals with nothing but geometry

## A sum that became a sign

The limit of the rectangle sums has a name, the **definite integral** from $`a`$ to $`b`$:

```math
\int_a^b f(x) \, dx = \lim_{n \to \infty} \sum_{k=1}^{n} f(x_k) \cdot \Delta x
```

Every part of the sign comes from the sum. The long S stands for "sum". $`f(x)`$ is a height, and $`dx`$ is the width of a strip that has become very thin. The numbers $`a`$ and $`b`$, the **limits**, say where to start and where to stop. So you know now that

```math
\int_0^3 x^2 \, dx = 9
```

An indefinite integral is a family of functions. A definite integral is **a number**. Why both have the same sign, you'll see in [CA37](/tracks/calculus/ca37-two-values-are-enough).

## Below the axis

Where the curve is below the axis, the heights are negative, and so are the products in the sum. So an integral counts area **above the axis as positive and area below it as negative**.

```graph
alt: The curve y = 2 minus x from 0 to 5. From 0 to 2 there is a triangle above the axis with the area 2. From 2 to 5 there is a triangle below the axis with the area 4.5.
title: What the integral from 0 to 5 counts
x: -1..6
y: -4..3
xstep: 1
ystep: 1
y = 2 - x for -0.7..5.5
area 2 - x for 0..5
text (0.6, 0.6) "+2"
text (4.2, -0.9) "-4.5"
```

Two triangles: $`\frac{2 \cdot 2}{2} = 2`$ above, and $`\frac{3 \cdot 3}{2} = 4.5`$ below. So

```math
\int_0^5 (2 - x) \, dx = 2 - 4.5 = -2.5
```

That's often just what you want. If the curve is a speed, the part below the axis is the way back.

## With geometry alone

If the shape is one you know, you don't need any limit:

- $`\int_1^4 5 \, dx = 15`$ is a rectangle, 3 wide and 5 high.
- $`\int_0^3 2x \, dx = 9`$ is a triangle, 3 wide and 6 high.
- $`\int_{-2}^2 \sqrt{4 - x^2} \, dx = 2\pi`$ is a half circle with the radius 2, because $`y = \sqrt{4 - x^2}`$ means $`x^2 + y^2 = 4`$ with $`y \ge 0`$.

```graph
alt: The half circle y = the square root of 4 minus x squared, from -2 to 2, with the area below it filled.
title: The integral is half of a circle's area
x: -3..3
y: -0.5..2.5
size: equal
y = sqrt(4 - x^2)
area sqrt(4 - x^2) for -2..2
```

> [!PITFALL]
> "The integral" and "the area" are two different questions. The **area** between the line $`y = 2 - x`$ and the axis from 0 to 5 is $`2 + 4.5 = 6.5`$. The **integral** is $`-2.5`$.

> [!NOTE]
> The letter inside doesn't matter: $`\int_0^3 x^2 \, dx`$ and $`\int_0^3 t^2 \, dt`$ are the same number. It only runs from one limit to the other, like the $`k`$ in a sum.

## Practice

1. $`\int_2^7 3 \, dx`$
2. $`\int_0^4 x \, dx`$
3. $`\int_0^6 (x - 4) \, dx`$
4. $`\int_{-3}^3 \sqrt{9 - x^2} \, dx`$
5. $`\int_{-1}^{2} |x| \, dx`$
6. How large is the area between $`y = x - 4`$ and the axis from 0 to 6?
7. $`\int_0^{2\pi} \sin x \, dx`$. Look at the graph.
8. A curve has the area 7 above the axis from 0 to 3, and the area 10 below it from 3 to 5. What's the integral from 0 to 5?

:::solution Answers
1. $`15`$
2. $`8`$
3. $`-6`$, because $`-8 + 2 = -6`$.
4. $`\dfrac{9\pi}{2}`$
5. $`\dfrac{5}{2}`$, because $`\dfrac{1}{2} + 2 = \dfrac{5}{2}`$.
6. $`10`$
7. $`0`$. The hill and the valley are equally large.
8. $`-3`$
:::

## Self-check

> [!CHECK]
> - What do the long S and the $`dx`$ stand for?
> - When is an integral negative?
> - What's the difference between an integral and an area?

## Checkpoint

Like sums, integrals can be cut, turned around and folded: [CA35](/tracks/calculus/ca35-cut-flip-and-mirror).
