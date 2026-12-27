---
title: "TR63: A second address"
group: "Unit 6: Vectors and polar form"
summary: Every point has two addresses: how far across and up, or how far away and in which direction.
---
## What you'll learn

- how polar coordinates name a point
- why one point has many names
- how to change from one kind of address to the other

## How far, and which way

On a chess board, you name a place by its column and its row. On the screen of a radar, that makes no sense. There, a ship is "4 miles away, at 60°". These are **polar coordinates**: the distance $`r`$ from the center, and the angle $`\theta`$ from the axis to the right, counterclockwise.

The paper for it has circles and rays instead of squares:

```graph
alt: A grid of circles and rays around a center. A point P can be moved with a slider for its distance r and one for its angle w. Its coordinates across and up are shown.
title: Distance r, angle w
grid: polar
x: -5..5
y: -5..5
xstep: 1
slider r = 4 (-5..5 step 0.5)
slider w = 60 (0..360 step 15)
segment (0, 0) (r*cos(w°), r*sin(w°))
point P = (r*cos(w°), r*sin(w°)) "P"
show "x" = P_x
show "y" = P_y
```

Write the distance first: $`(4, 60^\circ)`$. The degree sign shows that it's an angle and not a height. The old kind of coordinates, across and up, are called **rectangular**.

## Many names

Turn by 60°, or turn by 420°: you look in the same direction. So $`(4, 60^\circ)`$, $`(4, 420^\circ)`$ and $`(4, -300^\circ)`$ are one point. Rectangular coordinates are never like that.

There's even one more way. A **negative** distance means: look in the direction, and then go **backwards**. So $`(-4, 60^\circ)`$ is the same point as $`(4, 240^\circ)`$. Try it with the slider for $`r`$. That looks strange now, but in [TR65](/tracks/trigonometry/tr65-hearts-roses-and-spirals) it will draw flowers.

> **A full turn more changes nothing. Half a turn more and the other sign of r changes nothing either.**

If an exercise wants one name, it's usually the one with $`r > 0`$ and $`0^\circ \le \theta < 360^\circ`$.

## From polar to rectangular

You've done this already. The way from the center to the point is an arrow with a length and a direction:

```math
x = r\cos\theta \qquad y = r\sin\theta
```

*What are the rectangular coordinates of $`(6, 150^\circ)`$?*

```math
\begin{aligned}
x &= 6\cos 150^\circ = -3\sqrt{3} \\
y &= 6\sin 150^\circ = 3
\end{aligned}
```

## From rectangular to polar

That's also as with arrows, including the trap with the quadrant:

```math
r = \sqrt{x^2 + y^2} \qquad \tan\theta = \frac{y}{x}
```

*What are the polar coordinates of $`(-2, -2)`$?* The distance is $`\sqrt{4 + 4} = 2\sqrt{2}`$. The tangent is 1, and the calculator says 45°. But the point is to the left of the center, so it's $`45^\circ + 180^\circ = 225^\circ`$.

> [!PITFALL]
> The point of the calculator, at 45°, would be $`(2, 2)`$. Look at the signs before you trust the angle.

## How far apart?

Two points in polar coordinates and the center make a triangle. You know two sides and the angle between them, so it's a case for the law of cosines. *How far are $`(5, 20^\circ)`$ and $`(8, 80^\circ)`$ apart?* The angle at the center is 60°:

```math
\sqrt{5^2 + 8^2 - 2 \cdot 5 \cdot 8 \cdot \cos 60^\circ} = 7
```

## Practice

Give polar coordinates with a positive distance and an angle from 0° to 360°.

1. What are the rectangular coordinates of $`(4, 90^\circ)`$?
2. What are the rectangular coordinates of $`(6, 210^\circ)`$?
3. What are the rectangular coordinates of $`(2\sqrt{2}, 315^\circ)`$?
4. What are the polar coordinates of $`(0, -5)`$?
5. What are the polar coordinates of $`(-1, 1)`$?
6. What are the polar coordinates of $`(1, -\sqrt{3})`$?
7. The point $`(3, 760^\circ)`$ has a name with an angle from 0° to 360°. What is this angle?
8. The point $`(-2, 30^\circ)`$ has a name with a positive distance. What is it?
9. How far are $`(3, 20^\circ)`$ and $`(4, 110^\circ)`$ apart?

:::solution Answers
1. $`(0, 4)`$
2. $`(-3\sqrt{3}, -3)`$
3. $`(2, -2)`$
4. $`(5, 270^\circ)`$. Straight down.
5. $`(\sqrt{2}, 135^\circ)`$
6. $`(2, 300^\circ)`$. The calculator says -60°.
7. $`40^\circ`$. Take away two full turns.
8. $`(2, 210^\circ)`$
9. $`5`$. There's a right angle at the center, so Pythagoras is enough.
:::

## Self-check

> [!CHECK]
> - Which two numbers are in a polar address, and in which order?
> - How do you give the same point another name?
> - What does a negative distance mean?

## Checkpoint

New coordinates bring new equations. What does $`r = 4\cos\theta`$ look like? [TR64](/tracks/trigonometry/tr64-curves-around-a-center).
