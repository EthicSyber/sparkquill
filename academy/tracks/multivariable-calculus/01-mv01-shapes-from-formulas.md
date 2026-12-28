---
title: "MV1: Shapes from formulas"
group: "Unit 1: Surfaces and slopes"
summary: Planes, bowls, saddles, troughs and hills: a handful of surfaces, and how to see them in a formula.
---
## What you'll learn

- the five or six surfaces that come up again and again
- how to recognize them in a formula
- what happens when you add a number or turn a sign around

## Flat: a plane

If $`x`$ and $`y`$ only show up on their own, without powers or products, the surface is flat:

```math
z = 1 + \frac{x}{2} - \frac{y}{3}
```

```graph
alt: The plane z = 1 + x/2 - y/3 in space, a slanted flat sheet.
slider a = 35 (0..360 step 5)
view: a, 25
x: -3.3..3.3
y: -2.2..4.0
surface 1 + x/2 - y/3 for x in -2..2, y in -2..2
axes 2.6
```

It's a line with one more direction. In the direction of $`x`$, it climbs by $`\frac{1}{2}`$ with each step. In the direction of $`y`$, it falls by $`\frac{1}{3}`$. And above the origin, it's at the height 1. You know planes from [PC24](/tracks/precalculus/pc24-planes), and here they come solved for $`z`$.

## Round: a bowl

```math
z = x^2 + y^2
```

$`x^2 + y^2`$ is the square of the distance from the origin. So all the points at the same distance have the same height, and the surface is perfectly round. It's called a **paraboloid**: a parabola that spins around the z-axis.

```graph
alt: The surface z = x² + y² in space: a round bowl that stands on the point (0, 0).
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -2.8..2.8
y: -1.4..3.7
surface x^2 + y^2 for x in -1.5..1.5, y in -1.5..1.5
axes 2.4, 2.4, 5
```

## Two ways at once: a saddle

Only one sign is different, and everything changes:

```math
z = x^2 - y^2
```

```graph
alt: The surface z = x² - y² in space: it goes up to both sides along the x-axis, and down to both sides along the y-axis, like a saddle.
slider a = 35 (0..360 step 5)
view: a, 25, 0.7
x: -2.8..2.8
y: -2.4..2.4
surface x^2 - y^2 for x in -1.5..1.5, y in -1.5..1.5
axes 2.4, 2.4, 3
```

Along the x-axis, it's a parabola that opens up. Along the y-axis, it's one that opens down. In the middle, you're at the bottom of one parabola and at the top of the other one. Riders sit there, and mountain hikers call it a **pass**. Turn it around with the slider until you've seen both parabolas.

> [!NOTE]
> The same shape hides in $`z = xy`$. It's a saddle, too, only turned by 45°.

## One letter is missing: a trough

$`z = x^2`$ is a surface as well, if you say that it's a function of $`x`$ **and** $`y`$. The $`y`$ just doesn't matter:

```graph
alt: The surface z = x² in space: a long trough along the y-axis, with the same profile everywhere.
slider a = 35 (0..360 step 5)
view: a, 25, 0.8
x: -3.0..3.0
y: -1.4..3.0
surface x^2 for x in -1.5..1.5, y in -2..2
axes 2.4, 2.6, 3
```

Wherever a letter is missing, the surface runs straight ahead in its direction, like a gutter or a rail.

## Move it

It works as with curves in [AT5](/tracks/algebra-2/at05-slide-a-graph):

- $`z = x^2 + y^2 + 3`$ is the bowl, 3 higher
- $`z = -x^2 - y^2`$ is the bowl upside down, so a **hill**
- $`z = (x - 2)^2 + y^2`$ is the bowl with its lowest point at $`(2, 0)`$

There are gentler hills, too. $`z = 4e^{-x^2 - y^2}`$ is a round bump that gets flat far away from the middle. And $`z = \sqrt{x^2 + y^2}`$ is simply the distance from the origin. It's a **cone** with its tip at the bottom.

> [!PITFALL]
> $`x^2 + y^2`$ has no letter $`z`$ in it, but the surface has: what you draw is $`z = x^2 + y^2`$. In space, the equation $`x^2 + y^2 = 4`$ is something else, a tube with the radius 2.

> [!TIP]
> In the [graph tool](/math), a drawing in space needs a line such as `view: 35, 25` and a line such as `surface x^2 - y^2 for x in -2..2, y in -2..2`.

## Practice

1. How high is $`z = x^2 + y^2`$ above the point $`(3, 4)`$?
2. How high is $`z = x^2 - y^2`$ above the point $`(2, 3)`$?
3. What's the highest point of $`z = 7 - x^2 - y^2`$? Write three coordinates.
4. Where does the plane $`z = 6 - 2x - 3y`$ cut the z-axis? Write three coordinates.
5. And where does it cut the x-axis?
6. Above which point does $`z = (x - 1)^2 + (y + 4)^2`$ have its lowest place?
7. How high is the cone $`z = \sqrt{x^2 + y^2}`$ above $`(6, 8)`$?
8. Which shape is $`z = y^2`$: a bowl, a saddle or a trough?
9. Is the point $`(1, 2, 3)`$ on the surface $`z = x + y`$?

:::solution Answers
1. $`25`$
2. $`-5`$. It's below the ground there.
3. $`(0, 0, 7)`$
4. $`(0, 0, 6)`$. Put in 0 for the other two.
5. $`(3, 0, 0)`$. $`0 = 6 - 2x`$
6. $`(1, -4)`$. There, both squares are 0.
7. $`10`$. It's the distance of the point from the origin.
8. A trough. There's no $`x`$ in it.
9. Yes. $`1 + 2 = 3`$
:::

## Self-check

> [!CHECK]
> - How do you see that a formula gives a plane?
> - What's the difference between a bowl and a saddle, in the formula and in the picture?
> - What does it mean for the surface if one letter is missing?

## Checkpoint

For more complicated formulas, you need a way to find the shape on your own. It's the way you'd look into a cake: cut it. [MV2](/tracks/multivariable-calculus/mv02-slice-it)
