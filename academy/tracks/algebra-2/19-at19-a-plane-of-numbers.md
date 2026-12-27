---
title: "AT19: A plane of numbers"
group: "Unit 2: Complex numbers"
summary: The number line has no room for i. Put a second axis through 0, and every complex number is a point.
---
## What you'll learn

- how to draw complex numbers
- how large a complex number is
- what adding looks like

## A second direction

The number line is full, because every point on it is a real number. So put $`i`$ somewhere else: **above** the line. The number $`a + bi`$ becomes the point $`(a, b)`$. That picture is called the **complex plane**.

- The level axis is the **real axis**. The old number line is still there.
- The upright axis is the **imaginary axis**, with $`i`$, $`2i`$, $`-i`$ and so on.

```graph
alt: The complex plane. The slider a moves the point z to the right and left, and the slider b moves it up and down. Its distance from 0 is shown, and so is its mirror image below the real axis.
title: z = a + bi
x: -7..7
y: -5..5
xstep: 1
ystep: 1
size: equal
slider a = 4 (-6..6 step 1)
slider b = 3 (-4..4 step 1)
segment (0, 0) (a, b)
point (a, b) "z"
point (a, -b) "conjugate"
dashed segment (a, b) (a, -b)
show "size of z" = sqrt(a^2 + b^2)
```

Two complex numbers that are conjugates lie opposite each other. The real axis is their mirror.

## How large is it?

The absolute value of a real number is its distance from 0. Do the same in the plane:

> **The absolute value of $`a + bi`$ is its distance from 0: $`|a + bi| = \sqrt{a^2 + b^2}`$**

**Why?** To get from 0 to the point, go $`a`$ to the side and $`b`$ up. These are the two short sides of a right triangle, and the way straight there is the long one. By the theorem of Pythagoras, its square is $`a^2 + b^2`$. (If that's new to you, read [GE34](/tracks/geometry/ge34-the-theorem-of-pythagoras). You don't need more geometry than that.)

```math
|4 + 3i| = \sqrt{4^2 + 3^2} = \sqrt{25} = 5
```

> [!PITFALL]
> There's no $`i`$ under the root. For $`|4 + 3i|`$, it's $`3^2`$ and not $`(3i)^2`$. A distance is never negative, and never imaginary.

You've seen $`a^2 + b^2`$ before: it's the number times its conjugate. So $`z \cdot \overline{z} = |z|^2`$.

## Adding is walking

$`(4 + i) + (-2 + 2i) = 2 + 3i`$. In the plane, start at $`4 + i`$, and go 2 to the left and 2 up. You land at $`2 + 3i`$.

```graph
alt: The complex plane with two points z and w, and an arrow from each to 0. The point z + w is the fourth corner of a parallelogram.
title: Adding two complex numbers
x: -4..6
y: -1..5
xstep: 1
ystep: 1
size: equal
vector (0, 0) (4, 1)
vector (0, 0) (-2, 2)
dashed segment (4, 1) (2, 3)
dashed segment (-2, 2) (2, 3)
point (4, 1) "z"
point (-2, 2) "w"
point (2, 3) "z + w"
```

So adding a number **moves** every point of the plane, by the same distance in the same direction.

And subtracting gives you a distance: $`|z - w|`$ tells you how far $`z`$ and $`w`$ are apart. *How far is it from $`1 + i`$ to $`7 + 9i`$?*

```math
|(7 + 9i) - (1 + i)| = |6 + 8i| = \sqrt{36 + 64} = 10
```

## Circles

All numbers with $`|z| = 3`$ have the distance 3 from 0. That's a circle with the radius 3. On the number line, only 3 and -3 were left of it.

## Practice

1. Which point belongs to $`-2 + 5i`$?
2. Which number lies at $`(0, -4)`$?
3. Calculate $`|6 - 8i|`$.
4. Calculate $`|-5 + 12i|`$.
5. Calculate $`|2 + 2i|`$.
6. Calculate $`|-7i|`$.
7. How far is it from $`2 + 3i`$ to $`5 + 7i`$?
8. How far is it from $`-1 - i`$ to $`4 - i`$?
9. $`|z| = 6`$. What is $`z \cdot \overline{z}`$?
10. Which positive real number has the same absolute value as $`3 - 4i`$?

:::solution Answers
1. $`(-2, 5)`$
2. $`-4i`$
3. $`10`$, from $`\sqrt{36 + 64}`$.
4. $`13`$
5. $`2\sqrt{2}`$, from $`\sqrt{8}`$.
6. $`7`$. It lies 7 below 0.
7. $`5`$, from $`|3 + 4i|`$.
8. $`5`$. They're at the same height.
9. $`36`$, the square of the absolute value.
10. $`5`$. Both lie on the circle with the radius 5.
:::

## Self-check

> [!CHECK]
> - Where does a number lie whose real part is 0?
> - Why is there no $`i`$ in the formula for the absolute value?
> - What does $`|z - w|`$ measure?

## Checkpoint

Adding moves the plane. What does multiplying do to it? [AT20](/tracks/algebra-2/at20-multiplying-turns).
