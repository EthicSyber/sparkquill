---
title: "MV2: Slice it"
group: "Unit 1: Surfaces and slopes"
summary: Hold one letter still, and a surface turns into a curve that you know.
---
## What you'll learn

- how to cut a surface at $`x = c`$ or $`y = c`$
- how to put a surface together from its cuts
- that you can cut along slanted and curved lines, too

## A look inside

How do you find out what's in a cake? You cut it. A surface works the same way. If you hold one letter still, only one letter is left, and you're back at a normal curve.

Take $`z = x^2 - y^2`$ and cut it at $`x = 1`$. Put in 1:

```math
z = 1 - y^2
```

That's a parabola that opens down. At $`x = 0`$, the cut is $`z = -y^2`$, and at $`x = 2`$, it's $`z = 4 - y^2`$. It's the same parabola each time, only at another height.

```graph
alt: The saddle z = x² - y² in space. A slider moves a cut along the x-axis, and the cut is a parabola that opens down.
slider a = 35 (0..360 step 5)
view: a, 25, 0.7
x: -2.8..2.8
y: -2.4..2.4
slider c = 1 (-1.5..1.5 step 0.1)
surface x^2 - y^2 for x in -1.5..1.5, y in -1.5..1.5
axes 2.4, 2.4, 3
curve (c, t, c^2 - t^2) for t in -1.5..1.5 "x = c"
```

The slider $`c`$ moves the knife, and $`a`$ turns the picture. Here's the same cut, drawn flat, with two others for comparison. The axis across is $`y`$ now, and the axis up is $`z`$:

```graph
alt: The cut of z = x² - y² at x = c, drawn flat: the parabola z = c² - y², which moves up and down with the slider c. The other cuts at 0 and 1 are dashed.
x: -2..2
y: -4..3
slider c = 1.5 (-1.5..1.5 step 0.1)
y = c^2 - x^2 "x = c"
dashed curve (t, -t^2) for t in -2..2
dashed curve (t, 1 - t^2) for t in -2..2
```

Cut in the other direction, at $`y = 1`$, and you get $`z = x^2 - 1`$. This parabola opens up. Now you can put the saddle together in your head: parabolas that open down, hung up along a parabola that opens up.

> **Put in a number for one letter. What's left is a curve.**

These curves are called **cross-sections** or **traces**.

## Three knives

- $`x = c`$ is an upright cut, parallel to the y-axis.
- $`y = c`$ is an upright cut, parallel to the x-axis.
- $`z = c`$ is a **level** cut, at the height $`c`$. That's a layer of the cake. These cuts are so useful that they get a lesson of their own, [MV3](/tracks/multivariable-calculus/mv03-maps-of-mountains).

If a surface is given by an equation, all three work the same way. The sphere $`x^2 + y^2 + z^2 = 25`$, cut at $`z = 3`$:

```math
\begin{aligned}
x^2 + y^2 + 9 &= 25 \\
x^2 + y^2 &= 16
\end{aligned}
```

That's a circle with the radius 4. The higher you cut, the smaller the circle gets, and at $`z = 5`$, only a point is left.

## Along any path

Nobody says that the knife has to be parallel to an axis. How does the ground go up and down if you walk across $`z = xy`$ along the line $`y = x`$? Put $`x`$ in for $`y`$:

```math
z = x \cdot x = x^2
```

It's a valley. Along $`y = -x`$, you get $`z = -x^2`$, a hill. So $`z = xy`$ is a saddle, even if you can't see any squares in the formula.

> [!PITFALL]
> Two or three cuts don't tell you everything. $`z = xy`$ is 0 all along the x-axis, and 0 all along the y-axis. If you cut only there, you'd think that the surface is flat.

## Tables are cuts, too

Here's how warm it was in a garden, at a few places and times:

| | 6:00 | 12:00 | 18:00 |
|---|---|---|---|
| Under the tree | 11 | 19 | 18 |
| In the sun | 10 | 28 | 22 |

One row is a cut: one place, all the times. One column is a cut as well: one time, all the places. Whenever you read a table along a row, you hold one letter still.

> [!TIP]
> `cut(x^2 - y^2, x = 1)` ([try it](/math#cut%28x%5E2%20-%20y%5E2%2C%20x%20%3D%201%29)) does the cutting. It takes the sphere, too: `cut(x^2 + y^2 + z^2 = 25, z = 3)` ([try it](/math#cut%28x%5E2%20%2B%20y%5E2%20%2B%20z%5E2%20%3D%2025%2C%20z%20%3D%203%29)). And `cut(x*y, y = -x)` ([try it](/math#cut%28x%2Ay%2C%20y%20%3D%20-x%29)) cuts along a slanted line.

## Practice

What curve do you get? Write $`z = \ldots`$ in problems 1 to 5.

1. $`z = x^2 + y^2`$, cut at $`x = 2`$
2. $`z = xy`$, cut at $`y = 3`$
3. $`z = 5 - x^2 - 4y^2`$, cut at $`y = 1`$
4. $`z = x^2 y`$, cut at $`x = 0`$
5. $`z = x^2 - xy`$, cut along $`y = 2x`$
6. The sphere $`x^2 + y^2 + z^2 = 100`$ is cut at $`z = 6`$. What's the radius of the circle?
7. At which height is the cut of $`z = x^2 + y^2`$ a circle with the radius 3?
8. $`z = e^{-x^2 - y^2}`$ is cut at $`y = 0`$. How high is the highest point of this cut?
9. How warm did it get in the sun, in the cut "In the sun" of the table?

:::solution Answers
1. $`z = y^2 + 4`$
2. $`z = 3x`$. A straight line!
3. $`z = 1 - x^2`$
4. $`z = 0`$. Above the y-axis, the surface lies on the ground.
5. $`z = -x^2`$. $`x^2 - 2x^2`$
6. $`8`$. $`100 - 36 = 64`$
7. $`9`$
8. $`1`$. At $`x = 0`$, where the exponent is 0.
9. $`28`$
:::

## Self-check

> [!CHECK]
> - What do you do with a formula to cut its surface at $`x = 2`$?
> - Which curves do you get from a saddle?
> - Why can a few cuts mislead you?

## Checkpoint

Upright cuts show how the ground rises and falls. Level cuts show something else, and every hiking map is made of them: [MV3](/tracks/multivariable-calculus/mv03-maps-of-mountains).
