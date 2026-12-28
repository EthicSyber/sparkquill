---
title: "MV3: Maps of mountains"
group: "Unit 1: Surfaces and slopes"
summary: Level curves turn a surface into a flat map, and they show where it's steep.
---
## What you'll learn

- what a level curve is
- how to read a map with level curves
- how the shape and the steepness show on it

## The lines on a hiking map

A hiking map is flat, and still you can see every hill on it. Thin lines run across it, and next to some of them, there's a number such as 1200. Along such a line, every point is 1200 meters high. Walk along it, and you go neither up nor down.

A shoreline is such a line, too: all of its points are at the height of the water. If the water rises by a meter, it draws the next one.

> **The level curve of $`f`$ for the height $`c`$ is made of all the points with $`f(x, y) = c`$.**

A picture with several of them is a **contour map**. On weather maps, the lines join places with the same pressure, and on heat maps, with the same temperature.

## Draw one

Take $`f(x, y) = x^2 + 4y^2`$. For the height 4, you need all the points with

```math
x^2 + 4y^2 = 4
```

That's an ellipse ([PC5](/tracks/precalculus/pc05-two-pins-and-a-thread)). Other heights give other ellipses, each one around the last:

```graph
alt: Level curves of x² + 4y² at the heights 1, 4, 8 and 16: ellipses, each inside the next one. A point on them can be moved, and its height is shown.
x: -5..5
y: -3..3
levels x^2 + 4y^2 at 1, 4, 8, 16
drag A = (2, 1) step 0.5
show "height" = A_x^2 + 4A_y^2
```

Move the point along one of the curves, and its height stays the same.

*Which level curve goes through $`(2, 1)`$?* Find the height first: $`f(2, 1) = 4 + 4 = 8`$. So it's the curve $`x^2 + 4y^2 = 8`$.

## Close lines, steep ground

Between two neighboring lines, the height changes by the same amount each time. If the lines are **close together**, you climb that much on a short way: it's steep. If they're **far apart**, it's gentle.

On $`x^2 + y^2`$, the circles for 1, 2, 3, 4 have the radii 1, 1.41, 1.73 and 2. They get closer and closer, because the bowl gets steeper toward the outside.

*On a map with the scale 1 : 25,000, two lines are 4 mm apart, and they're 20 m apart in height. How steep is it?* On the ground, 4 mm are 100 m ([AR70](/tracks/arithmetic/ar70-a-world-on-paper)). So the slope is $`\frac{20}{100} = 0.2`$, a slope of 20%.

## What a saddle looks like

```graph
alt: Level curves of x² - y² at -4, -1, 0, 1 and 4. The curve for 0 is a cross of two lines, and the others bend around it.
x: -4..4
y: -3..3
levels x^2 - y^2 at -4, -1, 0, 1, 4
```

At a peak or at the bottom of a valley, the curves are rings. At a pass, two level curves cross each other, and the height goes up on two sides and down on the other two.

> [!NOTE]
> Two level curves for **different** heights never meet. A point can't be 1200 m and 1300 m high at the same time.

## One dimension more

For a function of three letters, such as the temperature in a room, there's no surface you could draw. You'd need a fourth direction for the values. But you can still draw where it's exactly 20 degrees. That's a **level surface**. For $`f(x, y, z) = x^2 + y^2 + z^2`$, these are spheres.

> [!PITFALL]
> A contour map lies flat on the ground. The curve $`x^2 + 4y^2 = 8`$ is a set of points $`(x, y)`$. The height isn't a direction in this picture, it's the number written next to the curve.

> [!TIP]
> `level(x^2 + 4y^2, (2, 1))` ([try it](/math#level%28x%5E2%20%2B%204y%5E2%2C%20%282%2C%201%29%29)) finds the level curve through a point. In a graph, `levels x^2 + 4y^2 at 1, 4, 8, 16` draws them.

## Practice

1. Which level curve of $`x^2 + y^2`$ goes through $`(3, 4)`$? Write an equation.
2. Which level curve of $`xy`$ goes through $`(2, 6)`$?
3. What height does the level curve of $`x^2 y`$ through $`(3, 2)`$ have?
4. The level curve of $`2x + y`$ for the height 4 is a line. Where does it cut the y-axis? Write a point.
5. The level curve of $`y - x^2`$ for the height 0 is a parabola. Solve its equation for $`y`$.
6. Two lines on a map are 50 m apart on the ground and 20 m apart in height. How steep is it there, in percent?
7. How many points are on the level curve of $`x^2 + y^2`$ for the height $`-1`$?
8. The level surface of $`x^2 + y^2 + z^2`$ for the value 9 is a sphere. What's its radius?
9. The lines on a map get closer toward the north. Does it get steeper or flatter?

:::solution Answers
1. $`x^2 + y^2 = 25`$
2. $`xy = 12`$
3. $`18`$. $`9 \cdot 2`$
4. $`(0, 4)`$
5. $`y = x^2`$
6. $`40`$. $`20 \div 50 = 0.4`$
7. $`0`$. Squares never add up to something negative.
8. $`3`$
9. Steeper. The same height comes on a shorter way.
:::

## Self-check

> [!CHECK]
> - What do all the points of a level curve have in common?
> - How do you find the one through a given point?
> - What do you know if the lines are close together?

## Checkpoint

You can draw a surface, cut it and map it. Before you look for slopes, there's one question left: what does it mean that values get close to a number, if you can come from every side? [MV4](/tracks/multivariable-calculus/mv04-every-path-must-agree)
