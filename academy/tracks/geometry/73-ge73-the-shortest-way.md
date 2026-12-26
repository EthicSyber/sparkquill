---
title: "GE73: The shortest way"
group: "Unit 8: Coordinates and moving shapes"
summary: Reflect one point, and a bent way turns into a straight line.
---
## What you'll learn

- how a reflection finds the shortest way over a line
- why light and billiard balls do the same
- how unfolding helps on a solid

## Water for the horses

A rider is at $`A`$ and wants to go to the camp at $`B`$. On the way, the horse has to drink from the river. *At which point of the bank should they stop?* Try it:

```graph
alt: The points A at (0, 2) and B at (6, 6) above the x-axis, which is the river. A slider moves the point P along the river. The dashed segment leads from P to the mirror image of B below the river.
size: equal
x: -1..8
y: -7..7
xstep: 1
ystep: 1
slider p = 4 (0..6 step 0.5)
point A = (0, 2)
point B = (6, 6)
point P = (p, 0)
point C = (6, -6) "B'"
segment A P
segment P B
dashed segment P C
show "Way" = dist(A, P) + dist(P, B)
```

Reflect $`B`$ over the river. The way from $`P`$ to $`B`$ is as long as the way from $`P`$ to $`B'`$, because the river is the perpendicular bisector of $`BB'`$. So the whole way over $`P`$ is as long as the way from $`A`$ over $`P`$ to $`B'`$. And that one is shortest when it's **straight**.

> **Reflect one of the points, and draw the straight line. Where it crosses the mirror is the best place.**

*How long is the shortest way here?* From $`(0, 2)`$ to $`(6, -6)`$:

```math
\sqrt{6^2 + 8^2} = 10
```

*And where do they stop?* The line has the slope $`\frac{-6 - 2}{6 - 0} = -\frac{4}{3}`$, so it's $`y = -\frac{4}{3}x + 2`$. It reaches the river when $`\frac{4}{3}x = 2`$, so at $`x = 1.5`$.

## In at one angle, out at the same

At the best point, the way comes in and goes out at the same angle to the river. The outgoing angle equals the one of its mirror image, and that one is a vertical angle of the incoming one.

Light does exactly that on a mirror, and a ball on the cushion of a billiard table. To hit a ball over the cushion, aim at its mirror image.

> [!TIP]
> How high does a mirror have to be so that you see yourself from head to foot? Half your height is enough, however far away you stand. The mirror is halfway between you and your image, so it cuts all your lines of sight in half.

## Unfold it

*An ant sits in a corner of a cube with edges of 10 and wants to go to the opposite corner, along the surface.* Straight through the cube isn't possible. But unfold two faces, and they make a rectangle of 20 by 10. Now the shortest way is a straight line again:

```math
\sqrt{20^2 + 10^2} = 10\sqrt{5}
```

That's about 22.4. Along the edges, it would be 30.

> [!PITFALL]
> There's often more than one way to unfold a solid. With a box of 5 by 4 by 3, the three ways give different lengths. Work out all of them, and take the shortest.

It's the same idea as with the river: make the bent way straight with a move that doesn't change its length.

## Practice

The x-axis is the river in 1 to 4.

1. How long is the shortest way from $`(0, 5)`$ over the river to $`(9, 7)`$?
2. How long is the shortest way from $`(0, 1)`$ over the river to $`(3, 3)`$?
3. Which point do you aim at to go from $`(2, 4)`$ over the river to $`(8, 3)`$ on the shortest way?
4. At which point of the river does the shortest way from $`(0, 3)`$ to $`(8, 3)`$ touch it?
5. Light meets a mirror at an angle of 35° to its surface. How large is the angle between the ray that comes in and the one that goes out?
6. Somebody is 180 cm tall. How many centimeters high does a mirror have to be at least to show them completely?
7. A can has a circumference of 24 cm and is 10 cm high. An ant crawls from the bottom edge to the top edge and exactly once around. How many centimeters is the shortest way?
8. How long is the shortest way along the surface of a box of 5 by 4 by 3, from one corner to the opposite one? Give a simplified root.

:::solution Answers
1. 15. The image of the second point is $`(9, -7)`$, and $`\sqrt{9^2 + 12^2} = 15`$.
2. 5. The image is $`(3, -3)`$, and $`\sqrt{3^2 + 4^2} = 5`$.
3. At $`(8, -3)`$, the mirror image of the goal.
4. At $`(4, 0)`$. Both points are equally high, so by symmetry it's the middle.
5. 110°, because $`180 - 35 - 35 = 110`$.
6. 90, because $`180 \div 2 = 90`$.
7. 26. Unroll the side of the can: $`\sqrt{24^2 + 10^2} = 26`$.
8. $`\sqrt{74}`$. Unfolded, it's $`\sqrt{5^2 + 7^2} = \sqrt{74}`$, $`\sqrt{4^2 + 8^2} = \sqrt{80}`$ or $`\sqrt{3^2 + 9^2} = \sqrt{90}`$. The first one is the shortest.
:::

## Self-check

> [!CHECK]
> - Why is the way to the mirror image as long as the way to the point?
> - Which two angles are equal where a ray meets a mirror?
> - What do the river and the cube have in common?

## Checkpoint

You've reached the last lesson. Take a look back at everything you can do now: [GE74](/tracks/geometry/ge74-all-of-geometry).
