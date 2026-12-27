---
title: "PC0: Cut a cone"
group: "Unit 1: Conic sections"
summary: A flashlight on a wall draws all the curves of this unit. They're one family.
---
## What you'll learn

- which four curves you get when you cut a cone
- what their equations have in common
- where you've met two of them before

## A flashlight and a wall

Hold a flashlight in a dark room. Its light is a cone. The wall cuts through this cone, and the bright spot shows you the cut.

- Point it straight at the wall: the spot is a **circle**.
- Tilt it a little: the circle gets longer on one side. That's an **ellipse**.
- Tilt it until one edge of the light runs parallel to the wall. This edge never arrives, so the spot is open at the end. That's a **parabola**.
- Tilt it even more, or hold it right next to the wall: the spot is open and much wider. That's one half of a **hyperbola**.

> **A conic section is a curve you get when a plane cuts a cone.**

The Greeks studied these curves 2,200 years ago, out of pure curiosity. Much later, it turned out that planets, comets, satellite dishes and headlights follow them.

## Why a hyperbola has two parts

In mathematics, a cone goes on in both directions, like an hourglass without a top or a bottom. A steep cut meets both halves, and so the curve has two separate branches:

| How the plane is tilted | The cut |
|---|---|
| not at all | a circle |
| less than the side of the cone | an ellipse |
| exactly like the side of the cone | a parabola |
| more than the side of the cone | a hyperbola |

## From the cut to an equation

You know the equation of a circle ([GE66](/tracks/geometry/ge66-the-equation-of-a-circle)), and you know a parabola as the graph of $`y = x^2`$ ([AL64](/tracks/algebra/al64-the-parabola)). Look at both, and at two new ones:

```math
x^2 + y^2 = 25 \qquad y = x^2 \qquad 4x^2 + 9y^2 = 36 \qquad x^2 - y^2 = 1
```

What do they have in common? No power is higher than 2. That's the whole secret: **every equation in $`x`$ and $`y`$ whose highest degree is 2 draws a conic section.** A few of them draw something simpler, such as two lines or nothing at all.

Change the number in front of $`y^2`$, and one curve turns into the next:

```graph
alt: The curve x squared plus c times y squared equals 4, with a slider for c from 0.2 to 3. At 1, it is a circle. Below 1, it is an ellipse that is higher than it is wide, and above 1, one that is wider than it is high.
title: x² + cy² = 4
size: equal
x: -6..6
y: -5..5
xstep: 1
ystep: 1
slider c = 1 (0.2..3 step 0.1)
curve (2*cos(t), 2*sin(t)/sqrt(c)) for t in 0..2pi
show "height" = 4/sqrt(c)
show "width" = 4
```

At $`c = 1`$, it's a circle. The closer $`c`$ gets to 0, the higher the ellipse. At 0, it would break open into two upright lines, and below 0 it's a hyperbola.

## Is a point on the curve?

As always with an equation: put the point in. *Is $`(3, 0)`$ on $`4x^2 + 9y^2 = 36`$?*

```math
4 \cdot 3^2 + 9 \cdot 0^2 = 36
```

Yes. And where does the curve cross the y-axis? There, $`x`$ is 0, so $`9y^2 = 36`$, and $`y`$ is 2 or -2.

> [!TIP]
> The [math tools](/math) know the whole family. Type [`conic(4x^2 + 9y^2 = 36)`](/math#conic%284x^2%20+%209y^2%20=%2036%29), and you see which curve it is, with all its parts.

## Practice

1. Is the point $`(4, -3)`$ on $`x^2 + y^2 = 25`$?
2. Is the point $`(2, 1)`$ on $`4x^2 + 9y^2 = 36`$?
3. At which positive $`x`$ does $`x^2 + 4y^2 = 100`$ cross the x-axis?
4. At which positive $`y`$ does $`x^2 + 4y^2 = 100`$ cross the y-axis?
5. The point $`(5, y)`$ with positive $`y`$ lies on $`x^2 - y^2 = 9`$. What is $`y`$?
6. The point $`(x, 2)`$ with positive $`x`$ lies on $`x^2 - y^2 = 1`$. What is $`x`$, exactly?
7. Which curve do you get if you cut a cone exactly parallel to its side?
8. The water in a round, upright glass has a circle as its edge. You tilt the glass. Which curve is the edge now?

:::solution Answers
1. Yes, because $`4^2 + (-3)^2 = 25`$.
2. No, because $`4 \cdot 2^2 + 9 \cdot 1^2 = 25`$, and not 36.
3. $`10`$, because $`y`$ is 0 there.
4. $`5`$, because $`4y^2`$ has to be 100.
5. $`4`$, from $`25 - 9 = 16`$.
6. $`\sqrt{5}`$, from $`x^2 = 1 + 4`$.
7. A parabola.
8. An ellipse. That works for a cylinder just as for a cone.
:::

## Self-check

> [!CHECK]
> - Which cut has two separate parts, and why?
> - What do the equations of all conic sections have in common?
> - Which conic sections did you know before this lesson?

## Checkpoint

One after the other, then. We start with the one you know best: [PC1](/tracks/precalculus/pc01-the-circle-multiplied-out).
