---
title: "GE9: The angles of a triangle"
group: "Unit 1: Points, lines and angles"
summary: Every triangle has 180 degrees, whatever it looks like. One extra line shows why.
---
## What you'll learn

- why the angles of every triangle add up to 180°
- how to find a missing angle
- what an exterior angle is worth

## Try to break it

Drag the corners. Make the triangle flat, sharp, huge or tiny, and watch the sum.

```graph
alt: A triangle with three corners A, B and C that you can drag, and its three angles in degrees. Their sum is always 180.
grid: none
x: -5..5
y: -3..4
drag A = (-3, -2) step 0.5
drag B = (4, -2) step 0.5
drag C = (0, 3) step 0.5
polygon A B C
angle B A C
angle C B A
angle A C B
show "A" = angle(B, A, C)
show "B" = angle(C, B, A)
show "C" = angle(A, C, B)
show "Sum" = angle(B, A, C) + angle(C, B, A) + angle(A, C, B)
```

You can also tear it out of paper. Cut out any triangle, tear off the three corners, and lay them side by side with the tips together. They make a straight line.

## Why it's always 180

Those are examples. Here's the reason, and it needs only one idea: draw the line through $`C`$ that's **parallel** to $`AB`$. There's exactly one.

```graph
alt: A triangle A B C and a line through C that is parallel to A B. At C, the line and the triangle make three angles side by side, numbered 1, 2 and 3. Angle 1 is marked like the angle at A, and angle 3 like the angle at B.
title: One extra line does it
grid: none
x: -1..8
y: -0.8..4.8
point A = (0, 0)
point B = (7, 0)
point C = (2.5, 4)
polygon A B C
line (-1, 4) (7, 4)
parallel (3.5, 0) (5.5, 0)
parallel (4.8, 4) (6.8, 4)
angle B A C
angle 2 C B A
angle (0, 4) C A "1"
angle 3 A C B "2"
angle 2 B C (7, 4) "3"
```

| Step | Reason |
|---|---|
| 1. The new line is parallel to $`AB`$ | that's how we drew it |
| 2. $`\angle 1 = \angle A`$ | alternate interior angles, with $`AC`$ as the transversal |
| 3. $`\angle 3 = \angle B`$ | alternate interior angles, with $`BC`$ as the transversal |
| 4. $`\angle 1 + \angle 2 + \angle 3 = 180^\circ`$ | they make a straight line |
| 5. $`\angle A + \angle 2 + \angle B = 180^\circ`$ | put in steps 2 and 3 |

Angle 2 is the angle of the triangle at $`C`$. So:

> **The three angles of a triangle add up to 180°.**

Nothing in the proof depends on what the triangle looks like, so it's true for all of them.

## Find the missing angle

*Two angles of a triangle are 52° and 61°. How large is the third?*

```math
180 - 52 - 61 = 67
```

*The angles of a triangle are $`x`$, $`2x`$ and $`3x`$.*

```math
\begin{aligned}
x + 2x + 3x &= 180 && \text{add like terms} \\
6x &= 180 && \text{divide by 6} \\
x &= 30
\end{aligned}
```

The angles are 30°, 60° and 90°.

The sum also tells you what **can't** be. A triangle can't have two right angles, because $`90 + 90 = 180`$ leaves nothing for the third. So at least two angles of every triangle are acute. And in a triangle with a right angle, the other two are complementary.

## The angle outside

Make one side of the triangle longer. The angle between the longer side and the triangle is an **exterior angle**.

```graph
alt: A triangle with angles of 50 degrees at A and 70 degrees at C. The side from A to B is made longer beyond B to the point D. The exterior angle at B, between B D and B C, is 120 degrees.
title: The exterior angle at B
grid: none
x: -0.8..10
y: -0.8..5.4
point A = (0, 0)
point B = (6, 0)
point C = (6*sin(60°)/sin(70°)*cos(50°), 6*sin(60°)/sin(70°)*sin(50°))
point D = (9, 0)
polygon A B C
segment B D
angle B A C "50°"
angle A C B "70°"
angle 2 C B D "120°"
```

