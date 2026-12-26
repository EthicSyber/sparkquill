---
title: "GE60: Spheres"
group: "Unit 7: Area and volume"
summary: Archimedes was so proud of this one that he wanted it on his tombstone.
---
## What you'll learn

- the volume of a sphere, and where it comes from
- its surface
- how the sphere, the cylinder and the cone belong together

## The same distance, in all directions

A **sphere** is made of all points in space that have the same distance from the center. Every cut through it is a circle. The largest one goes through the center.

```graph
alt: A sphere with the center O and the radius r. Its largest circle is drawn as an ellipse, and the back half of it is dashed.
title: A sphere
grid: none
x: -5..5
y: -4.6..4.6
point O = (0, 0)
circle O 4
curve (4*cos(t), 1.2*sin(t)) for t in pi..2pi
dashed curve (4*cos(t), 1.2*sin(t)) for t in 0..pi
segment (0, 0) (4, 0) "r"
```

## A cylinder without a cone

Compare two solids. Both are $`r`$ high, and both fit on a circle with the radius $`r`$:

- half a sphere with the radius $`r`$
- a cylinder with the radius $`r`$ and the height $`r`$, with a cone drilled out of it whose point is at the bottom

Cut both at the height $`h`$.

- In the half sphere, the cut is a circle. Its radius $`x`$ is the leg of a right triangle with the hypotenuse $`r`$, so $`x^2 = r^2 - h^2`$. The cut has the area $`\pi(r^2 - h^2)`$.
- In the other solid, the cut is a ring. The outer radius is $`r`$. The cone is as wide as it's high, so the inner radius is $`h`$. The ring has the area $`\pi r^2 - \pi h^2`$.

Move the level up and down:

```graph
alt: On the left, half a sphere, and on the right, a cylinder with a cone drilled out of it, both seen from the side. A slider moves a level up and down. The areas of both cuts stay equal.
grid: none
x: -5.5..13.5
y: -1..5
slider h = 2 (0..4 step 0.5)
curve (4*cos(t), 4*sin(t)) for t in 0..pi
segment (-4, 0) (4, 0)
polygon (5, 4) (5, 0) (13, 0) (13, 4) (9, 0)
segment (5, 4) (13, 4)
dashed line (0, h) (1, h)
show "Circle" = pi*(16 - h^2)
show "Ring" = pi*16 - pi*h^2
```

At every level, both cuts are equal. So by Cavalieri's principle, both solids have the same volume. And the second one is easy: a cylinder minus a cone is $`\pi r^3 - \frac{1}{3} \pi r^3 = \frac{2}{3} \pi r^3`$. The whole sphere is twice that:

> **The volume of a sphere is** $`V = \frac{4}{3} \pi r^3`$.

*A ball has a radius of 6:* $`\frac{4}{3} \cdot \pi \cdot 6^3 = 288\pi`$, about 905.

## The surface

Think of the sphere as very many thin pyramids. Their points meet at the center, and their bases make up the surface. The height of each is $`r`$. So $`V = \frac{1}{3} \cdot S \cdot r`$. Put in the volume you know, and solve for $`S`$:

> **The surface of a sphere is** $`S = 4\pi r^2`$.

That's exactly four of its largest circles.

*The earth has a radius of 6,371 km:* $`4 \cdot \pi \cdot 6371^2 \approx 510064472`$ km², about 510 million.

> [!PITFALL]
> To tell the two formulas apart, look at the power. A surface is measured in squares, so it has $`r^2`$. A volume is measured in cubes, so it has $`r^3`$.

## One, two, three

Put a sphere into a cylinder where it just fits, and a cone with the same width and height next to it. With the radius $`r`$, all three are $`2r`$ high.

| Solid | Volume |
|---|---|
| cone | $`\frac{1}{3} \cdot \pi r^2 \cdot 2r = \frac{2}{3} \pi r^3`$ |
| sphere | $`\frac{4}{3} \pi r^3`$ |
| cylinder | $`\pi r^2 \cdot 2r = \frac{6}{3} \pi r^3`$ |

They're in the ratio 1 to 2 to 3. That's what Archimedes wanted on his tombstone.

> [!TIP]
> A sphere fills two thirds of the cylinder around it. So with a can for three tennis balls, a third of it is air.

## Practice

Leave $`\pi`$ in your answer in 1 to 5.

1. A sphere has a radius of 3. How large is its volume?
2. How large is the surface of that sphere?
3. A sphere has a diameter of 20. How large is its surface?
4. Half a sphere has a radius of 9. How large is its volume?
5. A sphere has a surface of $`64\pi`$. How large is its volume?
6. A sphere has a surface of $`196\pi`$. How long is its radius?
7. A soccer ball has a radius of 11 cm. How many square centimeters of leather does it need? Round to a whole number.
8. Two scoops of ice cream are spheres with a radius of 2.5 cm. How many cubic centimeters are they together? Round to a whole number.
9. One balloon has twice the radius of another. How many times as much air does it hold?

:::solution Answers
1. $`36\pi`$, because $`\frac{4}{3} \cdot \pi \cdot 3^3 = 36\pi`$.
2. $`36\pi`$, because $`4 \cdot \pi \cdot 3^2 = 36\pi`$. The same number, but in squares instead of cubes.
3. $`400\pi`$. The radius is 10, and $`4 \cdot \pi \cdot 10^2 = 400\pi`$.
4. $`486\pi`$, because $`\frac{2}{3} \cdot \pi \cdot 9^3 = 486\pi`$.
5. $`\frac{256}{3}\pi`$. The radius is $`\sqrt{64 \div 4} = 4`$, and $`\frac{4}{3} \cdot \pi \cdot 4^3 = \frac{256}{3}\pi`$.
6. 7, because $`\sqrt{196 \div 4} = 7`$.
7. 1521, because $`4 \cdot \pi \cdot 11^2 \approx 1521`$.
8. 131, because $`2 \cdot \frac{4}{3} \cdot \pi \cdot 2.5^3 \approx 131`$.
9. 8, because $`2^3 = 8`$.
:::

## Self-check

> [!CHECK]
> - Which two solids have the same cut at every level?
> - How do you get from the volume to the surface?
> - Which formula has $`r^2`$, and which has $`r^3`$?

## Checkpoint

You have all the pieces. Now build something from them: [GE61](/tracks/geometry/ge61-solids-put-together).
