---
title: "GE63: Slope, parallel and perpendicular"
group: "Unit 8: Coordinates and moving shapes"
summary: One number for the direction of a line. It shows parallels and right angles without measuring.
---
## What you'll learn

- how to find the slope of a line
- how slopes show that lines are parallel
- how slopes show a right angle

## How steep?

Walk along a line from left to right. The **slope** says how far you go up for each step to the right:

> **slope =** $`\frac{y_2 - y_1}{x_2 - x_1}`$, up divided by right

*Through $`(1, 2)`$ and $`(7, 5)`$:* it's 3 up and 6 to the right, so $`\frac{5 - 2}{7 - 1} = \frac{1}{2}`$.

It doesn't matter which two points of the line you take, because all those triangles are similar ([GE28](/tracks/geometry/ge28-two-angles-are-enough)).

- A line that goes down has a negative slope.
- A level line has the slope 0.
- An upright line has **no** slope, because you'd have to divide by 0.

> [!PITFALL]
> Start with the same point at the top and at the bottom. $`\frac{5 - 2}{1 - 7}`$ gives the wrong sign.

## Parallel

Two lines with the same slope make the same angle with every level line. Those are corresponding angles, so the lines are parallel ([GE7](/tracks/geometry/ge07-are-they-parallel)). And the other way around.

> **Lines are parallel exactly when their slopes are equal.** (Upright lines are parallel to each other, too.)

## Perpendicular

Turn a line by 90°, together with its slope triangle:

```graph
alt: Two perpendicular lines through the origin. One goes 3 to the right and 1 up. Turned by 90 degrees, it goes 1 to the left and 3 up.
title: 3 right and 1 up turns into 3 up and 1 left
size: equal
x: -4..5
y: -2..4
xstep: 1
ystep: 1
point O = (0, 0)
point A = (3, 1)
point B = (-1, 3)
line O A
line O B
dashed segment O (3, 0)
dashed segment (3, 0) A
dashed segment O (0, 3)
dashed segment (0, 3) B
angle A O B
```

What went to the **right** now goes **up**, and what went **up** now goes to the **left**. The slope $`\frac{1}{3}`$ turns into $`\frac{3}{-1} = -3`$. Turn the fraction over and change the sign:

> **Two slanted lines are perpendicular exactly when the product of their slopes is -1.**

Here, $`\frac{1}{3} \cdot (-3) = -1`$.

*Is there a right angle at $`B`$ in the triangle $`A(1, 1)`$, $`B(4, 3)`$, $`C(2, 6)`$?* The slope of $`BA`$ is $`\frac{3 - 1}{4 - 1} = \frac{2}{3}`$, and the slope of $`BC`$ is $`\frac{6 - 3}{2 - 4} = -\frac{3}{2}`$. Their product is -1, so yes.

> [!TIP]
> Want a perpendicular on squared paper? Count 4 right and 1 up along the line. Then from the same point, count 1 left and 4 up.

## Which quadrilateral is it?

Slopes find parallel sides and right angles, and distances find equal sides. That's all you need to tell the shapes of [GE23](/tracks/geometry/ge23-trapezoids-and-kites) apart.

*$`(0, 0)`$, $`(4, 2)`$, $`(3, 4)`$, $`(-1, 2)`$:* The slopes of the sides are $`\frac{1}{2}`$, $`-2`$, $`\frac{1}{2}`$ and $`-2`$. Opposite sides are parallel, and neighbors are perpendicular: a rectangle. Its sides are $`\sqrt{20}`$ and $`\sqrt{5}`$ long, so it isn't a square.

## Practice

1. What's the slope of the line through $`(1, 2)`$ and $`(5, 10)`$?
2. What's the slope of the line through $`(-2, 5)`$ and $`(4, 2)`$?
3. A line has the slope $`\frac{3}{4}`$. What's the slope of a line perpendicular to it?
4. One line goes through $`(0, 1)`$ and $`(4, 3)`$, and another one through $`(1, 5)`$ and $`(7, 8)`$. Are they parallel?
5. Is there a right angle at $`(2, 1)`$ in the triangle with the corners $`(0, 4)`$, $`(2, 1)`$ and $`(8, 5)`$?
6. A road climbs 12 m over 150 m of level distance. What's its slope in percent?
7. A line with the slope $`\frac{2}{5}`$ starts at the origin. How far to the right is it 6 high?
8. Which quadrilateral has the corners $`(0, 0)`$, $`(5, 0)`$, $`(8, 4)`$ and $`(3, 4)`$?
9. What's the slope of a line perpendicular to a level line?

:::solution Answers
1. 2, because $`\frac{10 - 2}{5 - 1} = 2`$.
2. $`-\frac{1}{2}`$, because $`\frac{2 - 5}{4 - (-2)} = -\frac{1}{2}`$.
3. $`-\frac{4}{3}`$, because $`\frac{3}{4} \cdot \left(-\frac{4}{3}\right) = -1`$.
4. Yes. Both slopes are $`\frac{1}{2}`$: $`\frac{3 - 1}{4 - 0} = \frac{1}{2}`$ and $`\frac{8 - 5}{7 - 1} = \frac{1}{2}`$.
5. Yes. The slopes are $`\frac{1 - 4}{2 - 0} = -\frac{3}{2}`$ and $`\frac{5 - 1}{8 - 2} = \frac{2}{3}`$, and their product is -1.
6. 8 percent, because $`12 \div 150 \cdot 100 = 8`$.
7. 15. From $`\frac{2}{5}x = 6`$ comes $`x = 15`$.
8. A rhombus. The slopes are 0 and $`\frac{4}{3}`$, twice each, so it's a parallelogram. And all sides are 5 long, because $`\sqrt{3^2 + 4^2} = 5`$.
9. It has none. It's upright, and there you'd divide by 0.
:::

## Self-check

> [!CHECK]
> - Which number goes on top in a slope, up or right?
> - What happens to a slope when you turn the line by 90°?
> - How do you show that a quadrilateral is a rectangle?

## Checkpoint

A point and a slope fix a line. So you can write the whole line down in one equation: [GE64](/tracks/geometry/ge64-lines-as-equations).
