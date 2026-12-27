---
title: "PC4: Dishes and headlights"
group: "Unit 1: Conic sections"
summary: Whatever comes in straight goes to one point. That's why a dish is a parabola.
---
## What you'll learn

- why light and radio waves meet at the focus
- how to place the receiver of a dish
- where else this curve carries, throws and shines

## All rays to one point

Light hits a mirror and leaves at the same angle. On a parabola, that has a surprising result: every ray that comes in parallel to the axis is sent **to the focus**, no matter where it hits.

```graph
alt: A dish with the shape x squared equals 8y and its focus F at (0, 2). Four rays come straight down, hit the dish at different places, and all go on to the focus. A slider moves two of them.
title: Straight down, then to the focus
size: equal
x: -7..7
y: -1..8
xstep: 1
ystep: 1
slider a = 5 (0.5..6.5 step 0.5)
y = x^2/8 for -7.5..7.5
point F = (0, 2)
point Q = (a, a^2/8)
vector (a, 8) Q
vector Q F
vector (-3, 8) (-3, 9/8)
vector (-3, 9/8) F
vector (2, 8) (2, 1/2)
vector (2, 1/2) F
show "length of the way from the height 8" = 8 - a^2/8 + dist(Q, F)
```

Move the ray and look at the number below: every way has the **same length**. That's the definition at work. From the dish to the focus, it's as far as from the dish to the directrix. So the whole way is as long as the straight way from the start down to the directrix, and that's the same for all.

For a radio wave, this is perfect. All parts of it arrive at the same time and make each other stronger.

It works backwards, too. Put a lamp into the focus, and all rays leave parallel. That's a headlight.

## Build a dish

*A satellite dish is 80 cm wide and 10 cm deep. How far from the bottom does the receiver have to be?*

Put the vertex at the origin. The edge of the dish is at $`(40, 10)`$. This point is on the curve:

```math
\begin{aligned}
x^2 &= 4py \\
40^2 &= 4p \cdot 10 \\
1600 &= 40p \\
p &= 40
\end{aligned}
```

The receiver belongs 40 cm above the bottom of the dish.

> **Put the vertex at the origin, find one point of the edge, and solve for** $`p`$.

> [!PITFALL]
> The width of the dish is twice the $`x`$ of its edge. Take half.

## Bridges and jets of water

The main cable of a hanging bridge is a parabola, too, because each meter of road pulls equally hard. *The towers are 200 m apart and reach 50 m above the lowest point of the cable. How high is the cable 40 m from the middle?*

The tower gives you the point $`(100, 50)`$. From $`100^2 = 4p \cdot 50`$, you get $`4p = 200`$. Then:

```math
y = \frac{40^2}{200} = 8
```

It's 8 m above its lowest point.

Water from a fountain, a ball in the air, a jump: without the drag of the air, they all fly along a parabola that opens downward. You'll see why in the next unit.

## Practice

1. A dish has the shape $`x^2 = 60y`$, in centimeters. How far from the vertex is the focus?
2. A dish is 120 cm wide and 20 cm deep. How far from the bottom is the focus, in centimeters?
3. A headlight has its lamp 3 cm from the vertex and is 12 cm wide at its front. How deep is it, in centimeters?
4. A solar cooker is 1 m wide and 25 cm deep. How far from the bottom does the pot belong, in centimeters?
5. The towers of a bridge are 400 m apart and reach 80 m above the lowest point of the cable. How high is the cable above this point 100 m from the middle, in meters?
6. An arch has the shape of a parabola. It's 8 m high and 16 m wide at the ground. How high is it 4 m from its middle, in meters?
7. A radio telescope is 100 m wide, and its focus is 50 m from the vertex. How deep is it, in meters?
8. A ray comes straight down onto the dish $`x^2 = 8y`$, starts at the height 10, and goes on to the focus. How long is its way?

:::solution Answers
1. $`15`$, because $`4p = 60`$.
2. $`45`$, from $`60^2 = 4p \cdot 20`$.
3. $`3`$, from $`6^2 = 12y`$.
4. $`25`$, from $`50^2 = 4p \cdot 25`$. The pot is exactly at the height of the edge.
5. $`20`$. Half as far from the middle means a quarter of the height.
6. $`6`$. It has come down by $`8 \cdot \frac{4^2}{8^2} = 2`$.
7. $`12.5`$, from $`50^2 = 200y`$.
8. $`12`$. It's as long as the way down to the directrix $`y = -2`$.
:::

## Self-check

> [!CHECK]
> - Which rays go through the focus?
> - Why do they all arrive at the same time?
> - What do you put at the origin to work out a dish?

## Checkpoint

One focus and a line make a parabola. What do two foci make? [PC5](/tracks/precalculus/pc05-two-pins-and-a-thread).
