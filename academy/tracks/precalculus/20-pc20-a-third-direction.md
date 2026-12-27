---
title: "PC20: A third direction"
group: "Unit 2: Curves that move, points in space"
summary: One more number, and you can say where a fly is in your room.
---
## What you'll learn

- how three numbers describe a place in space
- how to find a distance and a midpoint
- how to read a drawing of space

## Three numbers

On paper, two numbers are enough for every place. A fly in your room needs three: how far forward, how far to the side, and how high. So there's a third axis, the **z-axis**, perpendicular to the other two:

```math
P = (3, 4, 2)
```

Go 3 along the x-axis, then 4 parallel to the y-axis, and then 2 up. Turn the picture with the slider:

```graph
alt: Three axes in space and a box from the origin to the point P = (3, 4, 2). The box is 3 along x, 4 along y and 2 along z. A slider turns the view.
title: The way to P
grid: none
x: -4.5..6
y: -3..4
slider w = 30 (0..90 step 5)
dashed segment (0, 0) (-4.5*sin(w°), -1.755*cos(w°)) "x"
dashed segment (0, 0) (5.5*cos(w°), -2.145*sin(w°)) "y"
dashed segment (0, 0) (0, 3.036) "z"
segment (-3*sin(w°), -1.17*cos(w°)) (-3*sin(w°) + 4*cos(w°), -1.17*cos(w°) - 1.56*sin(w°))
segment (4*cos(w°), -1.56*sin(w°)) (-3*sin(w°) + 4*cos(w°), -1.17*cos(w°) - 1.56*sin(w°))
segment (-3*sin(w°), 1.84 - 1.17*cos(w°)) (-3*sin(w°) + 4*cos(w°), 1.84 - 1.17*cos(w°) - 1.56*sin(w°))
segment (4*cos(w°), 1.84 - 1.56*sin(w°)) (-3*sin(w°) + 4*cos(w°), 1.84 - 1.17*cos(w°) - 1.56*sin(w°))
segment (0, 1.84) (-3*sin(w°), 1.84 - 1.17*cos(w°))
segment (0, 1.84) (4*cos(w°), 1.84 - 1.56*sin(w°))
segment (-3*sin(w°), -1.17*cos(w°)) (-3*sin(w°), 1.84 - 1.17*cos(w°))
segment (4*cos(w°), -1.56*sin(w°)) (4*cos(w°), 1.84 - 1.56*sin(w°))
segment (-3*sin(w°) + 4*cos(w°), -1.17*cos(w°) - 1.56*sin(w°)) (-3*sin(w°) + 4*cos(w°), 1.84 - 1.17*cos(w°) - 1.56*sin(w°))
point P = (-3*sin(w°) + 4*cos(w°), 1.84 - 1.17*cos(w°) - 1.56*sin(w°))
```

In a drawing like this, imagine that the x-axis comes toward you, the y-axis goes to the right, and the z-axis goes up.

## Three walls

Look into the corner of a room. The floor and the two walls are the three **coordinate planes**:

| Plane | What's true there |
|---|---|
| the xy-plane, the floor | $`z = 0`$ |
| the xz-plane, a wall | $`y = 0`$ |
| the yz-plane, the other wall | $`x = 0`$ |

So the last coordinate of $`(3, 4, 2)`$ tells you that it's 2 above the floor. Points with a negative $`z`$ are in the basement.

> [!PITFALL]
> On paper, $`x = 3`$ is a line. In space, it's a whole wall, because $`y`$ and $`z`$ can be anything.

## How far?

*How far is $`(3, 4, 2)`$ from the origin?* Use Pythagoras twice. On the floor, the way to $`(3, 4, 0)`$ is $`\sqrt{3^2 + 4^2} = 5`$. This way and the height 2 are the short sides of an upright triangle:

```math
\sqrt{5^2 + 2^2} = \sqrt{3^2 + 4^2 + 2^2} = \sqrt{29}
```

The first root disappears, and you only add one more square. The same works for any two points:

```math
d = \sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2 + (z_2 - z_1)^2}
```

> **Subtract, square, add, take the root, just as in the plane, only with one more square.**

*From $`(1, 2, 3)`$ to $`(3, 5, 9)`$:* the differences are 2, 3 and 6, so it's $`\sqrt{4 + 9 + 36} = 7`$.

## Halfway

The midpoint is the average of each coordinate, as always. Between $`(1, 2, 3)`$ and $`(3, 5, 9)`$, it's

```math
\left(\frac{1 + 3}{2}, \frac{2 + 5}{2}, \frac{3 + 9}{2}\right) = \left(2, \frac{7}{2}, 6\right)
```

## Through a box

*What's the longest stick that fits into a box of 2 by 6 by 9?* The way from one corner to the opposite one:

```math
\sqrt{2^2 + 6^2 + 9^2} = 11
```

It's longer than each side, and it touches no wall on its way.

> [!TIP]
> The math tools take three coordinates, too: [`dist((1, 2, 3), (3, 5, 9))`](/math#dist%28%281,%202,%203%29,%20%283,%205,%209%29%29).

## Practice

1. How far is $`(1, 2, 2)`$ from the origin?
2. How far is it from $`(4, -1, 6)`$ to $`(6, 5, 9)`$?
3. What's the midpoint of $`(2, 0, -4)`$ and $`(6, 3, 8)`$?
4. How far is $`(2, -1, 5)`$ from the floor?
5. How far is $`(3, 4, 12)`$ from the z-axis?
6. Mirror $`(2, 5, -1)`$ in the xy-plane. Where is it now?
7. A pole stands on the floor at $`(4, 7, 0)`$, and it's 3 high. Where is its top?
8. How long is the way through a cube with the side 5, from corner to opposite corner, exactly?
9. Does a stick of 1 m fit into a box of 60 by 60 by 50 cm?

:::solution Answers
1. $`3`$, from $`\sqrt{1 + 4 + 4}`$.
2. $`7`$, from the differences 2, 6 and 3.
3. $`\left(4, \frac{3}{2}, 2\right)`$
4. $`5`$, its last coordinate.
5. $`5`$, from $`\sqrt{3^2 + 4^2}`$. The height doesn't matter.
6. $`(2, 5, 1)`$
7. $`(4, 7, 3)`$
8. $`5\sqrt{3}`$
9. No. Even from corner to corner, it's only $`98.5`$ cm.
:::

## Self-check

> [!CHECK]
> - What does $`y = 0`$ look like in space?
> - Where does Pythagoras come in twice?
> - Which coordinate tells you the height?

## Checkpoint

All points with the same distance from one place, that was a circle. And in space? [PC21](/tracks/precalculus/pc21-spheres).
