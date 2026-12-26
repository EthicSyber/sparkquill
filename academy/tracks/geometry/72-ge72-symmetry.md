---
title: "GE72: Symmetry"
group: "Unit 8: Coordinates and moving shapes"
summary: A shape is symmetric when you can move it and nobody notices.
---
## What you'll learn

- what line symmetry and rotational symmetry are
- how to count the symmetries of a shape
- how symmetry saves you work

## Nobody notices

Close your eyes. Somebody turns a square by 90° and puts it back. Open your eyes: nothing has changed. A **symmetry** is a move that takes a shape to itself.

- **Line symmetry:** a reflection takes the shape to itself. The mirror is called an **axis of symmetry**. Fold the shape along it, and both halves match.
- **Rotational symmetry:** a turn of less than 360° takes the shape to itself.

```graph
alt: A rectangle that isn't a square, with its two dashed axes of symmetry. They go through the midpoints of opposite sides.
title: Two axes
grid: none
x: -5..5
y: -3.4..3.4
polygon (-4, -2) (4, -2) (4, 2) (-4, 2)
dashed segment (-4.8, 0) (4.8, 0)
dashed segment (0, -3) (0, 3)
```

A rectangle has two axes, and you can turn it by 180°.

> [!PITFALL]
> The diagonal of a rectangle isn't an axis, even though it cuts it into two congruent triangles. Try it with a sheet of paper: when you fold along the diagonal, the corners don't meet.

## Regular polygons

> **A regular polygon with $`n`$ sides has $`n`$ axes, and the smallest turn is $`360 \div n`$ degrees.**

```graph
alt: A regular pentagon with its five dashed axes. Each goes from a corner through the center to the middle of the opposite side.
title: Five axes
grid: none
x: -5..5
y: -4.6..4.8
polygon (4*cos(90°), 4*sin(90°)) (4*cos(162°), 4*sin(162°)) (4*cos(234°), 4*sin(234°)) (4*cos(306°), 4*sin(306°)) (4*cos(378°), 4*sin(378°))
dashed segment (4.6*cos(90°), 4.6*sin(90°)) (-3.9*cos(90°), -3.9*sin(90°))
dashed segment (4.6*cos(162°), 4.6*sin(162°)) (-3.9*cos(162°), -3.9*sin(162°))
dashed segment (4.6*cos(234°), 4.6*sin(234°)) (-3.9*cos(234°), -3.9*sin(234°))
dashed segment (4.6*cos(306°), 4.6*sin(306°)) (-3.9*cos(306°), -3.9*sin(306°))
dashed segment (4.6*cos(378°), 4.6*sin(378°)) (-3.9*cos(378°), -3.9*sin(378°))
```

The pentagon has 5 axes, and it fits after every $`360 \div 5 = 72`$ degrees. With an odd number of sides, each axis goes through a corner and the middle of a side. With an even number, half of the axes go through two corners, and the other half through the middles of two sides.

## Turns without mirrors

A parallelogram has no axis at all. But turn it by 180° around the point where its diagonals cross, and it lands on itself. The same goes for the letters S, N and Z, and for a playing card. This is called **point symmetry**.

A pinwheel fits after 90°, but its mirror image turns the other way.

| Shape | Axes | Smallest turn |
|---|---|---|
| isosceles triangle, kite | 1 | none |
| rectangle, rhombus | 2 | 180° |
| parallelogram | none | 180° |
| square | 4 | 90° |
| circle | every line through the center | any |

## What it's good for

Symmetry is a shortcut in a proof. An isosceles triangle has an axis, so the reflection takes one base angle to the other. So they're equal, and the axis is bisector, altitude and median at once ([GE14](/tracks/geometry/ge14-isosceles-triangles)). One move, four facts.

> [!TIP]
> When a problem has an axis, solve only one half. The other half is the same.

## Practice

1. How many axes of symmetry does a rectangle have that isn't a square?
2. How many axes does a regular octagon have?
3. What's the smallest turn that takes a regular 9-gon to itself?
4. How many axes does a parallelogram have that's neither a rectangle nor a rhombus?
5. The smallest turn that takes a regular polygon to itself is 24°. How many sides does it have?
6. A snowflake looks the same after 60°. How often does it fit during one full turn?
7. Which turn takes the letter S to itself?
8. A triangle has exactly one axis. Which kind is it?
9. A car rim has 5 equal spokes. Which turns take it to itself?

:::solution Answers
1. 2. They go through the midpoints of opposite sides.
2. 8, one for each side.
3. 40°, because $`360 \div 9 = 40`$.
4. None. It only has a turn by 180°.
5. 15, because $`360 \div 24 = 15`$.
6. 6 times, because $`360 \div 60 = 6`$.
7. The one by 180°.
8. An isosceles triangle that isn't equilateral. The equilateral one has three.
9. Every multiple of 72°, because $`360 \div 5 = 72`$: 72°, 144°, 216° and 288°.
:::

## Self-check

> [!CHECK]
> - Which shape can you turn, but not fold?
> - Why isn't the diagonal of a rectangle an axis?
> - How does an axis prove that two angles are equal?

## Checkpoint

A mirror isn't only pretty. It finds the shortest way: [GE73](/tracks/geometry/ge73-the-shortest-way).
