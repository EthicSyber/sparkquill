---
title: "GE5: Halves and right angles"
group: "Unit 1: Points, lines and angles"
summary: Perpendicular lines, the shortest way to a line, and two lines that cut in half.
---
## What you'll learn

- what perpendicular lines are, and why they give the shortest way
- what an angle bisector does
- what's special about the points on a perpendicular bisector

## Perpendicular lines

When two lines cross at a right angle, they're **perpendicular**. In signs, $`AB \perp CD`$. One right angle is enough: from [GE4](/tracks/geometry/ge04-where-two-lines-cross) you know that the other three must be 90° then, too.

Walls stand perpendicular to the floor. The x-axis and the y-axis of a graph are perpendicular.

## The shortest way to a line

You're standing in a field at $`P`$ and want to get to a straight road. Which point of the road is closest? Move the point $`Q`$ along the road and look for the smallest number.

```graph
alt: A level road and a point P above it. A slider moves the point Q along the road. The way from P to Q is shortest when Q is straight below P, where the angle with the road is 90 degrees.
grid: none
x: -5..5
y: -1..4
slider q = 3 (-4..4 step 0.5)
point P = (0, 3)
point Q = (q, 0)
point R = (-20, 0)
line (-4, 0) (4, 0)
segment P Q
show "Way" = dist(P, Q)
show "Angle with the road" = angle(P, Q, R)
```

The shortest way hits the road at a right angle. Every other way is slanted, and longer. So that's what is meant by the **distance** from a point to a line: the length of the perpendicular segment.

> [!NOTE]
> Why every other way is longer follows from the Pythagorean theorem, and that comes later in this track. Until then, take it from the drawing.

## Cut an angle in half

An **angle bisector** is a ray that cuts an angle into two equal angles.

```graph
alt: An angle of 70 degrees at O. The ray through B cuts it into two equal angles of 35 degrees, both marked with one arc.
title: The ray OB is the bisector
grid: none
x: -0.5..6
y: -0.7..5.1
point O = (0, 0)
point A = (5, 0)
point B = (5*cos(35°), 5*sin(35°))
point C = (4.8*cos(70°), 4.8*sin(70°))
segment O A
ray O B
segment O C
angle A O B "35°"
angle B O C "35°"
```

"Bisect" means to cut into two equal parts. For numbers that's easy: half of 70 is 35. With letters, you get an equation again. *A bisector makes the angles $`2x + 9`$ and $`4x - 11`$. How large is the whole angle?*

```math
\begin{aligned}
2x + 9 &= 4x - 11 && \text{subtract } 2x \\
9 &= 2x - 11 && \text{add 11} \\
20 &= 2x && \text{divide by 2} \\
10 &= x
\end{aligned}
```

Each half is $`2 \cdot 10 + 9 = 29`$ degrees, so the whole is 58°.

## Cut a segment in half

The **perpendicular bisector** of a segment does two things at once: it goes through the midpoint, and it's perpendicular to the segment.

It has a surprising property. Move the point $`P`$ along it and compare the two distances:

```graph
alt: A level segment from A to B and its perpendicular bisector. A slider moves the point P along the bisector. The distances from P to A and from P to B are always equal.
grid: none
x: -5..5
y: -3..4
slider p = 2 (-2.5..3.5 step 0.5)
point A = (-3, 0)
point B = (3, 0)
point M = (0, 0)
point P = (0, p)
line (0, -2) (0, 3)
segment A B
equal A M
equal M B
segment P A
segment P B
show "PA" = dist(P, A)
show "PB" = dist(P, B)
```

They're always equal. Fold the drawing along the bisector: $`A`$ lands on $`B`$, and $`P`$ stays where it is. So the segment $`PA`$ lands exactly on $`PB`$, and both are equally long.

> **Every point on the perpendicular bisector of $`AB`$ is as far from $`A`$ as from $`B`$.**

It works the other way around as well: a point that's equally far from both ends lies on the perpendicular bisector. If two towns want a well that is equally far from both, that line shows every place where it could be.

> [!PITFALL]
> A line through the midpoint isn't a perpendicular bisector yet, and neither is a line that's perpendicular to the segment somewhere else. It takes both.

## Practice

1. Two lines cross, and one angle is 90°. What are the lines called?
2. A bisector cuts an angle of 124° in half. How large is each half?
3. A bisector makes two angles of 47°. How large is the whole angle?
4. What do you get when you bisect a right angle? Give the size of each half.
5. A bisector makes the angles $`3x`$ and $`x + 26`$. How large is the whole angle?
6. $`P`$ lies on the perpendicular bisector of $`AB`$, and $`PA`$ is 11 long. How long is $`PB`$?
7. The perpendicular bisector of $`AB`$ crosses it at $`M`$, and $`AM`$ is 6.5 long. How long is $`AB`$?
8. $`P`$ lies on the perpendicular bisector of $`AB`$. $`PA`$ is $`2x + 5`$ long, and $`PB`$ is $`5x - 7`$ long. How long is $`PA`$?
9. From $`P`$ you can go to a road along a segment of 40 m, which meets the road at a right angle, or along one that meets it at 60°. Which one is shorter?

:::solution Answers
1. Perpendicular.
2. 62°, because $`124 \div 2 = 62`$.
3. 94°, because $`2 \cdot 47 = 94`$.
4. 45°, because $`90 \div 2 = 45`$.
5. 78°. From $`3x = x + 26`$ comes $`x = 13`$. Each half is $`3 \cdot 13 = 39`$ degrees, and $`2 \cdot 39 = 78`$.
6. 11, because every point on the perpendicular bisector is equally far from both ends.
7. 13, because $`2 \cdot 6.5 = 13`$.
8. 13. From $`2x + 5 = 5x - 7`$ comes $`x = 4`$, and $`2 \cdot 4 + 5 = 13`$.
9. The one with the right angle. The perpendicular segment is always the shortest way to a line.
:::

## Self-check

> [!CHECK]
> - What is the distance from a point to a line?
> - What does an angle bisector do?
> - Which two things does a perpendicular bisector need?

## Checkpoint

You've seen lines that cross. The most useful lines of all are two that never do: [GE6](/tracks/geometry/ge06-parallel-lines).
