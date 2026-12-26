---
title: "GE22: Rectangles, rhombuses and squares"
group: "Unit 3: Four sides and more"
summary: Look at the diagonals, and you know which one it is.
---
## What you'll learn

- how rectangles, rhombuses and squares belong together
- what's special about their diagonals
- how a builder checks a right angle with a tape measure

## The family

| Name | What it takes |
|---|---|
| **rectangle** | a quadrilateral with four right angles |
| **rhombus** | a quadrilateral with four equal sides |
| **square** | both: four right angles and four equal sides |

All three are parallelograms. In a rectangle opposite angles are equal, and in a rhombus opposite sides are equal, so the tests from [GE21](/tracks/geometry/ge21-is-it-a-parallelogram) say yes. That means that everything you know about parallelograms is true for them.

And a square is a rectangle **and** a rhombus. It has the properties of both.

> [!PITFALL]
> "Is a square a rectangle?" Yes! A rectangle needs four right angles, and a square has them. It just has equal sides on top. The other way around, not every rectangle is a square.

## Rectangles: equal diagonals

*Prove that the diagonals of a rectangle are equally long.*

```graph
alt: A rectangle A B C D with both diagonals. The right angles at A and B are marked, and the sides A D and B C have the same stroke.
grid: none
x: -1..7
y: -0.9..4.2
point A = (0, 0)
point B = (6, 0)
point C = (6, 3.4)
point D = (0, 3.4)
polygon A B C D
segment A C
segment B D
equal A D
equal B C
angle D A B
angle A B C
```

Compare $`\triangle ABC`$ and $`\triangle BAD`$. $`AB`$ belongs to both, $`BC = AD`$, and the angles between them are both 90°. By SAS they're congruent, so $`AC = BD`$.

The converse works, too: a **parallelogram** with equal diagonals is a rectangle. Builders use it. They measure the four sides of a frame, so that opposite sides are equal, and then both diagonals. If those are equal, every corner is a right angle, without any protractor.

## Rhombuses: perpendicular diagonals

```graph
alt: A rhombus A B C D with both diagonals. They cross at M at a right angle, and they cut the angles of the rhombus in half.
grid: none
x: -4.6..4.6
y: -2.9..2.9
point A = (-3.6, 0)
point B = (0, -2)
point C = (3.6, 0)
point D = (0, 2)
point M = (0, 0)
polygon A B C D
segment A C
segment B D
equal A B
equal B C
equal C D
equal D A
angle C M D
angle 2 B A C
angle 2 C A D
```

$`A`$ is as far from $`B`$ as from $`D`$, and so is $`C`$. So both lie on the perpendicular bisector of $`BD`$ ([GE16](/tracks/geometry/ge16-put-it-to-use)). In other words:

> **The diagonals of a rhombus are perpendicular, and they cut its angles in half.**

The second half follows from SSS: the diagonal $`AC`$ cuts the rhombus into two congruent triangles.

## All at a glance

| Diagonals … | parallelogram | rectangle | rhombus | square |
|---|---|---|---|---|
| cut each other in half | yes | yes | yes | yes |
| are equally long | | yes | | yes |
| are perpendicular | | | yes | yes |
| cut the angles in half | | | yes | yes |

Change the shape with the sliders and see which rows are true:

```graph
alt: Two segments that cut each other in half at the origin, and the parallelogram around them. Sliders change their lengths and the angle between them. Equal lengths make a rectangle, a right angle makes a rhombus, and both make a square.
grid: none
x: -5..5
y: -4.4..4.4
slider p = 4 (1..4 step 0.5)
slider q = 2.5 (1..4 step 0.5)
slider a = 60 (20..160 step 5)
point A = (-p, 0)
point B = (-q*cos(a°), -q*sin(a°))
point C = (p, 0)
point D = (q*cos(a°), q*sin(a°))
polygon A B C D
segment A C
segment B D
show "AC" = 2*p
show "BD" = 2*q
show "Angle between them" = a
show "Angle A" = angle(B, A, D)
show "AB" = dist(A, B)
show "BC" = dist(B, C)
```

## Find angles and lengths

*In the rhombus $`ABCD`$, $`\angle A`$ is 64°. The diagonals cross at $`M`$. How large is $`\angle ABM`$?* The diagonal cuts $`\angle A`$ in half, so $`\angle BAM`$ is 32°. At $`M`$ there's a right angle. That leaves

```math
180 - 90 - 32 = 58
```

degrees.

*The diagonals of a rectangle are $`3x + 5`$ and $`5x - 9`$ long. How long are they?* They're equal:

```math
\begin{aligned}
3x + 5 &= 5x - 9 && \text{subtract } 3x \\
5 &= 2x - 9 && \text{add 9} \\
14 &= 2x && \text{divide by 2} \\
7 &= x
\end{aligned}
```

Each is $`3 \cdot 7 + 5 = 26`$ long.

> [!TIP]
> The two diagonals of a rectangle make four isosceles triangles with the sides, because all four halves are equal. And the two diagonals of a rhombus make four congruent right triangles.

## Practice

1. A quadrilateral has four right angles, and all its sides are 5 long. Which names fit?
2. A diagonal of a rectangle is 13 long. How long is the other one?
3. The diagonals of a rectangle cross at $`M`$, and $`AM`$ is 4.5 long. How long is $`BD`$?
4. An angle of a rhombus is 110°. The diagonal cuts it in half. How large is each half?
5. An angle of a rhombus is 48°. How large is the angle next to it?
6. A side of a rhombus is $`2x + 3`$ long, and another one is $`4x - 7`$. How long is each side?
7. The diagonals of a parallelogram are perpendicular. What kind is it?
8. The diagonals of a quadrilateral are equally long. Is it surely a rectangle?
9. The diagonals of a rectangle cross at $`M`$, and $`\angle MAB`$ is 35°. How large is $`\angle AMB`$?

:::solution Answers
1. All of them: it's a square, so it's also a rectangle, a rhombus and a parallelogram.
2. 13 as well, because the diagonals of a rectangle are equally long.
3. 9, because both diagonals are $`2 \cdot 4.5 = 9`$ long.
4. 55°, because $`110 \div 2 = 55`$.
5. 132°, because $`180 - 48 = 132`$. It's a parallelogram.
6. 13. From $`2x + 3 = 4x - 7`$ comes $`x = 5`$, and $`2 \cdot 5 + 3 = 13`$.
7. A rhombus. It may even be a square, if they're equally long as well.
8. No. The diagonals have to cut each other in half as well. Two equal sticks can cross anywhere.
9. 110°. $`\triangle ABM`$ is isosceles, so $`\angle MBA`$ is 35° too, and $`180 - 35 - 35 = 110`$.
:::

## Self-check

> [!CHECK]
> - Why is every square a rhombus?
> - Which diagonals are equally long, and which are perpendicular?
> - How can you check a right corner with a tape measure?

## Checkpoint

Two more shapes with four sides are left: [GE23](/tracks/geometry/ge23-trapezoids-and-kites).
