---
title: "TR48: Two triangles, one or none"
group: "Unit 5: Triangles without a right angle"
summary: Two sides and an angle that isn't between them: count first, then calculate.
---
## What you'll learn

- why the law of sines can give two angles
- how to tell how many triangles there are
- how to find them all

## A side that swings

In [GE12](/tracks/geometry/ge12-two-sides-and-the-angle-between), you saw that two sides and an angle fix a triangle only if the angle is **between** the sides. Here's what happens if it isn't. The angle at $`A`$ is 30°, and $`b`$ is 8 long. The side $`a`$ hangs at $`C`$ and swings until it meets the ground. Make it longer and shorter:

```graph
alt: An angle of 30 degrees at A. The side b, 8 long, goes up to C. From C, two segments of the length a go down to the level line, to two different points. With a slider for a, the two points move together until they meet when a is 4, and one of them reaches A when a is 8.
title: b = 8 and A = 30°
size: equal
grid: none
x: -5..17
y: -1.5..5.5
slider a = 5 (4..9 step 0.1)
point A = (0, 0)
point C = (8*cos(30°), 4)
line A (1, 0)
segment A C "b"
point P = (8*cos(30°) + sqrt(a^2 - 16), 0)
point Q = (8*cos(30°) - sqrt(a^2 - 16), 0)
segment C P
dashed segment C Q
show "First third side" = 8*cos(30°) + sqrt(a^2 - 16)
show "Second third side" = 8*cos(30°) - sqrt(a^2 - 16)
```

- With $`a = 5`$, it meets the ground in **two** places. Both triangles have your three parts.
- With $`a = 4`$, it just touches the ground, at a right angle. There's **one** triangle.
- Below 4, it doesn't reach the ground. There's **none**.
- From 8 on, the second place is at $`A`$ or behind it, where it isn't in the angle anymore. There's **one** again.

The 4 is the height of $`C`$ above the ground, $`b\sin A = 8\sin 30^\circ = 4`$.

## Count the triangles

You know $`A`$, $`a`$ and $`b`$. If $`A`$ is acute:

| The side across | Triangles |
|---|---|
| $`a < b\sin A`$ | none, it's too short |
| $`a = b\sin A`$ | one, with a right angle |
| $`b\sin A < a < b`$ | **two** |
| $`a \ge b`$ | one |

If $`A`$ is right or obtuse, $`a`$ must be the longest side. So there's one triangle if $`a > b`$, and otherwise there's none.

> **The danger is only there if the side across from your angle is the shorter one.**

## What the sines say

*In a triangle, $`a = 6`$, $`b = 8`$ and $`A = 35^\circ`$. How large is $`B`$?*

```math
\begin{aligned}
\frac{\sin B}{8} &= \frac{\sin 35^\circ}{6} && \text{upside down, it's just as true} \\
\sin B &= \frac{8\sin 35^\circ}{6} && \text{times 8} \\
\sin B &\approx 0.7648
\end{aligned}
```

The calculator says $`\sin^{-1} 0.7648 \approx 49.9^\circ`$. But you know from [TR39](/tracks/trigonometry/tr39-one-value-many-angles) that a sine has a second angle, $`180^\circ - 49.9^\circ = 130.1^\circ`$. Does it fit? Together with the 35° at $`A`$, it's less than 180°. So both are possible:

| | $`B`$ | $`C`$ | $`c`$ |
|---|---|---|---|
| first triangle | 49.9° | 95.1° | 10.42 |
| second triangle | 130.1° | 14.9° | 2.69 |

> [!PITFALL]
> $`\sin^{-1}`$ never gives you an obtuse angle. If you find an angle with the law of sines, ask every time whether 180° minus it fits, too.

If there's no triangle, you notice that as well. For $`a = 3`$, $`b = 8`$ and $`A = 30^\circ`$, you'd need $`\sin B = \frac{4}{3}`$, and no sine is more than 1.

> [!TIP]
> `triangle(a = 6, b = 8, A = 35°)` in the [math tools](/math#triangle%28a%20=%206,%20b%20=%208,%20A%20=%2035°%29) finds both triangles.

## Practice

Round angles to one decimal and sides to two.

1. How many triangles have $`a = 5`$, $`b = 10`$ and $`A = 30^\circ`$?
2. How many triangles have $`a = 7`$, $`b = 10`$ and $`A = 30^\circ`$?
3. How many triangles have $`a = 4`$, $`b = 10`$ and $`A = 30^\circ`$?
4. How many triangles have $`a = 12`$, $`b = 10`$ and $`A = 30^\circ`$?
5. How many triangles have $`a = 9`$, $`b = 11`$ and $`A = 120^\circ`$?
6. In a triangle, $`a = 15`$, $`b = 10`$ and $`A = 70^\circ`$. How large is $`B`$?
7. In a triangle, $`a = 15`$, $`b = 12`$ and $`A = 100^\circ`$. How large is $`B`$?
8. In a triangle, $`a = 7`$, $`b = 10`$ and $`A = 30^\circ`$. How large can $`B`$ be?
9. In a triangle, $`a = 6`$, $`b = 8`$ and $`A = 40^\circ`$. How long can $`c`$ be?

:::solution Answers
1. $`1`$. The height is exactly 5, so it's a right triangle.
2. $`2`$, because 7 is between 5 and 10.
3. $`0`$, because the height is 5.
4. $`1`$, because $`a`$ is the longer one.
5. $`0`$. Across from an obtuse angle must be the longest side.
6. $`38.8^\circ`$. The other one, 141.2°, doesn't fit next to 70°.
7. $`52^\circ`$
8. $`45.6^\circ`$ or $`134.4^\circ`$
9. $`9.22`$ or $`3.04`$
:::

## Self-check

> [!CHECK]
> - When can there be two triangles?
> - Which second angle do you have to try?
> - How do the sines tell you that there's no triangle?

## Checkpoint

With two sides and the angle **between** them, there's always exactly one triangle. But the law of sines can't even start, because there's no full pair. For that, you need another law: [TR49](/tracks/trigonometry/tr49-the-law-of-cosines).
