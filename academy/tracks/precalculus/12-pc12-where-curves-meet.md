---
title: "PC12: Where curves meet"
group: "Unit 1: Conic sections"
summary: Two equations, two squares, and up to four points.
---
## What you'll learn

- how to find where a line and a curve meet
- how to find where two curves meet
- how many points to expect

## A line and a curve

The line is the easy one, so solve it for a letter and put it into the curve ([AL18](/tracks/algebra/al18-substitution)). *Where does $`y = x + 1`$ meet $`x^2 + y^2 = 25`$?*

```math
\begin{aligned}
x^2 + (x + 1)^2 &= 25 \\
2x^2 + 2x - 24 &= 0 \\
x^2 + x - 12 &= 0 \\
(x + 4)(x - 3) &= 0
\end{aligned}
```

So $`x`$ is -4 or 3. The line gives you the matching $`y`$: the points are $`(-4, -3)`$ and $`(3, 4)`$.

> **Put the values into the line, not into the curve.** The curve would give you a second $`y`$ that isn't on the line.

You get a quadratic equation, so there are two points, one or none. With exactly one, the line is a **tangent**, and the discriminant is 0. Move the line up and see all three cases:

```graph
alt: The ellipse x squared over 16 plus y squared over 9 equals 1 and the line y = x + k. A slider moves the line up and down from -7 to 7. At 5 and -5 it touches the ellipse, between them it cuts it twice, and outside it misses it.
title: The line on its way up
size: equal
x: -8..8
y: -6..6
xstep: 1
ystep: 1
slider k = 2 (-7..7 step 1)
curve (4*cos(t), 3*sin(t)) for t in 0..2pi
y = x + k
show "discriminant" = 576*(25 - k^2)
```

*For which $`k`$ does $`y = x + k`$ touch $`\frac{x^2}{16} + \frac{y^2}{9} = 1`$?* Multiply by 144 and put the line in:

```math
\begin{aligned}
9x^2 + 16(x + k)^2 &= 144 \\
25x^2 + 32kx + 16k^2 - 144 &= 0
\end{aligned}
```

The discriminant has to be 0. It's $`(32k)^2 - 4 \cdot 25 \cdot (16k^2 - 144) = 14400 - 576k^2`$. So $`k^2 = 25`$, and $`k`$ is 5 or -5.

## Two curves

Two squares in both equations: that's what elimination is for ([AL19](/tracks/algebra/al19-elimination)). *Where do $`x^2 + y^2 = 25`$ and $`x^2 - y^2 = 7`$ meet?* Add them:

```math
\begin{aligned}
2x^2 &= 32 \\
x^2 &= 16
\end{aligned}
```

So $`x`$ is 4 or -4, and $`y^2 = 25 - 16 = 9`$ gives 3 or -3, each time. There are **four** points: $`(4, 3)`$, $`(4, -3)`$, $`(-4, 3)`$ and $`(-4, -3)`$.

```graph
alt: The circle x squared plus y squared equals 25 and the hyperbola x squared minus y squared equals 7. They meet in four points.
title: Four points
size: equal
x: -9..9
y: -6..6
xstep: 1
ystep: 1
circle (0, 0) 5
curve (sqrt(7)/cos(t), sqrt(7)*tan(t)) for t in -1.3..1.3
curve (-sqrt(7)/cos(t), sqrt(7)*tan(t)) for t in -1.3..1.3
point (4, 3)
point (4, -3)
point (-4, 3)
point (-4, -3)
```

> **Two different conic sections meet in at most four points,** if they don't share a whole line. Fewer are possible, down to none.

> [!PITFALL]
> When you take a root, you get two values. And each of them can have two partners. Count them all, and check them in both equations.

## Two circles

*Where do $`x^2 + y^2 = 25`$ and $`(x - 7)^2 + (y - 1)^2 = 25`$ meet?* Multiply the second one out, $`x^2 + y^2 - 14x - 2y = -25`$, and subtract it from the first. All squares are gone:

```math
14x + 2y = 50
```

That's a line: it goes through both points. So $`y = 25 - 7x`$, and the rest is a line and a circle. You get $`(3, 4)`$ and $`(4, -3)`$. That's why two circles never meet in more than two points. A phone uses this to find itself from its distances to a few antennas.

## A product

*A rectangle has the area 12 and the diagonal 5. How long are its sides?* That's $`xy = 12`$ and $`x^2 + y^2 = 25`$. Solve the first for $`y`$, and put it in:

```math
\begin{aligned}
x^2 + \frac{144}{x^2} &= 25 \\
x^4 - 25x^2 + 144 &= 0 \\
(x^2 - 9)(x^2 - 16) &= 0
\end{aligned}
```

It's a quadratic in $`x^2`$. The sides are 3 and 4.

> [!TIP]
> The [math tools](/math) solve such systems, too: [`solve(x^2 + y^2 = 25, x*y = 12)`](/math#solve%28x^2%20+%20y^2%20=%2025,%20x*y%20=%2012%29).

## Practice

1. Where does $`y = x`$ meet $`x^2 + y^2 = 18`$?
2. Where does $`y = 2x`$ meet $`y = x^2 - 3`$?
3. How many points do $`y = 7`$ and $`\frac{x^2}{4} + \frac{y^2}{36} = 1`$ have in common?
4. Where do $`x^2 + y^2 = 13`$ and $`x^2 - y^2 = 5`$ meet?
5. Where does $`x + y = 7`$ meet $`x^2 + y^2 = 25`$?
6. For which positive $`k`$ does $`y = k`$ touch $`x^2 + 4y^2 = 64`$?
7. Where do $`x^2 + y^2 = 20`$ and $`y = x^2`$ meet?
8. A rectangle has the area 60 and the diagonal 13. How long is its longer side?
9. Where do $`x^2 + y^2 = 9`$ and $`(x - 5)^2 + y^2 = 16`$ meet?

:::solution Answers
1. At $`(3, 3)`$ and $`(-3, -3)`$.
2. At $`(3, 6)`$ and $`(-1, -2)`$.
3. $`0`$, because the ellipse only reaches the height 6.
4. At $`(3, 2)`$, $`(3, -2)`$, $`(-3, 2)`$ and $`(-3, -2)`$.
5. At $`(3, 4)`$ and $`(4, 3)`$.
6. $`4`$, the end of the short axis.
7. At $`(2, 4)`$ and $`(-2, 4)`$. The other height would be $`-5`$, and a square is never negative.
8. $`12`$. The other one is 5.
9. At $`(\frac{9}{5}, \frac{12}{5})`$ and $`(\frac{9}{5}, -\frac{12}{5})`$.
:::

## Self-check

> [!CHECK]
> - Into which equation do you put the values you found, and why?
> - What does the discriminant say about a line and a curve?
> - Why do the squares disappear when you subtract two circles?

## Checkpoint

One kind of term is still missing from all these equations: $`xy`$. [PC13](/tracks/precalculus/pc13-turned-curves).
