---
title: "MV66: Around the lake"
group: "Unit 5: Flux and the big theorems"
summary: The area of a region, found by walking around it.
---
## What you'll learn

- how to find an area from the edge alone
- the shoelace formula for polygons
- how a machine measures areas on a map

## You can't walk across a lake

How large is a lake? You can't cross it with a tape, but you can walk around it with a GPS. Is that enough? Yes!

Take a field whose curl is 1 everywhere. Then Green's theorem adds up a 1 for each bit of area. The field $`(0, x)`$ has the curl 1, and $`(-y, 0)`$ does, too. So has the middle of both:

> **Area $`= \oint x \, dy = \oint -y \, dx = \frac{1}{2} \oint x \, dy - y \, dx`$**

All three are right. The last one treats both letters the same, and often it's the shortest.

## The ellipse in two lines

$`(a\cos t, b\sin t)`$ goes around an ellipse once. Then

```math
\frac{1}{2} \int_0^{2\pi} (a\cos t \cdot b\cos t + b\sin t \cdot a\sin t) \, dt = \frac{1}{2} \cdot 2\pi \cdot ab = \pi ab
```

No roots, no tricks. With $`a = b = r`$, it's the circle.

## Only corners

On a straight side from $`(x_1, y_1)`$ to $`(x_2, y_2)`$, the integral of $`x \, dy - y \, dx`$ is just $`x_1 y_2 - x_2 y_1`$. So for a polygon, go from corner to corner and add up. This is called the **shoelace formula**, because you multiply crosswise.

```graph
alt: A region with four corners that can be dragged. Its area is shown below, calculated only from the corners.
title: Drag the corners
x: -1..7
y: -1..5
size: equal
drag A = (0, 0)
drag B = (5, 0.5)
drag C = (6, 4)
drag D = (1, 3)
polygon A B C D
show "x dy - y dx, half of it" = (A_x*B_y - B_x*A_y + B_x*C_y - C_x*B_y + C_x*D_y - D_x*C_y + D_x*A_y - A_x*D_y)/2
```

**Example.** The corners $`(0, 0)`$, $`(4, 0)`$ and $`(1, 3)`$ give $`0`$, then $`4 \cdot 3 - 1 \cdot 0 = 12`$, then $`0`$. Half of it is 6.

Every map program calculates the area of a field or a country like that. And long before computers, there was the **planimeter**: an arm with a little wheel. You trace the edge of a region on a map with a pin, the wheel turns, and at the end it shows the area. It's Green's theorem, made of brass.

> [!PITFALL]
> If you go around clockwise, the area comes out negative. That's no mistake, only the other direction. And the corners need their order around the region, or the sides cross.

> [!TIP]
> `enclosed((3cos(t), 2sin(t)), (t, 0, 2pi))` ([try it](/math#enclosed%28%283cos%28t%29%2C%202sin%28t%29%29%2C%20%28t%2C%200%2C%202pi%29%29)) finds the area inside of a curve, and `enclosed((0, 0), (4, 0), (1, 3))` ([try it](/math#enclosed%28%280%2C%200%29%2C%20%284%2C%200%29%2C%20%281%2C%203%29%29)) the area of a polygon.

## Practice

1. How large is the triangle with the corners $`(0, 0)`$, $`(5, 1)`$ and $`(2, 4)`$?
2. How large is the region with the corners $`(0, 0)`$, $`(3, 0)`$, $`(4, 2)`$ and $`(1, 3)`$?
3. How large is the inside of $`(3\cos t, 2\sin t)`$?
4. $`\oint x \, dy`$ around the circle with the radius 5?
5. $`\oint -y \, dx`$ around a square with the side 3?
6. How large is the star $`(\cos^3 t, \sin^3 t)`$?
7. For $`t`$ from $`-1`$ to 1, $`(t^2 - 1, t^3 - t)`$ makes a loop. How large is its inside?
8. How large is the region with the corners $`(0, 0)`$, $`(2, 0)`$, $`(3, 1)`$, $`(2, 3)`$ and $`(0, 2)`$?
9. $`\oint -2y \, dx + 3x \, dy`$ around a region with the area 4?

:::solution Answers
1. $`9`$. Half of $`5 \cdot 4 - 2 \cdot 1`$
2. $`8`$. Half of $`6 + 10`$
3. $`6\pi`$
4. $`25\pi`$. It's the area.
5. $`9`$. Here, too
6. $`\frac{3\pi}{8}`$. $`\frac{3}{2} \int_0^{2\pi} \cos^2 t \sin^2 t \, dt`$
7. $`\frac{8}{15}`$. $`\frac{1}{2} \int_{-1}^{1} (t^2 - 1)^2 \, dt`$
8. $`\frac{13}{2}`$. Half of $`2 + 7 + 4`$
9. $`20`$. The curl is $`3 + 2 = 5`$.
:::

## Self-check

> [!CHECK]
> - Which property does a field need, so that its loop integral is the area?
> - What does the sign of the result tell you?
> - What do you do with each side in the shoelace formula?

## Checkpoint

So far, you've counted wheels inside. But there's flux across the edge, too, and it counts something else: [MV67](/tracks/multivariable-calculus/mv67-count-the-taps).
