---
title: "GE71: Make it larger or smaller"
group: "Unit 8: Coordinates and moving shapes"
summary: Multiply every distance from one point. The shape stays, and the size doesn't.
---
## What you'll learn

- what a dilation is
- how to do it with coordinates
- what "similar" really means

## Away from the center

Shine a lamp on a paper cutout, and the shadow on the wall is a larger copy. The rays start at one point, and everything is moved outward along them.

> **A dilation with the factor $`k`$ makes every distance from the center $`k`$ times as long.** Each point stays on its ray from the center.

```graph
alt: A triangle and its image, scaled from the origin. A slider changes the factor. Dashed rays lead from the origin through the corners.
size: equal
x: -1..10
y: -1..8
xstep: 1
ystep: 1
slider k = 2 (0.5..3 step 0.25)
point O = (0, 0)
point A = (2, 1)
point B = (3, 1)
point C = (2, 2.5)
dashed ray O A
dashed ray O B
dashed ray O C
polygon A B C
polygon (2k, k) (3k, k) (2k, 2.5k)
show "Factor" = k
```

With a factor of more than 1 it gets larger, and with a factor between 0 and 1 smaller. With the origin as the center, it couldn't be simpler:

> $`(x, y) \to (kx, ky)`$

*Scale $`(6, -4)`$ with the factor $`\frac{3}{2}`$:* it goes to $`(9, -6)`$.

## What stays, what grows

Take a segment and its image. Together with the center, they make two similar triangles, by SAS for similarity ([GE29](/tracks/geometry/ge29-similar-by-their-sides)). So the image is $`k`$ times as long, and parallel to the original.

- **Angles** stay the same.
- **Directions** stay the same. Every line goes to a parallel one, or to itself.
- **Lengths** are multiplied by $`k`$.
- **Areas** are multiplied by $`k^2`$, as in [GE32](/tracks/geometry/ge32-twice-as-large).

> [!PITFALL]
> The distance to the center is multiplied, not the distance to the original. With the factor 3, a point 5 away from the center goes to 15, so it moves by 10.

## Another center

*Scale $`(4, 3)`$ with the factor 3 from $`(1, 2)`$.* Look from the center: the point is 3 to the right and 1 up. Three times that is 9 to the right and 3 up. So it lands on $`(10, 5)`$.

And if you want to find the center: draw lines through each point and its image. They all meet there.

## What similar means

> **Two shapes are similar when slides, turns, reflections and a dilation take one to the other.**

That also works for shapes without corners. **All circles are similar**: slide one center onto the other, then scale with the factor $`\frac{R}{r}`$. That's why $`\pi`$ is the same for all of them.

> [!TIP]
> A map is a dilation with a tiny factor. At 1 to 25,000, one centimeter on paper is 250 m outside.

## Practice

1. The point $`(3, -4)`$ is scaled from the origin with the factor 5. Where does it land?
2. The point $`(12, 8)`$ is scaled from the origin with the factor $`\frac{1}{4}`$. Where does it land?
3. The point $`(5, 3)`$ is scaled from $`(1, 1)`$ with the factor 2. Where does it land?
4. A segment of 14 is scaled with the factor 0.5. How long is its image?
5. A triangle with an area of 5 is scaled with the factor 4. How large is the area of its image?
6. A dilation from the origin takes $`(6, 9)`$ to $`(4, 6)`$. What's the factor?
7. A line has the slope 3 and is scaled with the factor 2. What's its slope now?
8. A slide is 10 cm from the lamp and 3 cm high. Its image on the wall is 90 cm high. How many centimeters is the wall from the lamp?
9. A point is 5 away from the center. How far does it move with the factor 4?

:::solution Answers
1. $`(15, -20)`$, because $`5 \cdot 3 = 15`$ and $`5 \cdot (-4) = -20`$.
2. $`(3, 2)`$, because $`12 \div 4 = 3`$ and $`8 \div 4 = 2`$.
3. $`(9, 5)`$. From the center, it's 4 to the right and 2 up, and then 8 to the right and 4 up.
4. 7, because $`14 \cdot 0.5 = 7`$.
5. 80, because $`5 \cdot 4^2 = 80`$.
6. $`\frac{2}{3}`$, because $`4 \div 6 = \frac{2}{3}`$, and $`6 \div 9 = \frac{2}{3}`$ as well.
7. 3. Every line goes to a parallel one.
8. 300. The factor is $`90 \div 3 = 30`$, and $`30 \cdot 10 = 300`$.
9. 15. It ends up 20 away, and $`20 - 5 = 15`$.
:::

## Self-check

> [!CHECK]
> - What does the center of a dilation do?
> - What happens to angles, lengths and areas?
> - Why are all circles similar?

## Checkpoint

Some shapes land on themselves when you move them. That's what makes them beautiful: [GE72](/tracks/geometry/ge72-symmetry).