The angle inside at $`B`$ is $`180 - 50 - 70 = 60`$ degrees, and the exterior angle makes a line with it: $`180 - 60 = 120`$. But look: $`50 + 70 = 120`$ as well. That's no accident. Both the exterior angle and the pair $`\angle A`$ and $`\angle C`$ are what's missing from 180° after the angle inside at $`B`$.

> **An exterior angle is as large as the two far angles of the triangle together.**

> [!PITFALL]
> It's the sum of the two angles that are **not** next to it. The one next to it makes 180° with it.

## Practice

How large is the third angle of the triangle?

1. 40° and 75°
2. 90° and 28°
3. 60° and 60°

Find the angle.

4. A triangle has a right angle, and its other two angles are equal. How large are they?
5. The angles of a triangle are $`x`$, $`x + 20`$ and $`x + 40`$. How large is the smallest one?
6. The angles of a triangle are $`2x`$, $`3x`$ and $`4x`$. How large is the largest one?
7. Two angles of a triangle are 48° and 57°. How large is the exterior angle at the third corner?
8. An exterior angle of a triangle is 130°, and one of the far angles is 85°. How large is the other far angle?
9. Can a triangle have an angle of 95° and another one of 88°?

:::solution Answers
1. 65°, because $`180 - 40 - 75 = 65`$.
2. 62°, because $`180 - 90 - 28 = 62`$.
3. 60°, because $`180 - 60 - 60 = 60`$. All three are equal.
4. 45°. From $`90 + 2x = 180`$ comes $`x = 45`$.
5. 40°. From $`x + x + 20 + x + 40 = 180`$ comes $`x = 40`$.
6. 80°. From $`2x + 3x + 4x = 180`$ comes $`x = 20`$, and $`4 \cdot 20 = 80`$.
7. 105°, because $`48 + 57 = 105`$.
8. 45°, because $`130 - 85 = 45`$.
9. No, because $`95 + 88 = 183`$, and that's more than 180 already.
:::

## Self-check

> [!CHECK]
> - Which extra line does the proof need?
> - Why can't a triangle have two obtuse angles?
> - What is an exterior angle equal to?

## The whole unit on one page

| When you see | You know | From |
|---|---|---|
| $`B`$ on the segment $`AC`$ | the parts add up: $`AB + BC = AC`$ | [GE1](/tracks/geometry/ge01-lengths-and-midpoints) |
| a midpoint or a bisector | two equal halves | [GE1](/tracks/geometry/ge01-lengths-and-midpoints), [GE5](/tracks/geometry/ge05-halves-and-right-angles) |
| complementary angles | 90° together | [GE3](/tracks/geometry/ge03-angles-that-add-up) |
| angles on a straight line | 180° together | [GE3](/tracks/geometry/ge03-angles-that-add-up) |
| angles all around a point | 360° together | [GE3](/tracks/geometry/ge03-angles-that-add-up) |
| two lines that cross | opposite angles are equal | [GE4](/tracks/geometry/ge04-where-two-lines-cross) |
| parallel lines | corresponding and alternate interior angles are equal, same-side interior angles make 180° | [GE6](/tracks/geometry/ge06-parallel-lines) |
| one such pair of angles | the lines are parallel | [GE7](/tracks/geometry/ge07-are-they-parallel) |
| a triangle | 180° together | this lesson |
| an exterior angle | the two far angles together | this lesson |

## Checkpoint

That's unit 1. Test yourself with [Lines and angles](/decks/lines-and-angles), or practice with new numbers on every run in [Endless angles](/decks/generate:angles). The next unit asks when two triangles are the same, and begins with their names: [GE10](/tracks/geometry/ge10-kinds-of-triangles).
