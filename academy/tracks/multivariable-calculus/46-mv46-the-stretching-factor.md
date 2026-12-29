---
title: "MV46: The stretching factor"
group: "Unit 3: Double and triple integrals"
summary: New coordinates stretch small areas. One determinant says how much.
---
## What you'll learn

- how to change to any coordinates you like
- how to find the factor with a determinant
- how to get the area of an ellipse without any work

## Substitution, once more

With one letter, a new letter needs a factor ([CA38](/tracks/calculus/ca38-gears-in-reverse)). If $`x = 3u`$, then $`dx = 3 \, du`$, because every small step gets three times as long. With two letters, small **areas** get larger or smaller. How much?

Take $`x = 2u + v`$ and $`y = u + 2v`$. A step in $`u`$ goes along the arrow $`(2, 1)`$, and a step in $`v`$ along the arrow $`(1, 2)`$. A unit square becomes this slanted cell:

```graph
alt: A square grid that two arrows turn into slanted cells. The arrows (2, 1) and (1, 2) span a cell with the area 3.
x: -1.5..4.5
y: -1..3.8
size: equal
drag A = (2, 1) step 0.5
drag B = (1, 2) step 0.5
lattice A B
polygon (0, 0) A (A_x + B_x, A_y + B_y) B
vector (0, 0) A
vector (0, 0) B
show "area of one cell" = abs(A_x*B_y - A_y*B_x)
```

Its area is the determinant of the two arrows ([LA25](/tracks/linear-algebra/la25-how-much-bigger)): $`2 \cdot 2 - 1 \cdot 1 = 3`$. So $`dA = 3 \, du \, dv`$, everywhere.

## Any formulas

If $`x`$ and $`y`$ are curved functions of $`u`$ and $`v`$, look closely enough, and they're almost straight. The two arrows are made of partial derivatives:

```math
J = \begin{vmatrix} x_u & x_v \\ y_u & y_v \end{vmatrix} = x_u y_v - x_v y_u
```

This number is called the **Jacobian**, after Carl Jacobi. It can be different at every place.

> $`\iint_D f \, dx \, dy = \iint_{D'} f \cdot |J| \, du \, dv`$

Three things change, as always: the function, the limits, and a factor. The factor is the **absolute value** of $`J`$, because an area isn't negative.

## Polar coordinates, checked

With $`x = r\cos t`$ and $`y = r\sin t`$:

```math
J = \begin{vmatrix} \cos t & -r\sin t \\ \sin t & r\cos t \end{vmatrix} = r\cos^2 t + r\sin^2 t = r
```

There it is. With three letters, a 3 by 3 determinant gives $`r^2 \sin p`$ in the same way.

## An ellipse

The ellipse $`\frac{x^2}{4} + \frac{y^2}{9} \le 1`$ is a stretched disk: $`x = 2u`$ and $`y = 3v`$ turn it into $`u^2 + v^2 \le 1`$. The factor is $`2 \cdot 3 = 6`$, and the unit disk has the area $`\pi`$. So the ellipse has the area $`6\pi`$. In general, it's $`\pi a b`$.

## A tilted square

The square with the corners $`(1, 0)`$, $`(0, 1)`$, $`(-1, 0)`$ and $`(0, -1)`$ stands on its tip. Integrate $`(x + y)^2`$ over it.

Its sides are $`x + y = \pm 1`$ and $`x - y = \pm 1`$. So take $`u = x + y`$ and $`v = x - y`$, both from $`-1`$ to 1. Solve for the old letters: $`x = \frac{u + v}{2}`$ and $`y = \frac{u - v}{2}`$. Then

```math
J = \frac{1}{2} \cdot \left(-\frac{1}{2}\right) - \frac{1}{2} \cdot \frac{1}{2} = -\frac{1}{2} \qquad \int_{-1}^{1} \int_{-1}^{1} u^2 \cdot \frac{1}{2} \, du \, dv = \frac{2}{3}
```

> **Choose the new letters so that the region becomes a rectangle, or so that the function becomes simple.**

> [!PITFALL]
> Watch the direction. The determinant needs $`x`$ and $`y`$ as formulas of the **new** letters. If you use $`u = x + y`$ and $`v = x - y`$ directly, you get $`-2`$, and that's one divided by the right number. Handy, if you know it: $`J`$ one way times $`J`$ the other way is 1.

> [!TIP]
> `areafactor(r*cos(t), r*sin(t))` ([try it](/math#areafactor%28r%2Acos%28t%29%2C%20r%2Asin%28t%29%29)) works out the determinant for any formulas, with two or three letters.

## Practice

1. $`x = 3u`$, $`y = 4v`$. How large is $`J`$?
2. $`x = u + v`$, $`y = u - v`$. How large is $`J`$?
3. How large is the area of the ellipse $`\frac{x^2}{25} + \frac{y^2}{4} \le 1`$?
4. $`x = 2u + v`$, $`y = u + 3v`$. How large is the image of the unit square?
5. $`x = u^2 - v^2`$, $`y = 2uv`$. What's $`J`$, as a formula?
6. An ellipsoid has the half axes 1, 2 and 3. How large is its volume?
7. $`u = 3x + y`$ and $`v = x + y`$. Then $`dx \, dy`$ is $`du \, dv`$ times which number?
8. Integrate $`(x + y)^2 (x - y)^2`$ over the tilted square from the lesson.
9. $`x = r\cos t`$, $`y = 2r\sin t`$ fits an ellipse. What's the factor?

:::solution Answers
1. $`12`$. $`3 \cdot 4 - 0`$
2. $`-2`$. The area doubles, and the minus says that the picture is turned over.
3. $`10\pi`$. $`\pi \cdot 5 \cdot 2`$
4. $`5`$. $`2 \cdot 3 - 1 \cdot 1`$
5. $`4u^2 + 4v^2`$. $`2u \cdot 2u - (-2v) \cdot 2v`$
6. $`8\pi`$. $`\frac{4\pi}{3} \cdot 1 \cdot 2 \cdot 3`$
7. $`\frac{1}{2}`$. The other way, it's $`3 \cdot 1 - 1 \cdot 1 = 2`$.
8. $`\frac{2}{9}`$. $`\frac{1}{2} \cdot \frac{2}{3} \cdot \frac{2}{3}`$
9. $`2r`$. $`\cos t \cdot 2r\cos t + r\sin t \cdot 2\sin t`$
:::

## Self-check

> [!CHECK]
> - What do the two arrows in the determinant mean?
> - Which three things change with new coordinates?
> - What do you do if you only know the new letters as formulas of the old ones?

## Checkpoint

You've got every tool for areas and solids. The only question left is which one to take: [MV47](/tracks/multivariable-calculus/mv47-which-coordinates).
