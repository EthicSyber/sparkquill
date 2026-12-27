---
title: "PC5: Two pins and a thread"
group: "Unit 1: Conic sections"
summary: Two pins, a loop of thread, a pencil. The curve you draw is an ellipse.
---
## What you'll learn

- how to draw an ellipse, and what stays the same while you do
- the equation of an ellipse
- how to read off its size

## Draw one

Stick two pins into a board. Tie a thread loosely between them, pull it tight with a pencil, and move the pencil around. The thread doesn't get longer or shorter, so the two distances from the pencil to the pins always have the **same sum**:

```graph
alt: An ellipse with the foci F and G at (-4, 0) and (4, 0). A slider moves the point P around it. Two segments lead from P to the foci, and their lengths and the sum of both are shown. The sum is always 10.
title: The thread is 10 long
size: equal
x: -7..7
y: -4..4
xstep: 1
ystep: 1
slider w = 60 (0..360 step 5)
curve (5*cos(t), 3*sin(t)) for t in 0..2pi
point F = (-4, 0)
point G = (4, 0)
point P = (5*cos(w°), 3*sin(w°))
segment F P
segment G P
show "to F" = dist(F, P)
show "to G" = dist(G, P)
show "sum" = dist(F, P) + dist(G, P)
```

> **An ellipse is made of all points whose distances from two points, the foci, have the same sum.**

Gardeners draw oval flower beds this way, with two sticks and a rope.

## The equation

Take a circle with the radius 1, and stretch it: $`a`$ times to the sides, and $`b`$ times up and down. To stretch a curve, you divide the letter ([AT6](/tracks/algebra-2/at06-flip-and-stretch)). So $`x^2 + y^2 = 1`$ becomes

```math
\frac{x^2}{a^2} + \frac{y^2}{b^2} = 1
```

This is an ellipse around the origin. Put in $`y = 0`$, and you get $`x = a`$ or $`x = -a`$. Put in $`x = 0`$, and you get $`y = b`$ or $`y = -b`$.

> $`a`$ **is how far the curve goes to the sides, and** $`b`$ **is how far it goes up and down.**

The longer one is the **long axis**, from end to end. Its ends are the **vertices**. The ends of the short axis are the **co-vertices**.

*$`\frac{x^2}{25} + \frac{y^2}{9} = 1`$:* it goes 5 to the sides and 3 up. The vertices are $`(5, 0)`$ and $`(-5, 0)`$. It's the one in the drawing.

## Is it the same curve?

Do the stretched circle and the thread really give the same curve? When the pencil is at a vertex, the thread goes from there to the far pin and back to the near one. Together, that's exactly the long axis. So the thread is $`2a`$ long.

When the pencil is at the top, both parts are equally long, so each one is $`a`$. With the center, they make a right triangle with the legs $`b`$ and $`c`$, where $`c`$ is the distance from the center to a focus:

```math
c^2 = a^2 - b^2
```

Here, that's $`c^2 = 25 - 9 = 16`$, so $`c = 4`$, and the foci are $`(4, 0)`$ and $`(-4, 0)`$. For the points between, take any one and check. At $`x = 4`$, the height is $`\frac{9}{5}`$, and the two distances are $`\frac{9}{5}`$ and

```math
\sqrt{8^2 + \left(\frac{9}{5}\right)^2} = \frac{41}{5}
```

The sum is $`\frac{50}{5} = 10`$. It works, and with letters instead of numbers it works for every point.

> [!PITFALL]
> $`c^2`$ is a **minus** here: $`a^2 - b^2`$. The foci lie inside the ellipse, so $`c`$ is smaller than $`a`$.

## Get 1 on the right

*Which ellipse is $`4x^2 + 9y^2 = 36`$?* Divide by 36:

```math
\frac{x^2}{9} + \frac{y^2}{4} = 1
```

It goes 3 to the sides and 2 up. Always get 1 on the right first, and then take the roots of the numbers below.

## Practice

1. How long is the long axis of $`\frac{x^2}{49} + \frac{y^2}{16} = 1`$?
2. How long is the short axis of $`\frac{x^2}{49} + \frac{y^2}{16} = 1`$?
3. How far are the foci of $`\frac{x^2}{100} + \frac{y^2}{36} = 1`$ from the center?
4. How far does $`x^2 + 25y^2 = 25`$ go to the right?
5. What's the standard form of $`9x^2 + 16y^2 = 144`$?
6. An ellipse around the origin has the vertices $`(6, 0)`$ and $`(-6, 0)`$ and the co-vertices $`(0, 5)`$ and $`(0, -5)`$. What's its equation?
7. An ellipse has the foci $`(3, 0)`$ and $`(-3, 0)`$ and the vertices $`(5, 0)`$ and $`(-5, 0)`$. What's its equation?
8. A gardener wants a bed 10 m long and 6 m wide. How far from the center does each stick go, in meters?
9. How far is the point $`(0, 5)`$ of $`\frac{x^2}{169} + \frac{y^2}{25} = 1`$ from one focus?

:::solution Answers
1. $`14`$, because $`a = 7`$.
2. $`8`$, because $`b = 4`$.
3. $`8`$, from $`\sqrt{100 - 36}`$.
4. $`5`$, because it's $`\frac{x^2}{25} + y^2 = 1`$.
5. $`\frac{x^2}{16} + \frac{y^2}{9} = 1`$
6. $`\frac{x^2}{36} + \frac{y^2}{25} = 1`$
7. $`\frac{x^2}{25} + \frac{y^2}{16} = 1`$, because $`25 - 9 = 16`$.
8. $`4`$, from $`\sqrt{5^2 - 3^2}`$.
9. $`13`$. From the end of the short axis, it's always $`a`$.
:::

## Self-check

> [!CHECK]
> - What stays the same while the pencil moves?
> - How long is the thread, compared with the long axis?
> - Which side of the right triangle at the top is $`a`$?

## Checkpoint

Some ellipses are nearly circles, and some are nearly lines. One number tells them apart: [PC6](/tracks/precalculus/pc06-round-or-flat).
