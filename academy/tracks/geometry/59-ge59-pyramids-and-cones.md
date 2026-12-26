---
title: "GE59: Pyramids and cones"
group: "Unit 7: Area and volume"
summary: Anything that comes to a point holds exactly a third.
---
## What you'll learn

- why a pyramid is a third of its prism
- the volume and the surface of a cone
- which of the two heights you need

## Three from a cube

A **pyramid** has a base, and triangles that meet in a point, the **apex**. A **cone** is the same with a circle as its base.

Take a cube, choose one corner, and join it to all the others. That cuts the cube into three pyramids. Each has one of the three far faces as its base, and all three are congruent. Here's one of them:

```graph
alt: A cube. Inside it lies a pyramid with the bottom face as its base, and its apex in an upper corner of the cube.
title: One of three pyramids
grid: none
x: -1.5..7.8
y: -1.2..6.4
segment (4, 0) (4, 4)
segment (4, 4) (0, 4)
segment (6, 1.4) (6, 5.4)
segment (6, 5.4) (2, 5.4)
segment (4, 4) (6, 5.4)
segment (0, 4) (2, 5.4)
dashed segment (2, 1.4) (2, 5.4)
polygon (0, 0) (4, 0) (6, 1.4) (2, 1.4)
polygon (0, 4) (0, 0) (4, 0)
polygon (0, 4) (4, 0) (6, 1.4)
dashed segment (0, 4) (2, 1.4)
```

So this pyramid is a third of the cube. With Cavalieri's principle, that's true for all the others: at every level, a pyramid's cut is a smaller copy of its base, and how much smaller depends only on the level. So pyramids with equal bases and equal heights are equally large, whatever the shape of the base is.

> **The volume of a pyramid or a cone is a third of base times height:** $`V = \frac{1}{3} \cdot B \cdot h`$. For a cone, that's $`V = \frac{1}{3} \pi r^2 h`$.

*The Great Pyramid had a square base with sides of 230 m, and it was 147 m high:*

```math
\frac{1}{3} \cdot 230^2 \cdot 147 = 2592100
```

That's about 2.6 million cubic meters.

## Two heights

The **height** goes from the apex straight down. The **slant height** $`s`$ goes down along the outside, to the middle of an edge. Together with a piece of the base, they make a right triangle:

```graph
alt: A cone with the radius r. The dashed height h goes from the apex straight down to the center of the base. The slant height s runs along the outside.
title: Height, radius and slant height
grid: none
x: -4..5
y: -1.6..5.2
curve (3*cos(t), 0.9*sin(t)) for t in pi..2pi
dashed curve (3*cos(t), 0.9*sin(t)) for t in 0..pi
segment (-3, 0) (0, 4)
segment (3, 0) (0, 4)
dashed segment (0, 0) (0, 4)
dashed segment (0, 0) (3, 0)
angle (3, 0) (0, 0) (0, 4)
text (-0.6, 1.6) "h"
text (1.3, 0.25) "r"
text (1.75, 2.2) "s"
```

> $`h^2 + r^2 = s^2`$

- For the **volume**, you need the height $`h`$.
- For the **surface**, you need the slant height $`s`$.

## The surface

Unroll the side of a cone, and you get a sector. Its radius is $`s`$, and its arc is as long as the edge of the base, $`2\pi r`$. Half of arc times radius ([GE56](/tracks/geometry/ge56-sectors-and-segments)) gives $`\pi r s`$:

> **The surface of a cone is** $`S = \pi r^2 + \pi r s`$.

For a pyramid, add the base and all the triangles. The height of each triangle is a slant height.

*A cone has a radius of 3 and a height of 4.* The slant height is $`\sqrt{3^2 + 4^2} = 5`$. Its volume and its surface are

```math
\frac{1}{3} \cdot \pi \cdot 3^2 \cdot 4 = 12\pi
```

```math
\pi \cdot 3^2 + \pi \cdot 3 \cdot 5 = 24\pi
```

> [!PITFALL]
> With the slant height, the volume comes out too large. If a problem gives you $`s`$ and asks for the volume, Pythagoras comes first.

> [!TIP]
> Fill a cone with water and pour it into the cylinder of the same width and height. You have to do it three times.

## Practice

1. A pyramid has a base of 36 and a height of 10. How large is its volume?
2. A pyramid has a square base with sides of 9, and it's 8 high. How large is its volume?
3. A cone has a radius of 6 and a height of 10. How large is its volume? Leave $`\pi`$ in your answer.
4. A cone has a radius of 5 and a height of 12. How long is its slant height?
5. How large is the surface of that cone? Leave $`\pi`$ in your answer.
6. A pyramid has a square base with sides of 10, and its height is 12. How large is its surface?
7. A cone has a radius of 8 and a slant height of 17. How large is its volume? Leave $`\pi`$ in your answer.
8. A pyramid has a volume of 80 and a base of 30. How high is it?
9. A paper cup is a cone, 7 cm wide and 9 cm high. How many cubic centimeters does it hold? Round to a whole number.

:::solution Answers
1. 120, because $`\frac{1}{3} \cdot 36 \cdot 10 = 120`$.
2. 216, because $`\frac{1}{3} \cdot 9^2 \cdot 8 = 216`$.
3. $`120\pi`$, because $`\frac{1}{3} \cdot \pi \cdot 6^2 \cdot 10 = 120\pi`$.
4. 13, because $`\sqrt{5^2 + 12^2} = 13`$.
5. $`90\pi`$, because $`\pi \cdot 5^2 + \pi \cdot 5 \cdot 13 = 90\pi`$.
6. 360. The slant height is $`\sqrt{12^2 + 5^2} = 13`$, and $`10^2 + 4 \cdot \frac{1}{2} \cdot 10 \cdot 13 = 360`$.
7. $`320\pi`$. The height is $`\sqrt{17^2 - 8^2} = 15`$, and $`\frac{1}{3} \cdot \pi \cdot 8^2 \cdot 15 = 320\pi`$.
8. 8. From $`\frac{1}{3} \cdot 30 \cdot x = 80`$ comes $`x = 8`$.
9. 115. The radius is 3.5, and $`\frac{1}{3} \cdot \pi \cdot 3.5^2 \cdot 9 \approx 115`$.
:::

## Self-check

> [!CHECK]
> - Into how many equal pyramids can you cut a cube?
> - Which height belongs to the volume, and which to the surface?
> - What does the side of a cone look like when you unroll it?

## Checkpoint

One solid is left, and it has no edge and no flat face at all: [GE60](/tracks/geometry/ge60-spheres).
